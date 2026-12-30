"""Desktop Skia renderer implemented by the required Rust extension."""
from __future__ import annotations

import logging
import re
from pathlib import Path

from backends.fonts import FontResolver
from core.typography import FontConfig
from rendering.backend import RendererCapabilities

try:
    from layout._layout_accel import NativeSkiaSurface
except ModuleNotFoundError as exc:
    if exc.name != "layout._layout_accel":
        raise
    NativeSkiaSurface = None


_LOGGER = logging.getLogger(__name__)


class RustSkiaRenderer:
    """Rust-backed Skia renderer using CPU raster or SDL Ganesh/OpenGL."""

    def __init__(self, size, window=None) -> None:
        self._validate_size(size)
        if NativeSkiaSurface is None:
            raise RuntimeError(
                "The Rust layout/render extension is required for desktop SDL. "
                "Install Yuktara UI with its Rust build dependencies or build the "
                "extension with maturin."
            )
        self.size = size
        self.window = window
        self._gpu = window is not None and window.gpu_backend == "opengl"
        self._fonts = FontResolver()
        self._font_data_cache: dict[str, bytes] = {}
        self._serialized_typefaces = {}
        self._legacy_resize_warning_emitted = False
        self.capabilities = RendererCapabilities(
            name="rust-skia-opengl" if self._gpu else "rust-skia-cpu",
            hardware_accelerated=bool(
                self._gpu and getattr(window, "hardware_accelerated", False)
            ),
            images=True,
            svg=True,
            shaped_text=True,
            layers=True,
            backdrop_blur=True,
        )
        self._surface = self._new_surface(size)

    @staticmethod
    def _validate_size(size) -> None:
        required = (
            "pixel_width",
            "pixel_height",
            "content_scale",
            "content_offset_x",
            "content_offset_y",
        )
        if any(not hasattr(size, name) for name in required):
            raise TypeError("size must provide RenderSize dimensions and scale")

    def _new_surface(self, size):
        scale = size.content_scale
        if self._gpu:
            _, (pixel_width, pixel_height) = self.window.get_sizes()
            return NativeSkiaSurface.new_gpu(
                self.window,
                pixel_width,
                pixel_height,
                scale,
                size.content_offset_x,
                size.content_offset_y,
            )
        return NativeSkiaSurface(
            size.pixel_width,
            size.pixel_height,
            scale,
            size.content_offset_x,
            size.content_offset_y,
        )

    def _font_data(self, path: str | None) -> bytes | None:
        if path is None:
            return None
        data = self._font_data_cache.get(path)
        if data is None:
            data = Path(path).expanduser().read_bytes()
            self._font_data_cache[path] = data
            if len(self._font_data_cache) > 32:
                self._font_data_cache.pop(next(iter(self._font_data_cache)))
        return data

    def enable_gpu(self, window) -> None:
        """Verify the GPU surface was created for the active SDL window."""
        if not self._gpu or self.window is not window:
            raise RuntimeError(
                "OpenGL rendering was not initialized for this SDL window"
            )

    @staticmethod
    def _color(value):
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError("color must be an ARGB integer")
        if not 0 <= value <= 0xFFFFFFFF:
            raise ValueError("color must be between 0 and 0xFFFFFFFF")
        return value

    def create_text_measurer(self):
        from text import HarfBuzzShaper, TextMeasurer

        return TextMeasurer(font_resolver=self._fonts, shaper=HarfBuzzShaper())

    def clear(self, color: int = 0xFFFFFFFF) -> None:
        self._surface.clear(self._color(color))

    def paint_simple_tree(self, root, *, clear_color=None, default_text_color=0xFF000000) -> bool:
        paint_tree = getattr(self._surface, "paint_simple_tree", None)
        if not callable(paint_tree):
            return False
        parsed_clear = (
            None if clear_color is None else self._color(clear_color)
        )
        parsed_text_color = self._color(
            0xFF000000 if default_text_color is None else default_text_color
        )
        try:
            return bool(paint_tree(root, parsed_clear, parsed_text_color))
        except TypeError as exc:
            if "positional argument" in str(exc):
                return False
            raise

    def draw_shadow_rect(
        self, x, y, width, height, *, level, radius=0.0, shadow_color=0xFF000000
    ) -> None:
        from themes.elevation import Elevation

        shadow_color = self._color(shadow_color)
        base_alpha = (shadow_color >> 24) & 0xFF
        rgb = shadow_color & 0x00FFFFFF
        for layer in Elevation.from_level(level).layers:
            alpha = round(base_alpha * layer.alpha)
            if alpha:
                self._surface.draw_shadow_layer(
                    x,
                    y,
                    width,
                    height,
                    layer.sigma,
                    layer.offset_y,
                    radius,
                    (alpha << 24) | rgb,
                )

    def draw_rect(self, x, y, width, height, color, *, radius=0.0) -> None:
        if isinstance(radius, (tuple, list)):
            if len(radius) != 4:
                raise ValueError("radius must be one value or four corner values")
            radii = tuple(radius)
            uniform_radius = 0.0
        else:
            radii = (0.0, 0.0, 0.0, 0.0)
            uniform_radius = radius
        self._surface.draw_rect(
            x, y, width, height, self._color(color), uniform_radius, radii
        )

    def draw_linear_gradient_rect(
        self, x, y, width, height, colors, *, vertical=False, radius=0.0
    ) -> None:
        self._surface.draw_linear_gradient_rect(
            x,
            y,
            width,
            height,
            tuple(self._color(value) for value in colors),
            vertical,
            radius,
        )

    def draw_radial_gradient_rect(
        self,
        x,
        y,
        width,
        height,
        center_x,
        center_y,
        gradient_radius,
        colors,
        *,
        radius=0.0,
    ) -> None:
        self._surface.draw_radial_gradient_rect(
            x,
            y,
            width,
            height,
            center_x,
            center_y,
            gradient_radius,
            tuple(self._color(value) for value in colors),
            radius,
        )

    def draw_gradient_stroke_rect(
        self,
        x,
        y,
        width,
        height,
        colors,
        *,
        stroke_width=2.0,
        radius=0.0,
        angle_deg=0.0,
    ) -> None:
        if isinstance(radius, (tuple, list)):
            radius = max(radius)
        self._surface.draw_gradient_stroke_rect(
            x,
            y,
            width,
            height,
            tuple(self._color(value) for value in colors),
            stroke_width,
            radius,
            angle_deg,
        )

    def draw_backdrop_blur(
        self, x, y, width, height, *, sigma=12.0, radius=0.0, refraction=False
    ) -> None:
        self._surface.draw_backdrop_blur(
            x, y, width, height, sigma, radius, refraction
        )

    def draw_liquid_glass_overlay(
        self, x, y, width, height, *, radius=0.0, dark=False
    ) -> None:
        self._surface.draw_liquid_glass_overlay(
            x, y, width, height, radius, dark
        )

    def draw_stroke_rect(
        self, x, y, width, height, color, *, stroke_width=1.0, radius=0.0
    ) -> None:
        if isinstance(radius, (tuple, list)):
            if len(radius) != 4:
                raise ValueError("radius must be one value or four corner values")
            radii = tuple(radius)
            uniform_radius = 0.0
        else:
            radii = (0.0, 0.0, 0.0, 0.0)
            uniform_radius = radius
        self._surface.draw_stroke_rect(
            x,
            y,
            width,
            height,
            self._color(color),
            stroke_width,
            uniform_radius,
            radii,
        )

    def draw_line(self, x1, y1, x2, y2, color, *, stroke_width=1.0) -> None:
        self._surface.draw_line(
            x1, y1, x2, y2, self._color(color), stroke_width
        )

    def draw_circle(self, center_x, center_y, radius, color, *, stroke_width=None):
        return self._surface.draw_circle(
            center_x, center_y, radius, self._color(color), stroke_width
        )

    def draw_arc(
        self,
        center_x,
        center_y,
        radius,
        start_angle,
        sweep_angle,
        color,
        *,
        stroke_width=1.0,
    ) -> None:
        self._surface.draw_arc(
            center_x,
            center_y,
            radius,
            start_angle,
            sweep_angle,
            self._color(color),
            stroke_width,
        )

    def draw_text(self, text, x, baseline_y, *, color=0xFF000000, font=None) -> None:
        if not isinstance(text, str):
            raise TypeError("Text content must be a string.")
        if not text:
            return
        config = font or FontConfig()
        weight = {"normal": 0, "medium": 1, "semibold": 2, "bold": 3}[config.weight]
        cursor_x = x
        runs = self._fonts.resolve_runs(config, text)
        for index, run in enumerate(runs):
            path = self._fonts.font_path_for_family(run.family, config)
            font_data = self._font_data(path)
            self._surface.draw_text(
                run.text,
                cursor_x,
                baseline_y,
                self._color(color),
                config.size,
                font_data,
                run.family,
                weight,
                config.italic,
            )
            if index + 1 < len(runs):
                cursor_x += self._surface.measure_text(
                    run.text,
                    config.size,
                    font_data,
                    run.family,
                    weight,
                    config.italic,
                )

    def draw_text_clusters(self, clusters, x, baseline_y, *, color=0xFF000000, font=None):
        config = font or FontConfig()
        weight = {"normal": 0, "medium": 1, "semibold": 2, "bold": 3}[config.weight]
        batches = {}
        for text, offset_x in clusters:
            if not isinstance(text, str):
                raise TypeError("Text clusters must be strings.")
            if not text:
                continue
            for run in self._fonts.resolve_runs(config, text):
                batches.setdefault(run.family, []).append((run.text, offset_x))

        color = self._color(color)
        for family, positioned_clusters in batches.items():
            path = self._fonts.font_path_for_family(family, config)
            font_data = self._font_data(path)
            draw_clusters = getattr(self._surface, "draw_text_clusters", None)
            if callable(draw_clusters):
                draw_clusters(
                    tuple(positioned_clusters),
                    x,
                    baseline_y,
                    color,
                    config.size,
                    font_data,
                    family,
                    weight,
                    config.italic,
                )
                continue
            for text, offset_x in positioned_clusters:
                self._surface.draw_text(
                    text,
                    x + offset_x,
                    baseline_y,
                    color,
                    config.size,
                    font_data,
                    family,
                    weight,
                    config.italic,
                )

    def draw_glyph_run(
        self, glyph_ids, positions, x, baseline_y, *, color=0xFF000000, typeface=None, size=14.0
    ) -> None:
        if typeface is None:
            raise ValueError("A typeface is required to draw shaped glyphs.")
        raw_font_data = typeface if isinstance(typeface, bytes) else getattr(typeface, "font_data", None)
        if isinstance(raw_font_data, bytes):
            draw_raw = getattr(self._surface, "draw_glyph_run_with_font_data", None)
            if callable(draw_raw):
                draw_raw(
                    glyph_ids,
                    positions,
                    x,
                    baseline_y,
                    self._color(color),
                    raw_font_data,
                    size,
                )
                return
        key = id(typeface)
        cached = self._serialized_typefaces.get(key)
        if cached is None or cached[0] is not typeface:
            serialized = bytes(typeface.serialize())
            cached = (typeface, serialized)
            self._serialized_typefaces[key] = cached
            if len(self._serialized_typefaces) > 128:
                self._serialized_typefaces.pop(next(iter(self._serialized_typefaces)))
        self._surface.draw_glyph_run(
            glyph_ids,
            positions,
            x,
            baseline_y,
            self._color(color),
            cached[1],
            size,
        )

    def draw_svg(self, svg, x, y, width, height, *, color) -> None:
        if not isinstance(svg, str) or "<svg" not in svg:
            raise TypeError("svg must be an SVG markup string")
        color = self._color(color)
        alpha = (color >> 24) & 0xFF
        tint = f"#{color & 0xFFFFFF:06x}"
        markup = svg.replace("currentColor", tint)
        if "viewBox=" in markup:
            markup = re.sub(
                r"<svg\b([^>]*)>",
                lambda match: "<svg"
                + re.sub(r'\s(?:width|height)="[^"]*"', "", match.group(1))
                + ">",
                markup,
                count=1,
            )
        markup = markup.replace("<svg ", f'<svg opacity="{alpha / 255:.6f}" ', 1)
        self._surface.draw_svg(markup, x, y, width, height, alpha / 255.0)

    def draw_image(
        self,
        source,
        x,
        y,
        width,
        height,
        *,
        fit="contain",
        radius=0.0,
        opacity=1.0,
    ) -> None:
        if isinstance(source, memoryview):
            encoded = source.tobytes()
        elif isinstance(source, bytearray):
            encoded = bytes(source)
        elif isinstance(source, bytes):
            encoded = source
        elif isinstance(source, (str, Path)) or hasattr(source, "__fspath__"):
            encoded = Path(source).expanduser().read_bytes()
        else:
            encode = getattr(source, "encodeToData", None)
            if not callable(encode):
                encode = getattr(source, "encode_to_data", None)
            if not callable(encode):
                raise TypeError(
                    "Image source must be a path, encoded bytes or Skia image"
                )
            data = encode()
            if data is None:
                raise ValueError("Skia could not encode the supplied image")
            encoded = bytes(data)
        self._surface.draw_image(
            encoded, x, y, width, height, fit, radius, opacity
        )

    def save(self) -> int:
        return self._surface.save()

    def save_layer(self, opacity: float = 1.0) -> int:
        return self._surface.save_layer(opacity)

    def restore(self) -> None:
        self._surface.restore()

    def clip_rect(self, x, y, width, height) -> None:
        self._surface.clip_rect(x, y, width, height)

    def draw_polygon(self, points, color, *, stroke_width=0.0, blur=0.0):
        self._surface.draw_polygon(points, self._color(color), stroke_width, blur)

    def clip_polygon(self, points):
        self._surface.clip_polygon(points)

    def clip_rounded_rect(self, x, y, width, height, radius) -> None:
        if isinstance(radius, (tuple, list)):
            if len(radius) != 4:
                raise ValueError("radius must be one value or four corner values")
            radii = tuple(radius)
            uniform_radius = 0.0
        else:
            radii = (0.0, 0.0, 0.0, 0.0)
            uniform_radius = radius
        self._surface.clip_rounded_rect(
            x, y, width, height, uniform_radius, radii
        )

    def pixel_frame(self):
        if self._gpu:
            raise RuntimeError("The GPU renderer presents directly to the SDL window")
        from .sdl3 import PixelFrame

        row_bytes = self.size.pixel_width * 4
        return PixelFrame(
            self.size.pixel_width,
            self.size.pixel_height,
            self._surface.rgba_pixels(),
            row_bytes,
        )

    def present_to_sdl(self, window, *, dirty_rects=None) -> bool:
        if self._gpu:
            return False
        if dirty_rects:
            present = getattr(window, "present", None)
            if callable(present):
                present(self.pixel_frame(), dirty_rects=dirty_rects)
                return True
        present_surface = getattr(window, "present_surface", None)
        return bool(callable(present_surface) and present_surface(self._surface))

    def to_png_bytes(self) -> bytes:
        return self._surface.png_bytes()

    def flush_gpu(self) -> None:
        if not self._gpu:
            raise RuntimeError("flush_gpu is only available for the OpenGL renderer")
        self._surface.flush_gpu()

    def release_gpu(self) -> None:
        if not self._gpu:
            return
        self._surface.release_gpu()
        self._gpu = False
        self.window = None
        self.capabilities = RendererCapabilities(
            name="rust-skia-cpu",
            images=True,
            svg=True,
            shaped_text=True,
            layers=True,
            backdrop_blur=True,
        )

    def resize(self, size) -> None:
        self._validate_size(size)
        if size == self.size:
            return
        if self._gpu:
            _, (pixel_width, pixel_height) = self.window.get_sizes()
            self._surface.resize_gpu(
                pixel_width,
                pixel_height,
                size.content_scale,
                size.content_offset_x,
                size.content_offset_y,
            )
        else:
            resize_surface = getattr(self._surface, "resize", None)
            if callable(resize_surface):
                resize_surface(
                    size.pixel_width,
                    size.pixel_height,
                    size.content_scale,
                    size.content_offset_x,
                    size.content_offset_y,
                )
            else:
                if not self._legacy_resize_warning_emitted:
                    _LOGGER.warning(
                        "Native Skia extension lacks in-place CPU resize; "
                        "rebuild it to retain renderer caches during resizing."
                    )
                    self._legacy_resize_warning_emitted = True
                self._surface = self._new_surface(size)
        self.size = size
