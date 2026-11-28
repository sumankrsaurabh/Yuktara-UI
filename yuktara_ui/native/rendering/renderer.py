"""Small, deterministic Skia raster renderer used by Yuktara UI."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from math import isfinite
from typing import Any

from ..core.typography import FontConfig, FontResolver


def _finite_number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite number.")
    result = float(value)
    if not isfinite(result):
        raise ValueError(f"{name} must be a finite number.")
    return result


@dataclass(frozen=True, slots=True)
class RenderSize:
    width: int
    height: int
    scale: float = 1.0
    scale_y: float | None = None

    def __post_init__(self) -> None:
        for name, value in (("width", self.width), ("height", self.height)):
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError(f"Render {name} must be a positive integer.")
            if value <= 0:
                raise ValueError(f"Render {name} must be a positive integer.")

        for name, value in (("scale", self.scale), ("scale_y", self.scale_y)):
            if value is None and name == "scale_y":
                continue
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError(f"Render {name} must be a finite positive number.")
            result = float(value)
            if not isfinite(result) or result <= 0:
                raise ValueError(f"Render {name} must be a finite positive number.")
            object.__setattr__(self, name, result)

    @property
    def pixel_width(self) -> int:
        return max(1, round(self.width * self.scale))

    @property
    def pixel_height(self) -> int:
        return max(1, round(self.height * (self.scale_y or self.scale)))

    @property
    def content_scale(self) -> float:
        """Uniform scale used for drawing, preventing glyph/component distortion."""
        return min(self.scale, self.scale_y or self.scale)

    @property
    def content_offset_x(self) -> float:
        """Horizontal pixel inset when the backing surface has a wider aspect."""
        return (self.pixel_width - self.width * self.content_scale) / 2

    @property
    def content_offset_y(self) -> float:
        """Vertical pixel inset when the backing surface has a taller aspect."""
        return (self.pixel_height - self.height * self.content_scale) / 2


class SkiaRenderer:
    """Owns a Skia raster surface and exposes safe high-level draw methods.

    The first implementation deliberately uses a CPU raster surface. A
    hardware-accelerated surface can be added behind this interface later,
    without changing component or layout APIs.
    """

    def __init__(
        self,
        size: RenderSize,
        *,
        skia_module: Any = None,
        max_cached_images: int = 64,
    ) -> None:
        if not isinstance(size, RenderSize):
            raise TypeError("size must be a RenderSize instance.")
        if isinstance(max_cached_images, bool) or not isinstance(max_cached_images, int) or max_cached_images < 0:
            raise ValueError("max_cached_images must be a non-negative integer.")
        self.size = size
        self._skia = skia_module
        self._surface = None
        self._canvas = None
        self._fonts = FontResolver(skia_module)
        self._font_cache: dict[tuple[int, float], tuple[Any, Any]] = {}
        self._image_cache: OrderedDict[Any, Any] = OrderedDict()
        self._max_cached_images = max_cached_images
        self._create_surface()

    def _module(self):
        if self._skia is None:
            from .dependencies import ensure_skia_python

            try:
                ensure_skia_python()
                import skia
            except Exception as exc:
                raise RuntimeError(
                    "Yuktara UI could not prepare Skia Python "
                    "(skia-python 144.1). Check the network connection or "
                    f"set YUKTARA_UI_NO_AUTO_INSTALL=1 to disable bootstrapping. Details: {exc}"
                ) from exc
            self._skia = skia
            self._fonts = FontResolver(skia)
        return self._skia

    def _create_surface(self) -> None:
        skia = self._module()
        self._surface = skia.Surface.MakeRasterN32Premul(
            self.size.pixel_width, self.size.pixel_height
        )
        if self._surface is None:
            raise RuntimeError("Skia could not allocate the raster surface.")
        self._canvas = self._surface.getCanvas()
        self._canvas.translate(
            self.size.content_offset_x, self.size.content_offset_y
        )
        self._canvas.scale(self.size.content_scale, self.size.content_scale)

    @property
    def canvas(self):
        return self._canvas

    def clear(self, color: int = 0xFFFFFFFF) -> None:
        self._canvas.clear(color)

    def draw_rect(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        color: int,
        *,
        radius: float = 0.0,
    ) -> None:
        x = _finite_number(x, "x")
        y = _finite_number(y, "y")
        width = _finite_number(width, "width")
        height = _finite_number(height, "height")
        radius = _finite_number(radius, "radius")
        if width < 0 or height < 0 or radius < 0:
            raise ValueError("Rectangle dimensions and radius cannot be negative.")
        if width == 0 or height == 0:
            return
        skia = self._module()
        paint = skia.Paint(AntiAlias=True, Color=color)
        rect = skia.Rect.MakeXYWH(x, y, width, height)
        if radius:
            clamped_radius = min(radius, width / 2.0, height / 2.0)
            self._canvas.drawRoundRect(rect, clamped_radius, clamped_radius, paint)
        else:
            self._canvas.drawRect(rect, paint)

    def draw_stroke_rect(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        color: int,
        *,
        stroke_width: float = 1.0,
        radius: float = 0.0,
    ) -> None:
        """Draw an outlined rectangle without affecting the filled-rect API."""
        x = _finite_number(x, "x")
        y = _finite_number(y, "y")
        width = _finite_number(width, "width")
        height = _finite_number(height, "height")
        stroke_width = _finite_number(stroke_width, "stroke_width")
        radius = _finite_number(radius, "radius")
        if width < 0 or height < 0 or radius < 0 or stroke_width <= 0:
            raise ValueError("Rectangle dimensions and stroke width are invalid.")
        if width == 0 or height == 0:
            return
        skia = self._module()
        paint = skia.Paint(AntiAlias=True, Color=color)
        paint.setStyle(skia.Paint.kStroke_Style)
        paint.setStrokeWidth(stroke_width)
        rect = skia.Rect.MakeXYWH(x, y, width, height)
        if radius:
            clamped_radius = min(radius, width / 2.0, height / 2.0)
            self._canvas.drawRoundRect(rect, clamped_radius, clamped_radius, paint)
        else:
            self._canvas.drawRect(rect, paint)

    @staticmethod
    def _configure_text_font(skia, typeface, size):
        """Create a consistently antialiased, subpixel-positioned Skia font."""
        font = skia.Font(typeface, float(size))
        edging = getattr(getattr(skia.Font, "Edging", None), "kAntiAlias", None)
        if edging is not None and callable(getattr(font, "setEdging", None)):
            font.setEdging(edging)
        if callable(getattr(font, "setSubpixel", None)):
            font.setSubpixel(True)
        hinting = getattr(getattr(skia.Font, "Hinting", None), "kNormal", None)
        if hinting is not None and callable(getattr(font, "setHinting", None)):
            font.setHinting(hinting)
        return font

    def _get_text_font(self, skia, typeface, size: float):
        font_size = float(size)
        cache_key = (id(typeface), font_size)
        font_cache = getattr(self, "_font_cache", None)
        if font_cache is None:
            font_cache = {}
            self._font_cache = font_cache
        cached = font_cache.get(cache_key)
        if cached is not None:
            return cached[0]
        font = self._configure_text_font(skia, typeface, font_size)
        font_cache[cache_key] = (font, typeface)
        return font

    def draw_text(
        self,
        text: str,
        x: float,
        baseline_y: float,
        *,
        color: int = 0xFF202735,
        font: FontConfig | None = None,
    ) -> None:
        if not isinstance(text, str):
            raise TypeError("Text content must be a string.")
        if not text:
            return
        x = _finite_number(x, "x")
        baseline_y = _finite_number(baseline_y, "baseline_y")
        skia = self._module()
        config = font or FontConfig()
        paint = skia.Paint(AntiAlias=True, Color=color)
        cursor_x = x
        for run in self._fonts.resolve_runs(config, text):
            skia_font = self._get_text_font(skia, run.typeface, config.size)
            self._canvas.drawString(run.text, cursor_x, baseline_y, skia_font, paint)
            cursor_x += float(skia_font.measureText(run.text))

    def _put_cached_image(self, cache_key: Any, image: Any) -> None:
        if self._max_cached_images <= 0:
            return
        self._image_cache[cache_key] = image
        self._image_cache.move_to_end(cache_key)
        while len(self._image_cache) > self._max_cached_images:
            self._image_cache.popitem(last=False)

    def _load_image(self, source):
        """Decode a path/encoded buffer or accept an already decoded Skia image."""
        if callable(getattr(source, "width", None)) and callable(getattr(source, "height", None)):
            return source
        if isinstance(source, memoryview):
            source = source.tobytes()
        if isinstance(source, bytearray):
            source = bytes(source)
        if isinstance(source, bytes):
            cache_key = ("bytes", hash(source), len(source))
            encoded = source
        elif isinstance(source, str) or hasattr(source, "__fspath__"):
            from pathlib import Path
            path = Path(source).expanduser()
            stat = path.stat()
            cache_key = ("path", str(path.resolve()), stat.st_mtime_ns, stat.st_size)
            encoded = None
        else:
            raise TypeError("Image source must be a path, encoded bytes or Skia image")
        cached = self._image_cache.get(cache_key)
        if cached is not None:
            self._image_cache.move_to_end(cache_key)
            return cached
        if encoded is None:
            from pathlib import Path
            encoded = Path(source).expanduser().read_bytes()
        skia = self._module()
        image = skia.Image.MakeFromEncoded(encoded)
        if image is None:
            raise ValueError("Skia could not decode the supplied image data")
        self._put_cached_image(cache_key, image)
        return image

    @staticmethod
    def _sampling_options(skia):
        filter_mode = getattr(getattr(skia, "FilterMode", None), "kLinear", None)
        mipmap_mode = getattr(getattr(skia, "MipmapMode", None), "kLinear", None)
        if filter_mode is not None and mipmap_mode is not None:
            try:
                return skia.SamplingOptions(filter_mode, mipmap_mode)
            except TypeError:
                pass
        if filter_mode is not None:
            try:
                return skia.SamplingOptions(filter_mode)
            except TypeError:
                pass
        return skia.SamplingOptions()

    def draw_image(self, source, x: float, y: float, width: float, height: float, *,
                   fit: str = "contain", radius: float = 0.0, opacity: float = 1.0) -> None:
        """Draw an image into a native rectangle with contain/cover/fill fitting."""
        x = _finite_number(x, "x")
        y = _finite_number(y, "y")
        width = _finite_number(width, "width")
        height = _finite_number(height, "height")
        radius = _finite_number(radius, "radius")
        opacity = _finite_number(opacity, "opacity")
        if width < 0 or height < 0 or radius < 0 or not 0 <= opacity <= 1:
            raise ValueError("Image bounds, radius or opacity are invalid")
        if fit not in {"contain", "cover", "fill", "none"}:
            raise ValueError("fit must be contain, cover, fill or none")
        if width == 0 or height == 0 or opacity == 0:
            return
        skia = self._module()
        image = self._load_image(source)
        image_width = float(image.width())
        image_height = float(image.height())
        if image_width <= 0 or image_height <= 0:
            return
        src = skia.Rect.MakeXYWH(0, 0, image_width, image_height)
        dst_x, dst_y, dst_width, dst_height = x, y, width, height
        if fit == "contain":
            scale = min(width / image_width, height / image_height)
            dst_width = image_width * scale
            dst_height = image_height * scale
            dst_x += (width - dst_width) / 2
            dst_y += (height - dst_height) / 2
        elif fit == "none":
            dst_width = image_width
            dst_height = image_height
            dst_x += (width - dst_width) / 2
            dst_y += (height - dst_height) / 2
        elif fit == "cover":
            scale = max(width / image_width, height / image_height)
            crop_width = width / scale
            crop_height = height / scale
            src_x = (image_width - crop_width) / 2
            src_y = (image_height - crop_height) / 2
            src = skia.Rect.MakeXYWH(src_x, src_y, crop_width, crop_height)
        dst = skia.Rect.MakeXYWH(dst_x, dst_y, dst_width, dst_height)
        paint = skia.Paint(AntiAlias=True)
        if opacity < 1:
            paint.setAlphaf(opacity)
        self._canvas.save()
        try:
            if radius > 0 and callable(getattr(self._canvas, "clipRRect", None)):
                clamped_radius = min(radius, width / 2.0, height / 2.0)
                clip_rect = skia.Rect.MakeXYWH(x, y, width, height)
                clip_rrect = skia.RRect.MakeRectXY(clip_rect, clamped_radius, clamped_radius)
                self._canvas.clipRRect(clip_rrect, True)
            else:
                self._canvas.clipRect(skia.Rect.MakeXYWH(x, y, width, height))
            self._canvas.drawImageRect(image, src, dst, self._sampling_options(skia), paint)
        finally:
            self._canvas.restore()

    def draw_glyph_run(self, glyph_ids, positions, x: float, baseline_y: float, *,
                       color: int = 0xFF202735, typeface=None, size: float = 14.0) -> None:
        """Draw pre-shaped HarfBuzz glyph IDs at measured local positions.

        Glyph IDs are valid only for the exact typeface supplied by the shaping
        backend. This method intentionally does not attempt font fallback.
        """
        if not glyph_ids:
            return
        if typeface is None:
            raise ValueError("A typeface is required to draw pre-shaped glyph IDs.")
        if len(glyph_ids) != len(positions):
            raise ValueError("glyph_ids and positions must have equal lengths.")
        x = _finite_number(x, "x")
        baseline_y = _finite_number(baseline_y, "baseline_y")
        size = _finite_number(size, "size")
        if size <= 0:
            raise ValueError("size must be positive.")
        skia = self._module()
        builder_type = getattr(skia, "TextBlobBuilder", None)
        if builder_type is None or not callable(getattr(self._canvas, "drawTextBlob", None)):
            raise RuntimeError(
                "This Skia Python build does not expose TextBlobBuilder.allocRunPos "
                "and Canvas.drawTextBlob; pre-shaped text cannot be rendered."
            )
        paint = skia.Paint(AntiAlias=True, Color=color)
        font = self._get_text_font(skia, typeface, size)
        points = [skia.Point(float(px), float(py)) for px, py in positions]
        builder = builder_type()
        builder.allocRunPos(font, list(map(int, glyph_ids)), points)
        blob = builder.make()
        if blob is None:
            return
        self._canvas.drawTextBlob(blob, x, baseline_y, paint)

    def save(self) -> int:
        return self._canvas.save()

    def save_layer(self, opacity: float = 1.0) -> int:
        """Save a compositing layer whose contents use the supplied opacity."""
        opacity = _finite_number(opacity, "opacity")
        if not 0.0 <= opacity <= 1.0:
            raise ValueError("Layer opacity must be between 0 and 1.")
        skia = self._module()
        paint = skia.Paint()
        paint.setAlphaf(opacity)
        return self._canvas.saveLayer(None, paint)

    def clip_rect(self, x: float, y: float, width: float, height: float) -> None:
        x = _finite_number(x, "x")
        y = _finite_number(y, "y")
        width = _finite_number(width, "width")
        height = _finite_number(height, "height")
        skia = self._module()
        self._canvas.clipRect(skia.Rect.MakeXYWH(x, y, width, height))

    def restore(self) -> None:
        self._canvas.restore()

    def snapshot(self):
        """Return an immutable Skia image snapshot of the current frame."""
        return self._surface.makeImageSnapshot()

    def to_png_bytes(self) -> bytes:
        """Encode the current frame as PNG bytes."""
        skia = self._module()
        data = self.snapshot().encodeToData(skia.kPNG, 100)
        if data is None:
            raise RuntimeError("Skia failed to encode the frame as PNG.")
        return bytes(data)

    def resize(self, size: RenderSize) -> None:
        if not isinstance(size, RenderSize):
            raise TypeError("size must be a RenderSize instance.")
        if size == self.size:
            return
        self.size = size
        self._create_surface()