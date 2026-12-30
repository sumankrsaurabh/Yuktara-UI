"""Optional HarfBuzz shaping for native text rendering.

The base framework remains dependency-free.  Install the ``shaping`` extra
and provide font files in :class:`FontConfig` to enable glyph shaping.  The
adapter deliberately keeps source offsets in Python code-point indices and
returns glyph IDs/positions for direct graphics drawing.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from pathlib import Path
from typing import Any
import unicodedata

_native_shape_font = None
_native_shape_font_loaded = False


def _get_native_shape_font():
    global _native_shape_font, _native_shape_font_loaded
    if _native_shape_font_loaded:
        return _native_shape_font
    _native_shape_font_loaded = True
    try:
        import layout._layout_accel as _layout_accel  # type: ignore[import-untyped]
    except ModuleNotFoundError as exc:
        if exc.name != "layout._layout_accel":
            raise
        return None
    shape_font = getattr(_layout_accel, "shape_font", None)
    _native_shape_font = shape_font if callable(shape_font) else None
    return _native_shape_font


@dataclass(frozen=True, slots=True)
class ShapedCluster:
    """Visual geometry for one HarfBuzz cluster, with logical source offsets."""

    start: int
    end: int
    x: float
    width: float
    rtl: bool = False


@dataclass(frozen=True, slots=True)
class ShapedGlyphRun:
    """A glyph run ready for direct rendering with its resolved typeface."""

    start: int
    end: int
    font_family: str
    typeface: Any
    font_size: float
    direction: str
    glyph_ids: tuple[int, ...]
    positions: tuple[tuple[float, float], ...]
    clusters: tuple[ShapedCluster, ...]
    width: float


@dataclass(frozen=True, slots=True)
class ShapedText:
    """Shaped paragraph data in visual run order."""

    runs: tuple[ShapedGlyphRun, ...]
    clusters: tuple[ShapedCluster, ...]
    width: float


class HarfBuzzShaper:
    """Shape configured font files through the optional ``uharfbuzz`` module.

    ``FontConfig.font_path`` or ``FontConfig.font_files`` must point at the
    actual font resource used by each fallback family.  HarfBuzz glyph IDs are
    font-specific, so silently substituting a different file is unsafe.

    Mixed-direction handling here groups strong Unicode bidi classes and
    orders directional runs for a simple paragraph base direction.  Full
    UAX #9 embedding/isolate processing remains a separate bidi-engine task.
    """

    def __init__(self, harfbuzz_module: Any = None) -> None:
        self._hb = harfbuzz_module
        self._faces: dict[str, tuple[Any, Any, int]] = {}
        self._buffer: Any = None
        self._font_data_cache: dict[str, bytes] = {}
        self._resolved_path_cache: dict[str, str] = {}
        self._segment_cache: dict[tuple[str, float, str, str, str, int], ShapedGlyphRun] = {}
        self._shape_cache: dict[tuple[str, Any, int, str], tuple[Any, ShapedText | None]] = {}

    def _module(self) -> Any:
        if self._hb is None:
            try:
                import uharfbuzz as hb  # type: ignore[import-not-found]
            except ImportError as exc:
                raise RuntimeError(
                    "HarfBuzz shaping requires the optional 'uharfbuzz' package. "
                    "Install it with: pip install 'yuktara-ui[shaping]'"
                ) from exc
            self._hb = hb
        return self._hb

    def _get_buffer(self) -> Any:
        hb = self._module()
        if self._buffer is None:
            self._buffer = hb.Buffer()
        else:
            clear = getattr(self._buffer, "clear_contents", None)
            if callable(clear):
                clear()
            else:
                self._buffer = hb.Buffer()
        return self._buffer

    def _resolved_path_cached(self, path: str) -> str:
        cached = self._resolved_path_cache.get(path)
        if cached is not None:
            return cached
        resolved = self._resolved_path(path)
        if len(self._resolved_path_cache) >= 256:
            self._resolved_path_cache.clear()
        self._resolved_path_cache[path] = resolved
        return resolved

    def _font(self, path: str) -> tuple[Any, Any, int]:
        resolved = self._resolved_path_cached(path)
        cached = self._faces.get(resolved)
        if cached is not None:
            return cached
        hb = self._module()
        blob = hb.Blob.from_file_path(resolved)
        face = hb.Face(blob)
        font = hb.Font(face)
        set_funcs = getattr(hb, "ot_font_set_funcs", None)
        if callable(set_funcs):
            set_funcs(font)
        upem = int(getattr(face, "upem", 0) or 1000)
        font.scale = (upem, upem)
        result = (face, font, upem)
        self._faces[resolved] = result
        return result

    @staticmethod
    def _resolved_path(path: str) -> str:
        if not isinstance(path, str) or not path or "\x00" in path:
            raise ValueError("Shaping font path must be a non-empty string without null bytes")
        resolved = str(Path(path).expanduser().resolve())
        if not Path(resolved).is_file():
            raise FileNotFoundError(f"Configured shaping font does not exist: {resolved}")
        return resolved

    def _font_data(self, path: str) -> bytes:
        resolved = self._resolved_path_cached(path)
        cached = self._font_data_cache.get(resolved)
        if cached is not None:
            return cached
        font_data = Path(resolved).read_bytes()
        self._font_data_cache[resolved] = font_data
        return font_data

    @staticmethod
    def _strong_direction(cluster: str) -> str | None:
        for char in cluster:
            bidi = unicodedata.bidirectional(char)
            if bidi in {"R", "AL"}:
                return "rtl"
            # European and Arabic numbers always lay out LTR even inside RTL runs.
            if bidi in {"L", "EN", "AN"}:
                return "ltr"
        return None

    @classmethod
    def _directional_spans(
        cls, text: str, base_direction: str
    ) -> list[tuple[int, int, str]]:
        # Import locally to avoid a dependency cycle with grapheme segmentation.
        from .measure import grapheme_spans

        spans = grapheme_spans(text)
        directions: list[str | None] = [
            cls._strong_direction(text[start:end]) for start, end in spans
        ]
        # Neutral characters resolve to the embedding direction when surrounded
        # by opposing directions or at paragraph edges (UAX #9 N1/N2 summary).
        n = len(directions)
        for index, direction in enumerate(directions):
            if direction is not None:
                continue
            prev_dir = next((directions[i] for i in range(index - 1, -1, -1) if directions[i] is not None), None)
            next_dir = next((directions[i] for i in range(index + 1, n) if directions[i] is not None), None)
            if prev_dir is not None and prev_dir == next_dir:
                directions[index] = prev_dir
            else:
                directions[index] = base_direction
        result: list[tuple[int, int, str]] = []
        for (start, end), direction in zip(spans, directions):
            resolved_dir = direction or base_direction
            if result and result[-1][2] == resolved_dir and result[-1][1] == start:
                result[-1] = (result[-1][0], end, resolved_dir)
            else:
                result.append((start, end, resolved_dir))
        return result

    @classmethod
    def _base_direction(cls, text: str, requested: str = "auto") -> str:
        if requested not in {"auto", "ltr", "rtl"}:
            raise ValueError("base_direction must be 'auto', 'ltr' or 'rtl'")
        if requested in {"ltr", "rtl"}:
            return requested
        for char in text:
            bidi = unicodedata.bidirectional(char)
            if bidi == "L":
                return "ltr"
            if bidi in {"R", "AL"}:
                return "rtl"
        return "ltr"

    def _shape_segment(
        self,
        text: str,
        *,
        path: str,
        size: float,
        direction: str,
        font_family: str,
        typeface: Any,
        source_start: int,
    ) -> ShapedGlyphRun:
        if (
            isinstance(size, bool)
            or not isinstance(size, (int, float))
            or not isfinite(float(size))
            or float(size) <= 0.0
        ):
            raise ValueError("font size must be a finite positive number")
        size_f = float(size)
        resolved = self._resolved_path_cached(path)
        cache_key = (resolved, size_f, direction, font_family, text, id(typeface))
        cached_run = self._segment_cache.get(cache_key)
        if cached_run is not None and cached_run.typeface is typeface:
            if source_start == 0:
                return cached_run
            return ShapedGlyphRun(
                source_start,
                source_start + len(text),
                cached_run.font_family,
                cached_run.typeface,
                cached_run.font_size,
                cached_run.direction,
                cached_run.glyph_ids,
                cached_run.positions,
                tuple(
                    ShapedCluster(
                        source_start + c.start,
                        source_start + c.end,
                        c.x,
                        c.width,
                        c.rtl,
                    )
                    for c in cached_run.clusters
                ),
                cached_run.width,
            )
        shaped_glyphs: Any
        native_shape = _get_native_shape_font()
        if native_shape is not None:
            font_data = self._font_data_cache.get(resolved)
            if font_data is None:
                font_data = Path(resolved).read_bytes()
                self._font_data_cache[resolved] = font_data
            raw_glyph_ids, raw_clusters, raw_positions, upem = native_shape(
                font_data, text, direction
            )
            shaped_glyphs = zip(raw_glyph_ids, raw_clusters, raw_positions)
        else:
            hb = self._module()
            _face, font, upem = self._font(path)
            buffer = self._get_buffer()
            buffer.add_str(text)
            buffer.direction = direction
            cluster_level = getattr(hb, "BufferClusterLevel", None)
            if cluster_level is not None:
                value = getattr(cluster_level, "MONOTONE_GRAPHEMES", None)
                if value is not None:
                    buffer.cluster_level = value
            buffer.guess_segment_properties()
            hb.shape(font, buffer, {"kern": True, "liga": True, "clig": True, "calt": True})
            infos = tuple(buffer.glyph_infos or ())
            positions = tuple(buffer.glyph_positions or ())
            if len(infos) != len(positions):
                raise RuntimeError("HarfBuzz returned mismatched glyph and position arrays")
            shaped_glyphs = (
                (
                    int(info.codepoint),
                    int(info.cluster),
                    (position.x_advance, position.x_offset, position.y_offset),
                )
                for info, position in zip(infos, positions)
            )
        if not upem or upem <= 0:
            raise ValueError("Shaping font has an invalid units-per-em value")
        scale = float(size) / float(upem)
        cursor_x = 0.0
        glyph_ids: list[int] = []
        glyph_positions: list[tuple[float, float]] = []
        glyph_clusters: list[tuple[int, float, float]] = []
        for glyph_id, cluster, position in shaped_glyphs:
            advance_x = float(position[0]) * scale
            offset_x = float(position[1]) * scale
            offset_y = float(position[2]) * scale
            glyph_ids.append(int(glyph_id))
            glyph_positions.append((cursor_x + offset_x, -offset_y))
            glyph_clusters.append((int(cluster), cursor_x, cursor_x + advance_x))
            cursor_x += advance_x
        min_x = min((min(a, b) for _, a, b in glyph_clusters), default=0.0)
        max_x = max((max(a, b) for _, a, b in glyph_clusters), default=0.0)
        if min_x < 0.0:
            glyph_positions = [(x - min_x, y) for x, y in glyph_positions]
            glyph_clusters = [(c, a - min_x, b - min_x) for c, a, b in glyph_clusters]
        width = max(0.0, max_x - min_x)

        logical_starts = sorted(
            {0} | {max(0, min(len(text), c)) for c, _, _ in glyph_clusters}
        )
        cluster_ends = {
            start: (
                logical_starts[index + 1]
                if index + 1 < len(logical_starts)
                else len(text)
            )
            for index, start in enumerate(logical_starts)
        }
        cluster_boxes: dict[int, list[float]] = {}
        for cluster, left, right in glyph_clusters:
            clamped = max(0, min(len(text), cluster))
            if clamped not in cluster_boxes:
                cluster_boxes[clamped] = [min(left, right), max(left, right)]
            else:
                cluster_boxes[clamped][0] = min(cluster_boxes[clamped][0], left, right)
                cluster_boxes[clamped][1] = max(cluster_boxes[clamped][1], left, right)
        clusters = [
            ShapedCluster(
                cluster,
                cluster_ends.get(cluster, min(len(text), cluster + 1)),
                left,
                max(0.0, right - left),
                direction == "rtl",
            )
            for cluster, (left, right) in cluster_boxes.items()
        ]
        clusters.sort(key=lambda item: item.x)
        base_run = ShapedGlyphRun(
            0,
            len(text),
            font_family,
            typeface,
            size_f,
            direction,
            tuple(glyph_ids),
            tuple(glyph_positions),
            tuple(clusters),
            width,
        )
        if len(self._segment_cache) >= 2048:
            self._segment_cache.pop(next(iter(self._segment_cache)))
        self._segment_cache[cache_key] = base_run
        if source_start == 0:
            return base_run
        return ShapedGlyphRun(
            source_start,
            source_start + len(text),
            font_family,
            typeface,
            size_f,
            direction,
            base_run.glyph_ids,
            base_run.positions,
            tuple(
                ShapedCluster(
                    source_start + c.start,
                    source_start + c.end,
                    c.x,
                    c.width,
                    c.rtl,
                )
                for c in base_run.clusters
            ),
            width,
        )

    def shape(
        self, text: str, config: Any, resolver: Any, *, base_direction: str = "auto"
    ) -> ShapedText | None:
        """Shape text using per-family files declared in ``FontConfig``."""
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        base = self._base_direction(text, base_direction)
        if not text:
            return ShapedText((), (), 0.0)
        shape_key: tuple[str, Any, int, str] | None = (text, config, id(resolver), base)
        try:
            hash(shape_key)
        except TypeError:
            shape_key = None
        cached = self._shape_cache.get(shape_key) if shape_key is not None else None
        if cached is not None and cached[0] is resolver:
            return cached[1]
        font_runs = resolver.resolve_runs(config, text)
        pieces: list[tuple[Any, int, int, str, str]] = []
        path_resolver = getattr(resolver, "font_path_for_family", None)
        for font_run in font_runs:
            path = (
                path_resolver(font_run.family, config)
                if callable(path_resolver)
                else config.path_for_family(font_run.family)
            )
            if path is None:
                # HarfBuzz glyph IDs must come from the same font file used for
                # painting. Defer this run to the platform renderer when the
                # resolved system face has no file supplied by the consumer.
                if shape_key is not None:
                    if len(self._shape_cache) >= 1024:
                        self._shape_cache.pop(next(iter(self._shape_cache)))
                    self._shape_cache[shape_key] = (resolver, None)
                return None
            for start, end, direction in self._directional_spans(font_run.text, base):
                pieces.append((font_run, start, end, direction, path))
        if base == "rtl":
            pieces.reverse()
        if len(pieces) == 1:
            font_run, local_start, local_end, direction, path = pieces[0]
            shaped = self._shape_segment(
                font_run.text[local_start:local_end],
                path=path,
                size=config.size,
                direction=direction,
                font_family=font_run.family,
                typeface=font_run.typeface,
                source_start=font_run.start + local_start,
            )
            result = ShapedText((shaped,), shaped.clusters, shaped.width)
            if shape_key is not None:
                if len(self._shape_cache) >= 1024:
                    self._shape_cache.pop(next(iter(self._shape_cache)))
                self._shape_cache[shape_key] = (resolver, result)
            return result
        shaped_runs: list[tuple[float, ShapedGlyphRun]] = []
        x_offset = 0.0
        all_clusters: list[ShapedCluster] = []
        for font_run, local_start, local_end, direction, path in pieces:
            source_start = font_run.start + local_start
            shaped = self._shape_segment(
                font_run.text[local_start:local_end],
                path=path,
                size=config.size,
                direction=direction,
                font_family=font_run.family,
                typeface=font_run.typeface,
                source_start=source_start,
            )
            shaped_runs.append((x_offset, shaped))
            all_clusters.extend(
                ShapedCluster(c.start, c.end, c.x + x_offset, c.width, c.rtl)
                for c in shaped.clusters
            )
            x_offset += shaped.width
        positioned_runs = tuple(
            ShapedGlyphRun(
                run.start,
                run.end,
                run.font_family,
                run.typeface,
                run.font_size,
                run.direction,
                run.glyph_ids,
                tuple((x + offset, y) for x, y in run.positions),
                tuple(
                    ShapedCluster(c.start, c.end, c.x + offset, c.width, c.rtl)
                    for c in run.clusters
                ),
                run.width,
            )
            for offset, run in shaped_runs
        )
        all_clusters.sort(key=lambda item: item.x)
        result = ShapedText(positioned_runs, tuple(all_clusters), x_offset)
        if shape_key is not None:
            if len(self._shape_cache) >= 1024:
                self._shape_cache.pop(next(iter(self._shape_cache)))
            self._shape_cache[shape_key] = (resolver, result)
        return result


__all__ = ["HarfBuzzShaper", "ShapedCluster", "ShapedGlyphRun", "ShapedText"]