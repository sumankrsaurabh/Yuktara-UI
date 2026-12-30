"""CanvasKit primitives. Coordinates stay logical until the canvas transform."""
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

from core.typography import FontConfig
from rendering.backend import RendererCapabilities
from text import TextMeasurer


class Metrics(TextMeasurer):
    def __init__(self, renderer):
        super().__init__(font_resolver=self)
        self.renderer = renderer
        self.measure_text = lru_cache(maxsize=4096)(self._width)

    def _font(self, config):
        return self.renderer.font(config)

    def _width(self, config, text):
        font = self._font(config)
        return sum(font.getGlyphWidths(font.getGlyphIDs(text))) if text else 0

    def _font_metrics(self, font):
        m = font.getMetrics()
        return -m.ascent, m.descent, m.leading


class KitRenderer:
    capabilities = RendererCapabilities("canvaskit", images=True, svg=True)

    def __init__(self, kit, element, size):
        from pyodide.ffi import to_js
        self.kit, self.element, self.js = kit, element, to_js
        self.images, self.faces, self.fonts = {}, {}, {}
        self.paint = kit.Paint.new()
        self.paint.setAntiAlias(True)
        self.metrics = Metrics(self)
        self.resize(size)

    def create_text_measurer(self):
        return self.metrics

    def resize(self, size):
        if getattr(self, "size", None) == size:
            return
        if hasattr(self, "surface"):
            self.surface.delete()
        self.size = size
        self.element.width, self.element.height = size.pixel_width, size.pixel_height
        self.surface = self.kit.MakeWebGLCanvasSurface(self.element)
        if not self.surface:
            raise RuntimeError("CanvasKit could not create a WebGL surface")
        self.canvas = self.surface.getCanvas()
        self.canvas.scale(size.scale, size.scale_y or size.scale)

    def close(self):
        for resource in (*self.images.values(), *self.fonts.values(), *self.faces.values(),
                         self.paint, self.surface):
            if resource is not None:
                resource.delete()

    def font(self, config):
        weight = {"normal": "Regular", "medium": "Medium", "semibold": "SemiBold",
                  "bold": "Bold"}[config.weight]
        prefix = "Inter" if config.family == "Inter" and not config.italic else "SourceSans3"
        if config.italic:
            weight = "Italic" if weight == "Regular" else weight + "Italic"
        path = config.font_path or f"assets/fonts/{prefix}-{weight}.ttf"
        if path not in self.faces:
            data = self.js(memoryview(Path(path).read_bytes()))
            self.faces[path] = self.kit.Typeface.MakeFreeTypeFaceFromData(data)
        key = path, config.size
        if key not in self.fonts:
            self.fonts[key] = self.kit.Font.new(self.faces[path], config.size)
        return self.fonts[key]

    def color(self, c):
        return self.kit.Color((c >> 16) & 255, (c >> 8) & 255, c & 255, ((c >> 24) & 255) / 255)

    def clear(self, color=0xffffffff):
        self.canvas.clear(self.color(color))

    def save(self):
        self.canvas.save()

    def restore(self):
        self.canvas.restore()

    def shape(self, x, y, w, h, radius):
        radii = radius if isinstance(radius, (list, tuple)) else [radius] * 4
        return self.js([x, y, x + w, y + h, *(v for r in radii for v in (r, r))])

    def _polygon(self, points):
        path = self.kit.Path.new()
        path.moveTo(*points[0])
        for point in points[1:]:
            path.lineTo(*point)
        path.close()
        return path

    def clip_polygon(self, points):
        path = self._polygon(points)
        try:
            self.canvas.clipPath(path, self.kit.ClipOp.Intersect, True)
        finally:
            path.delete()

    def draw_polygon(self, points, color, *, stroke_width=0.0, blur=0.0):
        path = self._polygon(points)
        try:
            self.canvas.drawPath(path, self.brush(color, stroke_width or None))
        finally:
            path.delete()

    def clip_rounded_rect(self, x, y, width, height, radius=0):
        self.canvas.clipRRect(self.shape(x, y, width, height, radius), self.kit.ClipOp.Intersect, True)

    clip_rect = clip_rounded_rect

    def brush(self, color, stroke=None):
        style = self.kit.PaintStyle
        self.paint.setStyle(style.Fill if stroke is None else style.Stroke)
        self.paint.setColor(self.color(color))
        if stroke is not None:
            self.paint.setStrokeWidth(stroke)
        return self.paint

    def draw_rect(self, x, y, width, height, color, *, radius=0):
        self.canvas.drawRRect(self.shape(x, y, width, height, radius), self.brush(color))

    def draw_stroke_rect(self, x, y, width, height, color, *, stroke_width=1, radius=0):
        self.canvas.drawRRect(self.shape(x, y, width, height, radius), self.brush(color, stroke_width))

    def draw_linear_gradient_rect(self, x, y, width, height, colors, *, vertical=False, radius=0):
        end = [x, y + height] if vertical else [x + width, y]
        shader = self.kit.Shader.MakeLinearGradient(
            self.js([x, y]), self.js(end), self.js([self.color(c) for c in colors]),
            None, self.kit.TileMode.Clamp)
        self.paint.setShader(shader)
        try:
            self.draw_rect(x, y, width, height, 0xffffffff, radius=radius)
        finally:
            self.paint.setShader(None)
            shader.delete()

    def draw_text(self, text, x, baseline_y, *, color=0xff000000, font=None):
        self.canvas.drawText(text, x, baseline_y, self.brush(color), self.font(font or FontConfig()))

    def draw_line(self, x1, y1, x2, y2, color, *, stroke_width=1):
        self.canvas.drawLine(x1, y1, x2, y2, self.brush(color, stroke_width))

    def draw_circle(self, center_x, center_y, radius, color, *, stroke_width=None):
        self.canvas.drawCircle(center_x, center_y, radius, self.brush(color, stroke_width))

    def draw_arc(self, center_x, center_y, radius, start_angle, sweep_angle, color, *, stroke_width=1):
        rect = self.kit.XYWHRect(center_x-radius, center_y-radius, 2*radius, 2*radius)
        self.canvas.drawArc(rect, start_angle, sweep_angle, False, self.brush(color, stroke_width))

    def draw_svg(self, svg, x, y, width, height, *, color=None):
        if color is not None:
            svg = svg.replace("currentColor", f"#{color & 0xffffff:06x}{color >> 24 & 255:02x}")
        self.draw_image("data:image/svg+xml," + quote(svg), x, y, width, height)

    def draw_image(self, source, x, y, width, height, *, fit="contain", radius=0, opacity=1):
        from js import Image
        from pyodide.ffi import create_once_callable
        if not isinstance(source, str):
            return
        if source not in self.images:
            self.images[source] = None
            img = Image.new()

            def ready(_):
                self.images[source] = self.kit.MakeImageFromCanvasImageSource(img)
                self.invalidate()

            img.onload = create_once_callable(ready)
            img.src = source
        image = self.images[source]
        if image is None:
            return
        iw, ih = image.width(), image.height()
        w, h = width, height
        if fit in ("contain", "cover"):
            factor = (min if fit == "contain" else max)(width / iw, height / ih)
            w, h = iw * factor, ih * factor
        self.save()
        try:
            self.clip_rounded_rect(x, y, width, height, radius)
            rect = self.kit.XYWHRect
            dst = rect(x+(width-w)/2, y+(height-h)/2, w, h)
            self.canvas.drawImageRect(image, rect(0, 0, iw, ih), dst, self.brush(round(255*opacity) << 24))
        finally:
            self.restore()
