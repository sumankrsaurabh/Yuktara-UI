from __future__ import annotations
from collections import OrderedDict
import os
from typing import Any
from pathlib import Path
from core.typography import FontConfig, FontRun

_native_font_supports = None
_native_font_supports_loaded = False


def _get_native_font_supports():
    global _native_font_supports, _native_font_supports_loaded
    if _native_font_supports_loaded:
        return _native_font_supports
    _native_font_supports_loaded = True
    try:
        from layout import _layout_accel
    except ModuleNotFoundError as exc:
        if exc.name != "layout._layout_accel":
            raise
        return None
    fn = getattr(_layout_accel, "font_supports_text", None)
    _native_font_supports = fn if callable(fn) else None
    return _native_font_supports


class FontResolver:
    """Resolve font families and choose fallbacks for unsupported glyphs.

    The resolver segments text at grapheme boundaries and probes Skia's
    ``Typeface.unicharToGlyph`` when that API is available. If the installed
    Skia binding cannot expose glyph coverage, it safely falls back to the
    configured primary face instead of guessing. This is font fallback, not a
    full shaping engine: bidirectional reordering and script shaping need a
    HarfBuzz/SkParagraph backend.
    """

    def __init__(self, skia_module=None, *, max_cached_runs: int = 512) -> None:
        self._skia = skia_module
        self._cache: dict[tuple[str, str | None, str, bool], Any] = {}
        self._font_path_cache: dict[tuple[str, FontConfig, str | None], str | None] = {}
        self._resolved_face_cache: dict[tuple[str, FontConfig, str | None], Any] = {}
        self._font_cache: dict[tuple[int, float], tuple[Any, Any]] = {}
        self._font_bytes_cache: dict[str, bytes] = {}
        self._native_supports = _get_native_font_supports()
        self._run_cache: OrderedDict[tuple[FontConfig, str], tuple[FontRun, ...]] = OrderedDict()
        self._max_cached_runs = max(0, int(max_cached_runs))
        self._font_manager = None

    def _module(self):
        if self._skia is None:
            try:
                from dependencies import ensure_skia_python
                ensure_skia_python()
                import skia
            except Exception as exc:
                raise RuntimeError(
                    "Yuktara UI could not prepare Skia Python (skia-python 144.1). "
                    "Check the network connection or disable automatic setup with "
                    "YUKTARA_UI_NO_AUTO_INSTALL=1."
                ) from exc
            self._skia = skia
        return self._skia

    @staticmethod
    def _style(skia, config: FontConfig):
        weights = {
            "normal": skia.FontStyle.kNormal_Weight,
            "medium": skia.FontStyle.kMedium_Weight,
            "semibold": skia.FontStyle.kSemiBold_Weight,
            "bold": skia.FontStyle.kBold_Weight,
        }
        return skia.FontStyle(
            weights[config.weight],
            skia.FontStyle.kNormal_Width,
            skia.FontStyle.kItalic_Slant if config.italic else skia.FontStyle.kUpright_Slant,
        )

    def _load_typeface_file(self, path: str, family: str, skia):
        """Load the exact file used by HarfBuzz so glyph IDs stay compatible."""
        resolved = Path(path).expanduser().resolve()
        if not resolved.is_file():
            raise FileNotFoundError(
                f"Configured font file for {family!r} does not exist: {resolved}"
            )

        if self._font_manager is None:
            manager_type = getattr(skia, "FontMgr", None)
            ref_default = getattr(manager_type, "RefDefault", None)
            if callable(ref_default):
                self._font_manager = ref_default()
        manager_loader = getattr(self._font_manager, "makeFromFile", None)
        if callable(manager_loader):
            face = manager_loader(str(resolved), 0)
        else:
            typeface_loader = getattr(skia.Typeface, "MakeFromFile", None)
            if not callable(typeface_loader):
                raise RuntimeError(
                    "This Skia Python build cannot load explicit font files. "
                    "Expected FontMgr.RefDefault().makeFromFile() or "
                    "Typeface.MakeFromFile()."
                )
            face = typeface_loader(str(resolved), 0)
        if face is None:
            raise ValueError(
                f"Skia could not load configured font file for {family!r}: {resolved}. "
                "Check that the file is a supported font and that its face index is valid."
            )
        return face, str(resolved)

    @staticmethod
    def _bundled_font_path(family: str, config: FontConfig) -> str | None:
        """Find the matching bundled face for a supported family and style."""
        if family not in ("Source Sans 3", "Inter") or (family == "Inter" and config.italic):
            return None
        style_candidates = {
            ("normal", False): ("Regular",),
            ("medium", False): ("Medium", "Regular"),
            ("semibold", False): ("SemiBold", "Bold", "Regular"),
            ("bold", False): ("Bold", "Regular"),
            ("normal", True): ("Italic", "Regular"),
            ("medium", True): ("MediumItalic", "Italic", "Medium", "Regular"),
            ("semibold", True): ("SemiBoldItalic", "BoldItalic", "Italic", "SemiBold", "Regular"),
            ("bold", True): ("BoldItalic", "Italic", "Bold", "Regular"),
        }.get((config.weight, config.italic), ("Regular",))

        search_dirs = []
        override = os.environ.get("YUKTARA_UI_FONT_DIR")
        if override:
            search_dirs.append(Path(override).expanduser())
        # Assets live beside the top-level `core` and `assets` packages after
        # installation. Looking under `core/assets` silently bypassed every
        # bundled face in the source-layout package.
        search_dirs.append(Path(__file__).resolve().parents[1] / "assets" / "fonts")

        for style in style_candidates:
            filename = f"{family.replace(' ', '')}-{style}.ttf"
            for directory in search_dirs:
                candidate = directory / filename
                if candidate.is_file():
                    return str(candidate.resolve())
        return None

    @staticmethod
    def _system_font_path(family: str, config: FontConfig) -> str | None:
        """Find common explicit font files for emoji and Unicode fallbacks."""
        override = os.environ.get("YUKTARA_UI_FONT_DIR")
        search_dirs: list[Path] = []
        if override:
            search_dirs.append(Path(override).expanduser())

        windows_fonts = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        search_dirs.extend([
            windows_fonts,
            Path("/System/Library/Fonts"),
            Path("/System/Library/Fonts/Supplemental"),
            Path("/Library/Fonts"),
            Path("/usr/share/fonts/truetype/noto"),
            Path("/usr/share/fonts/truetype/dejavu"),
            Path("/usr/share/fonts/opentype/noto"),
        ])

        filenames = {
            "Segoe UI Emoji": ("seguiemj.ttf",),
            "Segoe UI Symbol": ("seguisym.ttf",),
            "Segoe UI": ("segoeui.ttf", "segoeuisl.ttf"),
            "Arial Unicode MS": ("arialuni.ttf",),
            "Noto Color Emoji": (
                "NotoColorEmoji.ttf",
                "Noto-COLRv1.ttf",
            ),
            "Noto Sans Symbols 2": ("NotoSansSymbols2-Regular.ttf",),
            "Noto Sans": (
                "NotoSans-Regular.ttf",
                "NotoSansCJK-Regular.ttc",
            ),
            "Noto Sans CJK SC": ("NotoSansCJKsc-Regular.otf", "NotoSansCJK-Regular.ttc"),
            "Noto Sans CJK TC": ("NotoSansCJKtc-Regular.otf", "NotoSansCJK-Regular.ttc"),
            "Noto Sans CJK JP": ("NotoSansCJKjp-Regular.otf", "NotoSansCJK-Regular.ttc"),
            "Noto Sans CJK KR": ("NotoSansCJKkr-Regular.otf", "NotoSansCJK-Regular.ttc"),
            "Apple Symbols": ("Apple Symbols.ttf", "Symbol.ttf"),
            "Apple Color Emoji": ("Apple Color Emoji.ttc", "AppleColorEmoji.ttf"),
            "DejaVu Sans": ("DejaVuSans.ttf",),
            "Symbola": ("Symbola.ttf", "Symbola.otf"),
        }.get(family, ())

        for directory in search_dirs:
            for filename in filenames:
                candidate = directory / filename
                if candidate.is_file():
                    return str(candidate.resolve())
        return None

    def font_path_for_family(self, family: str, config: FontConfig) -> str | None:
        """Return the exact explicit or bundled font file for a family/style."""
        font_dir = os.environ.get("YUKTARA_UI_FONT_DIR")
        cache_key = (family, config, font_dir)
        if cache_key not in self._font_path_cache:
            configured_path = config.path_for_family(family)
            self._font_path_cache[cache_key] = (
                configured_path
                or self._bundled_font_path(family, config)
                or self._system_font_path(family, config)
            )
        return self._font_path_cache[cache_key]

    def _typeface(self, family: str, config: FontConfig):
        cache_key = (family, config, os.environ.get("YUKTARA_UI_FONT_DIR"))
        cached_face = self._resolved_face_cache.get(cache_key)
        if cached_face is not None:
            return cached_face
        configured_path = self.font_path_for_family(family, config)
        path_key = str(Path(configured_path).expanduser().resolve()) if configured_path else None
        key = (family, path_key, config.weight, config.italic)
        if key in self._cache:
            face = self._cache[key]
            self._resolved_face_cache[cache_key] = face
            return face
        skia = self._module()
        if configured_path:
            try:
                face, _ = self._load_typeface_file(configured_path, family, skia)
            except (FileNotFoundError, RuntimeError, ValueError):
                face = None
        else:
            try:
                face = skia.Typeface.MakeFromName(family, self._style(skia, config))
            except (AttributeError, RuntimeError, TypeError, ValueError):
                face = None
        if face is None:
            self._resolved_face_cache[cache_key] = None
            return None
        self._cache[key] = face
        self._resolved_face_cache[cache_key] = face
        return face

    def resolve(self, config: FontConfig):
        """Resolve the preferred face, falling back when that family is absent."""
        for family in (config.family, *config.fallback_families):
            face = self._typeface(family, config)
            if face is not None:
                return face
        raise RuntimeError(
            f"Required font family {config.family!r} is unavailable. "
            "Bundle or install this font family, or explicitly configure another font family."
        )

    def supports_cluster_file(self, path: str, cluster: str) -> bool | None:
        """Probe glyph coverage via the Rust font cmap reader without skia-python."""
        probe = self._native_supports
        if probe is None or not path:
            return None
        data = self._font_bytes_cache.get(path)
        if data is None:
            try:
                data = Path(path).read_bytes()
            except OSError:
                return None
            if len(self._font_bytes_cache) >= 64:
                self._font_bytes_cache.pop(next(iter(self._font_bytes_cache)))
            self._font_bytes_cache[path] = data
        try:
            return bool(probe(data, cluster))
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _supports_cluster(typeface, cluster: str) -> bool | None:
        probe = getattr(typeface, "unicharToGlyph", None)
        if not callable(probe):
            return None
        for character in cluster:
            codepoint = ord(character)
            # Control codes, join controls and variation selectors modify
            # neighbouring glyphs or layout; they do not require standalone cmap entries.
            if codepoint < 0x20 or codepoint == 0x7F:
                continue
            if codepoint in (0x200C, 0x200D) or 0xFE00 <= codepoint <= 0xFE0F:
                continue
            if 0xE0100 <= codepoint <= 0xE01EF:
                continue
            try:
                glyph = int(probe(codepoint))
            except Exception:
                return None
            if glyph in (0, 0xFFFF):
                return False
        return True

    def resolve_runs(self, config: FontConfig, text: str) -> tuple[FontRun, ...]:
        """Split text into contiguous runs with a typeface that covers each cluster."""
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        if not text:
            return ()
        cache_key = (config, text)
        cached = self._run_cache.get(cache_key)
        if cached is not None:
            self._run_cache.move_to_end(cache_key)
            return cached

        # Local import avoids a module cycle: text measurement itself uses this resolver.
        from text.measure import grapheme_spans

        families = (config.family, *config.fallback_families)
        faces = [(family, self._typeface(family, config)) for family in families]
        faces = [(family, face) for family, face in faces if face is not None]
        if not faces:
            raise RuntimeError(
                f"Required font family {config.family!r} is unavailable. "
                "Bundle or install this font family, or explicitly configure another font family."
            )
        selected = []
        for start, end in grapheme_spans(text):
            cluster = text[start:end]
            choice = faces[0]
            probe_available = False
            for candidate in faces:
                support = self._supports_cluster(candidate[1], cluster)
                if support is not None:
                    probe_available = True
                    if support:
                        choice = candidate
                        break
                elif candidate is faces[0]:
                    # Unsupported Skia introspection: retain deterministic primary face.
                    break
            if not probe_available:
                choice = faces[0]
            selected.append((start, end, choice[0], choice[1]))

        runs = []
        run_start, run_end, family, face = selected[0]
        for start, end, next_family, next_face in selected[1:]:
            if next_family == family and next_face is face and start == run_end:
                run_end = end
                continue
            runs.append(FontRun(text[run_start:run_end], run_start, run_end, family, face))
            run_start, run_end, family, face = start, end, next_family, next_face
        runs.append(FontRun(text[run_start:run_end], run_start, run_end, family, face))
        result = tuple(runs)
        if self._max_cached_runs > 0:
            self._run_cache[cache_key] = result
            self._run_cache.move_to_end(cache_key)
            while len(self._run_cache) > self._max_cached_runs:
                self._run_cache.popitem(last=False)
        return result

    def _skia_font(self, typeface, size: float):
        skia = self._module()
        font_size = float(size)
        cache_key = (id(typeface), font_size)
        cached = self._font_cache.get(cache_key)
        if cached is not None:
            return cached[0]
        font = skia.Font(typeface, font_size)
        if len(self._font_cache) >= 256:
            self._font_cache.pop(next(iter(self._font_cache)))
        self._font_cache[cache_key] = (font, typeface)
        return font

    def glyph_widths(self, config: FontConfig, text: str):
        """Return per-codepoint advances or None for backends without bulk metrics."""
        widths = []
        for run in self.resolve_runs(config, text):
            font = self._skia_font(run.typeface, config.size)
            if not hasattr(font, "textToGlyphs") or not hasattr(font, "getWidths"):
                return None
            glyphs = font.textToGlyphs(run.text)
            if len(glyphs) != len(run.text):
                return None
            widths.extend(font.getWidths(glyphs))
        return widths if len(widths) == len(text) else None

    def measure_text(self, config: FontConfig, text: str) -> float:
        """Measure a text string as the sum of its fallback-font runs."""
        if not text:
            return 0.0
        return sum(
            float(self._skia_font(run.typeface, config.size).measureText(run.text))
            for run in self.resolve_runs(config, text)
        )


class FontMetrics:
    def _module(self):
        if self._font_module is None:
            try:
                from dependencies import ensure_skia_python
                ensure_skia_python()
                import skia
            except Exception as exc:
                raise RuntimeError(
                    "Yuktara UI could not prepare Skia Python (skia-python 144.1) "
                    "for text measurement. Check the network connection or disable "
                    "automatic setup with YUKTARA_UI_NO_AUTO_INSTALL=1."
                ) from exc
            self._font_module = skia
            if self._resolver._skia is None:
                self._resolver = FontResolver(skia)
        return self._font_module

    def _font(self, config: FontConfig):
        skia = self._module()
        typeface = self._resolver.resolve(config)
        cache_key = (id(typeface), config.size)
        font = self._font_cache.get(cache_key)
        if font is None:
            font = skia.Font(typeface, config.size)
            if len(self._font_cache) >= 256:
                self._font_cache.pop(next(iter(self._font_cache)))
            # Keep typeface alive alongside the cached SkFont.
            self._font_cache[cache_key] = (font, typeface)
            return font
        return font[0]

    @staticmethod
    def _font_metrics(font):
        metrics = font.getMetrics()
        ascent = abs(float(getattr(metrics, "fAscent", 0.0)))
        descent = max(0.0, float(getattr(metrics, "fDescent", 0.0)))
        leading = max(0.0, float(getattr(metrics, "fLeading", 0.0)))
        if ascent + descent == 0:
            ascent = font.getSize() * 0.8
            descent = font.getSize() * 0.2
        return ascent, descent, leading

