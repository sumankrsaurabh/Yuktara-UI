"""Shared tree painter backed by Android's Skia raster Canvas and SDL3 textures."""
from __future__ import annotations

from ctypes import c_int32
from functools import lru_cache
from importlib.resources import files

from core.typography import FontConfig
from .sdl3 import PixelFrame
from text import TextMeasurer
from rendering.backend import RendererCapabilities


def _color(value):
    from java import jint
    return jint(c_int32(value).value)


@lru_cache(maxsize=16)
def _typeface(family, weight, italic):
    from android.graphics import Typeface
    name = {"bold": "Bold", "semibold": "SemiBold", "medium": "Medium"}.get(weight, "Regular")
    if italic:
        name = "Italic" if name == "Regular" else name + "Italic"
    prefix = "Inter" if family == "Inter" and not italic else "SourceSans3"
    return Typeface.createFromFile(str(files("assets").joinpath("fonts", f"{prefix}-{name}.ttf")))


@lru_cache(maxsize=128)
def _font_paint(config):
    from android.graphics import Paint
    paint = Paint(Paint.ANTI_ALIAS_FLAG | Paint.SUBPIXEL_TEXT_FLAG)
    paint.setTypeface(_typeface(config.family, config.weight, config.italic))
    paint.setTextSize(float(config.size))
    return paint


class AndroidMetrics(TextMeasurer):
    def __init__(self):
        super().__init__(font_resolver=self)
        self.measure_text = lru_cache(maxsize=4096)(self._width)

    def _width(self, config, text):
        return _font_paint(config).measureText(text)

    def _font(self, config):
        return _font_paint(config)

    def _font_metrics(self, font):
        metrics = font.getFontMetrics()
        return -metrics.ascent, metrics.descent, metrics.leading


@lru_cache(maxsize=256)
def _svg(source):
    from com.caverock.androidsvg import SVG
    return SVG.getFromString(source)


class AndroidSkiaRenderer:
    capabilities = RendererCapabilities("android-skia", svg=True)

    def __init__(self, size):
        from android.graphics import Paint
        self.paint = Paint(Paint.ANTI_ALIAS_FLAG)
        self.resize(size)

    def create_text_measurer(self):
        return AndroidMetrics()

    def resize(self, size):
        from android.graphics import Bitmap, Canvas
        from java.nio import ByteBuffer
        if getattr(self, "size", None) == size:
            return
        self.size = size
        self.bitmap = Bitmap.createBitmap(size.pixel_width, size.pixel_height, Bitmap.Config.ARGB_8888)
        self.buffer = ByteBuffer.allocate(self.bitmap.getByteCount())
        self.canvas = Canvas(self.bitmap)
        self.canvas.scale(float(size.scale), float(size.scale_y or size.scale))

    def pixel_frame(self):
        self.buffer.rewind()
        self.bitmap.copyPixelsToBuffer(self.buffer)
        return PixelFrame(self.size.pixel_width, self.size.pixel_height,
                          bytes(self.buffer.array()), self.bitmap.getRowBytes())

    def clear(self, color=0xffffffff):
        self.bitmap.eraseColor(_color(color))

    def save(self):
        self.canvas.save()

    def restore(self):
        self.canvas.restore()

    def _paint(self, color, width=None):
        from android.graphics import Paint
        paint = self.paint
        paint.setStyle(Paint.Style.FILL if width is None else Paint.Style.STROKE)
        paint.setStrokeWidth(float(width or 0))
        paint.setColor(_color(color))
        return paint

    @staticmethod
    def _path(x, y, width, height, radius):
        from android.graphics import Path, RectF
        radii = radius if isinstance(radius, (list, tuple)) else (radius,) * 4
        path = Path()
        path.addRoundRect(RectF(x, y, x + width, y + height),
                          [float(r) for r in radii for _ in range(2)], Path.Direction.CW)
        return path

    @staticmethod
    def _polygon(points):
        from android.graphics import Path
        path = Path()
        path.moveTo(*points[0])
        for point in points[1:]:
            path.lineTo(*point)
        path.close()
        return path

    def clip_polygon(self, points):
        self.canvas.clipPath(self._polygon(points))

    def draw_polygon(self, points, color, *, stroke_width=0.0, blur=0.0):
        self.canvas.drawPath(self._polygon(points), self._paint(color, stroke_width or None))

    def clip_rect(self, x, y, width, height, radius=0):
        if radius:
            self.canvas.clipPath(self._path(x, y, width, height, radius))
        else:
            self.canvas.clipRect(float(x), float(y), float(x + width), float(y + height))

    clip_rounded_rect = clip_rect

    def draw_rect(self, x, y, width, height, color, *, radius=0):
        paint = self._paint(color)
        if radius:
            self.canvas.drawPath(self._path(x, y, width, height, radius), paint)
        else:
            self.canvas.drawRect(x, y, x + width, y + height, paint)

    def draw_stroke_rect(self, x, y, width, height, color, *, stroke_width=1, radius=0):
        self.canvas.drawPath(self._path(x, y, width, height, radius), self._paint(color, stroke_width))

    def draw_linear_gradient_rect(self, x, y, width, height, colors, *, vertical=False, radius=0):
        from android.graphics import LinearGradient, Shader
        gradient = LinearGradient(x, y, x if vertical else x + width, y + height if vertical else y,
                                  [_color(c) for c in colors], None, Shader.TileMode.CLAMP)
        self.paint.setShader(gradient)
        try:
            self.draw_rect(x, y, width, height, 0xffffffff, radius=radius)
        finally:
            self.paint.setShader(None)

    def draw_text(self, text, x, baseline_y, *, color=0xff000000, font=None):
        paint = _font_paint(font or FontConfig())
        paint.setColor(_color(color))
        self.canvas.drawText(text, x, baseline_y, paint)

    def draw_line(self, x1, y1, x2, y2, color, *, stroke_width=1):
        self.canvas.drawLine(x1, y1, x2, y2, self._paint(color, stroke_width))

    def draw_circle(self, center_x, center_y, radius, color, *, stroke_width=None):
        self.canvas.drawCircle(center_x, center_y, radius, self._paint(color, stroke_width))

    def draw_arc(self, x, y, width, height, start_angle, sweep_angle, color, *, stroke_width=1):
        self.canvas.drawArc(x, y, x + width, y + height, start_angle, sweep_angle,
                            False, self._paint(color, stroke_width))

    def draw_svg(self, svg, x, y, width, height, *, color=None):
        from android.graphics import RectF
        if color is not None:
            svg = svg.replace("currentColor", f"#{color & 0xffffff:06x}")
        _svg(svg).renderToCanvas(self.canvas, RectF(x, y, x + width, y + height))
