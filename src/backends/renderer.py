"""Small, deterministic Skia raster renderer used by Yuktara UI."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from math import isfinite
import re
import struct
from typing import Any

from core.typography import FontConfig
from backends.fonts import FontResolver
from rendering.design_math import pixel_snap_stroke
from themes._generated_design_tokens import TOKEN_COLOR_LIGHT_FOREGROUND
from rendering.backend import RendererCapabilities
from .continuous_corner import continuous_corner_path


def _finite_number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite number.")
    result = float(value)
    if not isfinite(result):
        raise ValueError(f"{name} must be a finite number.")
    return result


def _radius_values(value) -> tuple[float, float, float, float]:
    if isinstance(value, (tuple, list)):
        if len(value) != 4:
            raise ValueError("radius must be one value or four corner values")
        result = tuple(_finite_number(item, "radius") for item in value)
    else:
        scalar = _finite_number(value, "radius")
        result = (scalar, scalar, scalar, scalar)
    if any(radius < 0 for radius in result):
        raise ValueError("corner radii cannot be negative")
    return result



def _continuous_corner_path(skia, rect, radius: float):
    """Canonical path for fills, borders, masks, shadows and clipping."""
    return continuous_corner_path(skia, rect, radius)


_GLASS_REFRACTION_SHADER = """
uniform shader backdrop;
uniform float4 bounds;
uniform float4 optical;

float roundedBoxDistance(float2 p) {
    float2 center = (bounds.xy + bounds.zw) * 0.5;
    float2 halfExtent = (bounds.zw - bounds.xy) * 0.5;
    float2 q = abs(p - center) - (halfExtent - optical.x);
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - optical.x;
}

half4 main(float2 p) {
    float distance = roundedBoxDistance(p);
    float2 gradient = float2(
        roundedBoxDistance(p + float2(1.0, 0.0)) - roundedBoxDistance(p - float2(1.0, 0.0)),
        roundedBoxDistance(p + float2(0.0, 1.0)) - roundedBoxDistance(p - float2(0.0, 1.0))
    );
    float gradientLength = length(gradient);
    float2 normal = gradientLength > 0.0001 ? gradient / gradientLength : float2(0.0);
    float edgeWeight = 1.0 - smoothstep(0.0, optical.z, max(-distance, 0.0));
    return backdrop.eval(p - normal * optical.y * edgeWeight);
}
"""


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
    """Owns a Skia surface and exposes safe high-level draw methods.

    CPU raster is the default. An SDL-owned OpenGL context can be attached
    before the runtime starts to render directly into its default framebuffer.
    """

    capabilities = RendererCapabilities(
        name="skia-cpu",
        images=True,
        svg=True,
        shaped_text=True,
        layers=True,
        backdrop_blur=True,
    )

    def __init__(
        self,
        size: RenderSize,
        *,
        skia_module: Any = None,
        max_cached_images: int = 64,
        max_cached_glyph_blobs: int = 1024,
    ) -> None:
        if not isinstance(size, RenderSize):
            raise TypeError("size must be a RenderSize instance.")
        if isinstance(max_cached_images, bool) or not isinstance(max_cached_images, int) or max_cached_images < 0:
            raise ValueError("max_cached_images must be a non-negative integer.")
        if (isinstance(max_cached_glyph_blobs, bool)
                or not isinstance(max_cached_glyph_blobs, int)
                or max_cached_glyph_blobs < 0):
            raise ValueError("max_cached_glyph_blobs must be a non-negative integer.")
        self.size = size
        self._skia = skia_module
        self._surface = None
        self._canvas = None
        self._gpu_context = None
        self._gpu_window = None
        from core import artwork
        from backends.svg import raster_alpha
        artwork.alpha_mask = raster_alpha
        self._fonts = FontResolver(skia_module)
        self._font_cache: dict[tuple[int, float], tuple[Any, Any]] = {}
        self._glyph_blob_cache: OrderedDict[tuple[Any, ...], tuple[Any, Any]] = OrderedDict()
        self._max_cached_glyph_blobs = max_cached_glyph_blobs
        self._image_cache: OrderedDict[Any, Any] = OrderedDict()
        self._svg_cache: OrderedDict[str, Any] = OrderedDict()
        self._max_cached_images = max_cached_images
        self._create_surface()

    @staticmethod
    def _pixel_snap(value: float, scale: float) -> float:
        return round(value * scale) / scale

    def _snap_rect(self, x: float, y: float, width: float, height: float):
        """Snap rectangle edges to physical pixels without accumulating width error."""
        sx = self.size.scale
        sy = self.size.scale_y or self.size.scale
        left = self._pixel_snap(x, sx)
        top = self._pixel_snap(y, sy)
        right = self._pixel_snap(x + width, sx)
        bottom = self._pixel_snap(y + height, sy)
        return left, top, max(0.0, right - left), max(0.0, bottom - top)

    def _snap_point(self, x: float, y: float):
        return self._pixel_snap(x, self.size.scale), self._pixel_snap(
            y, self.size.scale_y or self.size.scale
        )

    def _module(self):
        if self._skia is None:
            from dependencies import ensure_skia_python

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

    def create_text_measurer(self):
        """Create a measurer using the same font resolver as this renderer."""
        from text import TextMeasurer

        shaper = None
        try:
            import uharfbuzz
        except ImportError:
            pass
        else:
            from text import HarfBuzzShaper

            shaper = HarfBuzzShaper(uharfbuzz)
        return TextMeasurer(self._module(), self._fonts, shaper=shaper)

    def _create_surface(self) -> None:
        skia = self._module()
        if self._gpu_context is None:
            self._surface = skia.Surface.MakeRasterN32Premul(
                self.size.pixel_width, self.size.pixel_height
            )
        else:
            self._gpu_window.make_current()
            _, (pixel_width, pixel_height) = self._gpu_window.get_sizes()
            framebuffer_info = skia.GrGLFramebufferInfo(0, 0x8058)
            framebuffer = skia.GrBackendRenderTarget(
                pixel_width, pixel_height, 0, 8, framebuffer_info
            )
            self._surface = skia.Surface.MakeFromBackendRenderTarget(
                self._gpu_context,
                framebuffer,
                skia.GrSurfaceOrigin.kBottomLeft_GrSurfaceOrigin,
                skia.ColorType.kRGBA_8888_ColorType,
                None,
            )
        if self._surface is None:
            if self._gpu_context is None:
                raise RuntimeError("Skia could not allocate the raster surface.")
            raise RuntimeError(
                "Skia could not wrap the SDL OpenGL framebuffer. "
                "The active driver or framebuffer format may be unsupported."
            )
        self._canvas = self._surface.getCanvas()
        self._canvas.translate(
            self.size.content_offset_x, self.size.content_offset_y
        )
        self._canvas.scale(self.size.content_scale, self.size.content_scale)

    def enable_gpu(self, window) -> None:
        """Attach this renderer to an open SDL3 OpenGL window."""
        if self._gpu_context is not None:
            raise RuntimeError("The renderer already has an OpenGL context.")
        if getattr(window, "gpu_backend", None) != "opengl":
            raise ValueError("An SDL3Window opened with gpu_backend='opengl' is required.")
        window.make_current()
        skia = self._module()
        context = skia.GrDirectContext.MakeGL()
        if context is None:
            raise RuntimeError(
                "This skia-python build or OpenGL driver could not create a "
                "Skia GPU context."
            )
        self._gpu_context = context
        self._gpu_window = window
        try:
            self._create_surface()
        except Exception:
            context.abandonContext()
            self._gpu_context = None
            self._gpu_window = None
            raise
        self.capabilities = RendererCapabilities(
            name="skia-opengl",
            hardware_accelerated=bool(window.hardware_accelerated),
            images=True,
            svg=True,
            shaped_text=True,
            layers=True,
            backdrop_blur=True,
        )

    @property
    def is_gpu_backed(self) -> bool:
        return self._gpu_context is not None

    def flush_gpu(self) -> None:
        """Submit queued Skia GPU drawing before the SDL window swap."""
        if self._gpu_context is None:
            raise RuntimeError("The renderer is not attached to an OpenGL context.")
        self._gpu_window.make_current()
        self._gpu_context.flushAndSubmit()

    def release_gpu(self) -> None:
        """Release the GL surface and restore CPU raster drawing."""
        if self._gpu_context is None:
            return
        self._gpu_window.make_current()
        self._surface = None
        self._canvas = None
        self._gpu_context.flushAndSubmit()
        self._gpu_context.abandonContext()
        self._gpu_context = None
        self._gpu_window = None
        self.capabilities = RendererCapabilities(
            name="skia-cpu",
            images=True,
            svg=True,
            shaped_text=True,
            layers=True,
            backdrop_blur=True,
        )
        self._create_surface()

    @property
    def canvas(self):
        return self._canvas

    def clear(self, color: int = 0xFFFFFFFF) -> None:
        self._canvas.clear(color)

    def draw_shadow_rect(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        *,
        level: int,
        radius: float = 0.0,
        shadow_color: int = 0xFF000000,
    ) -> None:
        """Paint the shared two-layer elevation shadow behind a superellipse."""
        from themes.elevation import Elevation

        x = _finite_number(x, "x")
        y = _finite_number(y, "y")
        width = _finite_number(width, "width")
        height = _finite_number(height, "height")
        radius = _finite_number(radius, "radius")
        if width < 0 or height < 0 or radius < 0:
            raise ValueError("Shadow geometry cannot be negative.")
        if width == 0 or height == 0:
            return
        spec = Elevation.from_level(level)
        if not spec.layers:
            return
        skia = self._module()
        clamped_radius = min(radius, width / 2.0, height / 2.0)
        if not self.is_gpu_backed:
            # Fast perimeter-stroke shadow on CPU: avoids filling huge interiors covered by the surface.
            base_alpha = (int(shadow_color) >> 24) & 0xFF
            rgb = int(shadow_color) & 0x00FFFFFF
            for layer in spec.layers:
                alpha = round(base_alpha * layer.alpha * 0.65)
                if alpha <= 0:
                    continue
                sw = max(1.5, min(6.0, layer.sigma * 1.1))
                spread = sw * 0.35
                rect = skia.Rect.MakeXYWH(
                    x - spread, y + layer.offset_y - spread * 0.4,
                    width + spread * 2.0, height + spread * 1.4,
                )
                r = min(clamped_radius + spread, rect.width() / 2.0, rect.height() / 2.0) if clamped_radius else 0.0
                paint = skia.Paint(
                    AntiAlias=True,
                    Color=(alpha << 24) | rgb,
                    Style=skia.Paint.kStroke_Style,
                    StrokeWidth=sw,
                )
                if r > 0:
                    self._canvas.drawPath(_continuous_corner_path(skia, rect, r), paint)
                else:
                    self._canvas.drawRect(rect, paint)
            return

        rect = skia.Rect.MakeXYWH(x, y, width, height)
        path = _continuous_corner_path(skia, rect, clamped_radius) if clamped_radius else None
        base_alpha = (int(shadow_color) >> 24) & 0xFF
        rgb = int(shadow_color) & 0x00FFFFFF
        for layer in spec.layers:
            alpha = round(base_alpha * layer.alpha)
            if alpha <= 0:
                continue
            paint = skia.Paint(AntiAlias=True, Color=(alpha << 24) | rgb)
            blur = skia.MaskFilter.MakeBlur(
                skia.BlurStyle.kNormal_BlurStyle, layer.sigma
            )
            paint.setMaskFilter(blur)
            self._canvas.save()
            try:
                if layer.offset_y:
                    self._canvas.translate(0.0, layer.offset_y)
                if path is not None:
                    self._canvas.drawPath(path, paint)
                else:
                    self._canvas.drawRect(rect, paint)
            finally:
                self._canvas.restore()

    def draw_rect(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        color: int,
        *,
        radius: float | tuple[float, float, float, float] = 0.0,
    ) -> None:
        x = _finite_number(x, "x")
        y = _finite_number(y, "y")
        width = _finite_number(width, "width")
        height = _finite_number(height, "height")
        radii = _radius_values(radius)
        if width < 0 or height < 0:
            raise ValueError("Rectangle dimensions and radius cannot be negative.")
        x, y, width, height = self._snap_rect(x, y, width, height)
        if width == 0 or height == 0:
            return
        radii = tuple(
            self._pixel_snap(value, min(self.size.scale, self.size.scale_y or self.size.scale))
            for value in radii
        )
        skia = self._module()
        paint = skia.Paint(AntiAlias=True, Color=color)
        rect = skia.Rect.MakeXYWH(x, y, width, height)
        if any(radii):
            self._canvas.drawPath(_continuous_corner_path(skia, rect, radii), paint)
        else:
            self._canvas.drawRect(rect, paint)

    def draw_backdrop_blur(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        *,
        sigma: float = 12.0,
        radius: float = 0.0,
        refraction: bool = False,
    ) -> None:
        """Blur and optionally refract previously painted content in a rounded viewport."""
        x = _finite_number(x, "x")
        y = _finite_number(y, "y")
        width = _finite_number(width, "width")
        height = _finite_number(height, "height")
        sigma = _finite_number(sigma, "sigma")
        radius = _finite_number(radius, "radius")
        if not isinstance(refraction, bool):
            raise TypeError("refraction must be a boolean.")
        if width < 0 or height < 0 or sigma < 0 or radius < 0:
            raise ValueError("Backdrop dimensions, blur and radius cannot be negative.")
        if width == 0 or height == 0 or (sigma == 0 and not refraction):
            return

        skia = self._module()
        scale_x = float(self.size.scale)
        scale_y = float(self.size.scale_y or self.size.scale)
        pad = int(min(sigma, 10.0) * 2.0 * max(scale_x, scale_y)) + 2
        if refraction:
            pad = max(pad, int(14.0 * max(scale_x, scale_y)) + 2)
        ix = max(0, int(x * scale_x) - pad)
        iy = max(0, int(y * scale_y) - pad)
        ir = min(self._surface.width(), int((x + width) * scale_x) + pad)
        ib = min(self._surface.height(), int((y + height) * scale_y) + pad)
        if ir <= ix or ib <= iy:
            return
        src_img = self._surface.makeImageSnapshot(skia.IRect.MakeLTRB(ix, iy, ir, ib))
        if src_img is None:
            return
        if refraction:
            effect = getattr(self, "_glass_refraction_effect", None)
            if effect is None:
                effect = skia.RuntimeEffect.MakeForShader(_GLASS_REFRACTION_SHADER)
                if effect is None:
                    raise RuntimeError("Skia could not compile the Liquid Glass refraction shader.")
                self._glass_refraction_effect = effect
            backdrop_shader = src_img.makeShader(
                skia.SamplingOptions(skia.FilterMode.kLinear)
            )
            optical_scale = min(scale_x, scale_y)
            lens_bounds = (
                x * scale_x - ix,
                y * scale_y - iy,
                (x + width) * scale_x - ix,
                (y + height) * scale_y - iy,
            )
            uniforms = skia.Data.MakeWithCopy(struct.pack(
                "<8f",
                *lens_bounds,
                min(radius * optical_scale, width * scale_x / 2.0, height * scale_y / 2.0),
                12.0 * optical_scale,
                24.0 * optical_scale,
                0.0,
            ))
            shader = effect.makeShader(uniforms, backdrop_shader, 1)
            refracted_surface = skia.Surface(src_img.width(), src_img.height())
            if refracted_surface is None:
                raise RuntimeError("Skia could not create the Liquid Glass refraction surface.")
            refracted_paint = skia.Paint(AntiAlias=True, Shader=shader)
            refracted_surface.getCanvas().drawRect(
                skia.Rect.MakeWH(src_img.width(), src_img.height()), refracted_paint
            )
            src_img = refracted_surface.makeImageSnapshot()
            if src_img is None:
                raise RuntimeError("Skia could not snapshot the Liquid Glass refraction surface.")
        dst_rect = skia.Rect.MakeXYWH(
            ix / scale_x, iy / scale_y, (ir - ix) / scale_x, (ib - iy) / scale_y
        )
        canvas = self._canvas
        canvas.save()
        try:
            self.clip_rounded_rect(x, y, width, height, radius)
            vibrancy = getattr(self, "_glass_vibrancy_filter", None)
            if vibrancy is None:
                s = 1.45
                lr, lg, lb = 0.2126 * (1.0 - s), 0.7152 * (1.0 - s), 0.0722 * (1.0 - s)
                vibrancy = skia.ColorFilters.Matrix([
                    lr + s, lg, lb, 0.0, 0.0,
                    lr, lg + s, lb, 0.0, 0.0,
                    lr, lg, lb + s, 0.0, 0.0,
                    0.0, 0.0, 0.0, 1.0, 0.0,
                ])
                self._glass_vibrancy_filter = vibrancy
            if not self.is_gpu_backed:
                if sigma == 0:
                    paint = skia.Paint(AntiAlias=True)
                    paint.setColorFilter(vibrancy)
                    canvas.drawImageRect(
                        src_img,
                        skia.Rect.MakeXYWH(0, 0, src_img.width(), src_img.height()),
                        dst_rect,
                        self._sampling_options(skia),
                        paint,
                    )
                    return
                # Downsample before applying a scale-correct Gaussian blur on CPU.
                dw = max(2, int(src_img.width() * 0.4))
                dh = max(2, int(src_img.height() * 0.4))
                tiny = skia.Surface(dw, dh)
                if tiny is not None:
                    sampling = skia.SamplingOptions(skia.FilterMode.kLinear)
                    v_paint = skia.Paint(AntiAlias=True)
                    v_paint.setColorFilter(vibrancy)
                    blur_filter = skia.ImageFilters.Blur(
                        sigma * scale_x * dw / src_img.width(),
                        sigma * scale_y * dh / src_img.height(),
                        skia.TileMode.kClamp,
                    )
                    if blur_filter is None:
                        raise RuntimeError("Skia could not create the software glass blur filter.")
                    v_paint.setImageFilter(blur_filter)
                    tiny.getCanvas().drawImageRect(
                        src_img, skia.Rect.MakeXYWH(0, 0, dw, dh), sampling, v_paint
                    )
                    frosted = tiny.makeImageSnapshot()
                    if frosted is not None:
                        canvas.drawImageRect(frosted, dst_rect, sampling)
                        return
            image_filter = skia.ImageFilters.Blur(
                sigma,
                sigma,
                skia.TileMode.kClamp,
            )
            if image_filter is None:
                raise RuntimeError("Skia could not create the backdrop blur filter.")
            paint = skia.Paint(AntiAlias=True)
            paint.setImageFilter(image_filter)
            paint.setColorFilter(vibrancy)
            canvas.drawImageRect(
                src_img,
                skia.Rect.MakeXYWH(0, 0, src_img.width(), src_img.height()),
                dst_rect,
                self._sampling_options(skia),
                paint,
            )
        finally:
            canvas.restore()

    def draw_liquid_glass_overlay(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        *,
        radius: float = 0.0,
        dark: bool = False,
    ) -> None:
        """Paint Apple Liquid Glass lens highlight, caustic thickness, and Fresnel specular rim."""
        if width <= 0 or height <= 0:
            return
        skia = self._module()
        canvas = self._canvas
        clamped_radius = min(radius, width / 2.0, height / 2.0)
        outer_rect = skia.Rect.MakeXYWH(x, y, width, height)
        outer_path = _continuous_corner_path(skia, outer_rect, clamped_radius) if clamped_radius > 0 else None

        # 1. Curved upper-lens specular reflection
        sheen_colors = (
            [0x2CFFFFFF, 0x0CFFFFFF, 0x00FFFFFF, 0x0AFFFFFF]
            if dark
            else [0x5CFFFFFF, 0x1EFFFFFF, 0x00FFFFFF, 0x1AFFFFFF]
        )
        sheen_shader = skia.GradientShader.MakeLinear(
            [(x, y), (x, y + height)],
            sheen_colors,
            [0.0, 0.36, 0.68, 1.0],
        )
        sheen_paint = skia.Paint(AntiAlias=True, Shader=sheen_shader)
        if outer_path is not None:
            canvas.drawPath(outer_path, sheen_paint)
        else:
            canvas.drawRect(outer_rect, sheen_paint)

        # 2. Crisp Fresnel specular rim + inner edge refraction
        rim_colors = (
            [0x72FFFFFF, 0x18FFFFFF, 0x36FFFFFF]
            if dark
            else [0xD8FFFFFF, 0x30FFFFFF, 0x78FFFFFF]
        )
        rim_shader = skia.GradientShader.MakeLinear(
            [(x, y), (x + width, y + height)],
            rim_colors,
            [0.0, 0.48, 1.0],
        )
        inset = 0.75
        inner_w = max(0.0, width - 2 * inset)
        inner_h = max(0.0, height - 2 * inset)
        inner_r = min(max(0.0, clamped_radius - inset), inner_w / 2.0, inner_h / 2.0)
        inner_rect = skia.Rect.MakeXYWH(x + inset, y + inset, inner_w, inner_h)
        rim_paint = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=1.4, Shader=rim_shader)
        if inner_r > 0:
            canvas.drawPath(_continuous_corner_path(skia, inner_rect, inner_r), rim_paint)
        else:
            canvas.drawRect(inner_rect, rim_paint)

    def draw_linear_gradient_rect(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        colors: tuple[int, ...],
        *,
        vertical: bool = False,
        radius: float = 0.0,
    ) -> None:
        """Draw a rounded rectangle with a native Skia linear color gradient."""
        x = _finite_number(x, "x")
        y = _finite_number(y, "y")
        width = _finite_number(width, "width")
        height = _finite_number(height, "height")
        radius = _finite_number(radius, "radius")
        if width < 0 or height < 0 or radius < 0:
            raise ValueError("Gradient rectangle dimensions and radius cannot be negative.")
        if width == 0 or height == 0:
            return
        if isinstance(colors, (str, bytes)) or len(colors) < 2:
            raise ValueError("Gradient colors must contain at least two ARGB colors.")
        if any(isinstance(color, bool) or not isinstance(color, int) for color in colors):
            raise TypeError("Gradient colors must be ARGB integers.")
        if not isinstance(vertical, bool):
            raise TypeError("vertical must be a boolean.")

        skia = self._module()
        start = (x, y) if vertical else (x, y)
        end = (x, y + height) if vertical else (x + width, y)
        shader = skia.GradientShader.MakeLinear(
            [skia.Point(*start), skia.Point(*end)],
            list(colors),
            None,
            skia.TileMode.kClamp,
        )
        if shader is None:
            raise RuntimeError("Skia could not create a linear gradient shader.")
        paint = skia.Paint(AntiAlias=True)
        paint.setShader(shader)
        rect = skia.Rect.MakeXYWH(x, y, width, height)
        if radius:
            clamped_radius = min(radius, width / 2.0, height / 2.0)
            self._canvas.drawPath(_continuous_corner_path(skia, rect, clamped_radius), paint)
        else:
            self._canvas.drawRect(rect, paint)

    def draw_gradient_stroke_rect(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        colors: tuple[int, ...],
        *,
        stroke_width: float = 2.0,
        radius: float = 0.0,
        angle_deg: float = 0.0,
    ) -> None:
        """Draw a continuous-corner rounded stroke with an animated sweep gradient."""
        x = _finite_number(x, "x")
        y = _finite_number(y, "y")
        width = _finite_number(width, "width")
        height = _finite_number(height, "height")
        stroke_width = _finite_number(stroke_width, "stroke_width")
        radius = _finite_number(radius, "radius")
        angle_deg = _finite_number(angle_deg, "angle_deg")
        if width <= 0 or height <= 0 or stroke_width <= 0:
            return
        if isinstance(colors, (str, bytes)) or len(colors) < 2:
            raise ValueError("Gradient colors must contain at least two ARGB colors.")
        skia = self._module()
        cx, cy = x + width / 2.0, y + height / 2.0
        matrix = skia.Matrix()
        matrix.setRotate(angle_deg, cx, cy)
        shader = skia.GradientShader.MakeSweep(
            cx, cy, list(colors), None, skia.TileMode.kClamp, 0.0, 360.0, 0, matrix
        )
        if shader is None:
            raise RuntimeError("Skia could not create a sweep gradient shader.")
        paint = skia.Paint(
            AntiAlias=True,
            Style=skia.Paint.kStroke_Style,
            StrokeWidth=stroke_width,
        )
        paint.setShader(shader)
        rect = skia.Rect.MakeXYWH(x, y, width, height)
        if radius > 0:
            clamped = min(radius, width / 2.0, height / 2.0)
            self._canvas.drawPath(_continuous_corner_path(skia, rect, clamped), paint)
        else:
            self._canvas.drawRect(rect, paint)

    def draw_radial_gradient_rect(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        center_x: float,
        center_y: float,
        gradient_radius: float,
        colors: tuple[int, ...],
        *,
        radius: float = 0.0,
    ) -> None:
        """Draw a rounded rectangle with a native Skia radial color gradient."""
        x = _finite_number(x, "x")
        y = _finite_number(y, "y")
        width = _finite_number(width, "width")
        height = _finite_number(height, "height")
        center_x = _finite_number(center_x, "center_x")
        center_y = _finite_number(center_y, "center_y")
        gradient_radius = _finite_number(gradient_radius, "gradient_radius")
        radius = _finite_number(radius, "radius")
        if width < 0 or height < 0 or gradient_radius < 0 or radius < 0:
            raise ValueError("Gradient dimensions and radii cannot be negative.")
        if width == 0 or height == 0 or gradient_radius == 0:
            return
        if isinstance(colors, (str, bytes)) or len(colors) < 2:
            raise ValueError("Gradient colors must contain at least two ARGB colors.")
        if any(isinstance(color, bool) or not isinstance(color, int) for color in colors):
            raise TypeError("Gradient colors must be ARGB integers.")

        skia = self._module()
        shader = skia.GradientShader.MakeRadial(
            skia.Point(center_x, center_y),
            gradient_radius,
            list(colors),
            None,
            skia.TileMode.kClamp,
        )
        if shader is None:
            raise RuntimeError("Skia could not create a radial gradient shader.")
        paint = skia.Paint(AntiAlias=True)
        paint.setShader(shader)
        rect = skia.Rect.MakeXYWH(x, y, width, height)
        if radius:
            clamped_radius = min(radius, width / 2.0, height / 2.0)
            self._canvas.drawPath(_continuous_corner_path(skia, rect, clamped_radius), paint)
        else:
            self._canvas.drawRect(rect, paint)

    def _snap_stroke_coordinate(self, value: float, stroke_width: float, axis: str) -> float:
        """Align a logical stroke center to the physical pixel grid.

        Include the renderer's letterbox translation so alignment remains
        correct when non-uniform output scales are fitted uniformly.
        """
        scale = self.size.content_scale
        offset = (
            self.size.content_offset_x if axis == "x"
            else self.size.content_offset_y
        )
        logical_offset = offset / scale
        return pixel_snap_stroke(
            value + logical_offset, stroke_width, scale
        ) - logical_offset

    def draw_stroke_rect(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        color: int,
        *,
        stroke_width: float = 1.0,
        radius: float | tuple[float, float, float, float] = 0.0,
    ) -> None:
        """Draw an outlined rectangle without affecting the filled-rect API."""
        x = _finite_number(x, "x")
        y = _finite_number(y, "y")
        width = _finite_number(width, "width")
        height = _finite_number(height, "height")
        stroke_width = _finite_number(stroke_width, "stroke_width")
        radii = _radius_values(radius)
        if width < 0 or height < 0 or stroke_width <= 0:
            raise ValueError("Rectangle dimensions and stroke width are invalid.")
        if width == 0 or height == 0:
            return
        right = self._snap_stroke_coordinate(x + width, stroke_width, "x")
        bottom = self._snap_stroke_coordinate(y + height, stroke_width, "y")
        x = self._snap_stroke_coordinate(x, stroke_width, "x")
        y = self._snap_stroke_coordinate(y, stroke_width, "y")
        width, height = max(0.0, right - x), max(0.0, bottom - y)
        if width == 0 or height == 0:
            return
        skia = self._module()
        paint = skia.Paint(AntiAlias=True, Color=color)
        paint.setStyle(skia.Paint.kStroke_Style)
        paint.setStrokeWidth(stroke_width)
        rect = skia.Rect.MakeXYWH(x, y, width, height)
        if any(radii):
            self._canvas.drawPath(_continuous_corner_path(skia, rect, radii), paint)
        else:
            self._canvas.drawRect(rect, paint)

    def draw_line(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        color: int,
        *,
        stroke_width: float = 1.0,
    ) -> None:
        """Draw an antialiased line for compact vector controls and icons."""
        x1 = _finite_number(x1, "x1")
        y1 = _finite_number(y1, "y1")
        x2 = _finite_number(x2, "x2")
        y2 = _finite_number(y2, "y2")
        stroke_width = _finite_number(stroke_width, "stroke_width")
        if stroke_width <= 0:
            raise ValueError("Line stroke width must be positive.")
        x1 = self._snap_stroke_coordinate(x1, stroke_width, "x")
        y1 = self._snap_stroke_coordinate(y1, stroke_width, "y")
        x2 = self._snap_stroke_coordinate(x2, stroke_width, "x")
        y2 = self._snap_stroke_coordinate(y2, stroke_width, "y")
        skia = self._module()
        paint = skia.Paint(AntiAlias=True, Color=color)
        paint.setStyle(skia.Paint.kStroke_Style)
        paint.setStrokeWidth(stroke_width)
        cap = getattr(getattr(skia.Paint, "Cap", None), "kRound_Cap", None)
        if cap is not None and callable(getattr(paint, "setStrokeCap", None)):
            paint.setStrokeCap(cap)
        self._canvas.drawLine(x1, y1, x2, y2, paint)

    def draw_circle(
        self,
        center_x: float,
        center_y: float,
        radius: float,
        color: int,
        *,
        stroke_width: float | None = None,
    ) -> None:
        """Draw an antialiased filled or outlined circle."""
        center_x = _finite_number(center_x, "center_x")
        center_y = _finite_number(center_y, "center_y")
        radius = _finite_number(radius, "radius")
        if radius < 0:
            raise ValueError("Circle radius cannot be negative.")
        if stroke_width is not None:
            stroke_width = _finite_number(stroke_width, "stroke_width")
            if stroke_width <= 0:
                raise ValueError("Circle stroke width must be positive.")
        if stroke_width is not None:
            center_x = self._snap_stroke_coordinate(center_x, stroke_width, "x")
            center_y = self._snap_stroke_coordinate(center_y, stroke_width, "y")
        skia = self._module()
        paint = skia.Paint(AntiAlias=True, Color=color)
        if stroke_width is not None:
            paint.setStyle(skia.Paint.kStroke_Style)
            paint.setStrokeWidth(stroke_width)
        self._canvas.drawCircle(center_x, center_y, radius, paint)

    def draw_arc(
        self,
        center_x: float,
        center_y: float,
        radius: float,
        start_angle: float,
        sweep_angle: float,
        color: int,
        *,
        stroke_width: float = 1.0,
    ) -> None:
        """Draw a smooth stroked arc without snapping its rotating endpoints."""
        center_x = _finite_number(center_x, "center_x")
        center_y = _finite_number(center_y, "center_y")
        radius = _finite_number(radius, "radius")
        start_angle = _finite_number(start_angle, "start_angle")
        sweep_angle = _finite_number(sweep_angle, "sweep_angle")
        stroke_width = _finite_number(stroke_width, "stroke_width")
        if radius <= 0 or stroke_width <= 0:
            raise ValueError("Arc radius and stroke width must be positive.")
        if sweep_angle == 0:
            return
        center_x = self._snap_stroke_coordinate(center_x, stroke_width, "x")
        center_y = self._snap_stroke_coordinate(center_y, stroke_width, "y")
        skia = self._module()
        paint = skia.Paint(AntiAlias=True, Color=color)
        paint.setStyle(skia.Paint.kStroke_Style)
        paint.setStrokeWidth(stroke_width)
        cap = getattr(getattr(skia.Paint, "Cap", None), "kRound_Cap", None)
        if cap is not None and callable(getattr(paint, "setStrokeCap", None)):
            paint.setStrokeCap(cap)
        oval = skia.Rect.MakeLTRB(
            center_x - radius,
            center_y - radius,
            center_x + radius,
            center_y + radius,
        )
        self._canvas.drawArc(oval, start_angle, sweep_angle, False, paint)

    def draw_svg(
        self,
        svg: str,
        x: float,
        y: float,
        width: float,
        height: float,
        *,
        color: int,
    ) -> None:
        """Render trusted, embedded SVG data into a tinted destination rectangle."""
        if not isinstance(svg, str) or "<svg" not in svg:
            raise TypeError("svg must be an SVG markup string")
        x = _finite_number(x, "x")
        y = _finite_number(y, "y")
        width = _finite_number(width, "width")
        height = _finite_number(height, "height")
        if width <= 0 or height <= 0:
            return
        if isinstance(color, bool) or not isinstance(color, int):
            raise TypeError("SVG icon color must be an ARGB integer")
        alpha = (color >> 24) & 0xFF
        tint = f"#{color & 0xFFFFFF:06x}"
        markup = svg.replace("currentColor", tint)
        if "viewBox=" in markup:
            markup = re.sub(
                r"<svg\b([^>]*)>",
                lambda m: "<svg" + re.sub(r'\s(?:width|height)="[^"]*"', "", m.group(1)) + ">",
                markup,
                count=1,
            )
        markup = markup.replace("<svg ", f'<svg opacity="{alpha / 255:.6f}" ', 1)

        skia = self._module()
        svg_dom = self._svg_cache.get(markup)
        if svg_dom is None:
            stream = skia.MemoryStream.MakeCopy(markup.encode("utf-8"))
            svg_dom = skia.SVGDOM.MakeFromStream(stream)
            if svg_dom is None:
                raise ValueError("Skia could not parse embedded SVG markup")
            if self._max_cached_images > 0:
                self._svg_cache[markup] = svg_dom
                while len(self._svg_cache) > self._max_cached_images:
                    self._svg_cache.popitem(last=False)
        else:
            self._svg_cache.move_to_end(markup)

        self._canvas.save()
        try:
            self._canvas.translate(x, y)
            svg_dom.setContainerSize(skia.Size.Make(width, height))
            svg_dom.render(self._canvas)
        finally:
            self._canvas.restore()

    @staticmethod
    def _configure_text_font(skia, typeface, size):
        """Create a consistently antialiased, subpixel-positioned Skia font."""
        font = skia.Font(typeface, float(size))
        edging = getattr(getattr(skia.Font, "Edging", None), "kAntiAlias", None)
        if edging is not None and callable(getattr(font, "setEdging", None)):
            font.setEdging(edging)
        if callable(getattr(font, "setSubpixel", None)):
            font.setSubpixel(True)
        # Skia exposes FontHinting at module scope in current builds. Looking
        # it up under Font silently skipped hinting on skia-python 144.1.
        hinting_type = getattr(skia, "FontHinting", None)
        if hinting_type is None:
            hinting_type = getattr(skia.Font, "Hinting", None)
        hinting = getattr(hinting_type, "kFull", None)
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
        color: int = TOKEN_COLOR_LIGHT_FOREGROUND,
        font: FontConfig | None = None,
    ) -> None:
        if not isinstance(text, str):
            raise TypeError("Text content must be a string.")
        if not text:
            return
        x = _finite_number(x, "x")
        baseline_y = _finite_number(baseline_y, "baseline_y")
        x, baseline_y = self._snap_point(x, baseline_y)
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
            if radius > 0 and callable(getattr(self._canvas, "clipPath", None)):
                clamped_radius = min(radius, width / 2.0, height / 2.0)
                clip_rect = skia.Rect.MakeXYWH(x, y, width, height)
                self._canvas.clipPath(_continuous_corner_path(skia, clip_rect, clamped_radius), True)
            else:
                self._canvas.clipRect(skia.Rect.MakeXYWH(x, y, width, height))
            self._canvas.drawImageRect(image, src, dst, self._sampling_options(skia), paint)
        finally:
            self._canvas.restore()

    def draw_glyph_run(self, glyph_ids, positions, x: float, baseline_y: float, *,
                       color: int = TOKEN_COLOR_LIGHT_FOREGROUND,
                       typeface=None, size: float = 14.0) -> None:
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
        paint = skia.Paint(AntiAlias=True, Color=color)
        glyph_key = (
            id(typeface), size, tuple(map(int, glyph_ids)),
            tuple((float(px), float(py)) for px, py in positions),
        )
        cached = self._glyph_blob_cache.get(glyph_key) if self._max_cached_glyph_blobs else None
        if cached is not None:
            self._glyph_blob_cache.move_to_end(glyph_key)
            blob = cached[0]
        else:
            builder_type = getattr(skia, "TextBlobBuilder", None)
            if builder_type is None or not callable(getattr(self._canvas, "drawTextBlob", None)):
                raise RuntimeError(
                    "This Skia Python build does not expose TextBlobBuilder.allocRunPos "
                    "and Canvas.drawTextBlob; pre-shaped text cannot be rendered."
                )
            font = self._get_text_font(skia, typeface, size)
            points = [skia.Point(px, py) for px, py in glyph_key[3]]
            builder = builder_type()
            builder.allocRunPos(font, list(glyph_key[2]), points)
            blob = builder.make()
            if blob is not None and self._max_cached_glyph_blobs:
                self._glyph_blob_cache[glyph_key] = (blob, typeface)
                self._glyph_blob_cache.move_to_end(glyph_key)
                while len(self._glyph_blob_cache) > self._max_cached_glyph_blobs:
                    self._glyph_blob_cache.popitem(last=False)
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
        x, y, width, height = self._snap_rect(x, y, width, height)
        skia = self._module()
        self._canvas.clipRect(skia.Rect.MakeXYWH(x, y, width, height))

    def _polygon(self, points):
        path = self._module().Path()
        path.moveTo(*points[0])
        for point in points[1:]:
            path.lineTo(*point)
        path.close()
        return path

    def clip_polygon(self, points):
        self._canvas.clipPath(self._polygon(points), True)

    def draw_polygon(self, points, color, *, stroke_width=0.0, blur=0.0):
        skia = self._module()
        paint = skia.Paint(AntiAlias=True, Color=color)
        if stroke_width:
            paint.setStyle(skia.Paint.kStroke_Style)
            paint.setStrokeWidth(stroke_width)
            paint.setStrokeJoin(skia.Paint.kRound_Join)
        if blur:
            paint.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
        self._canvas.drawPath(self._polygon(points), paint)

    def clip_rounded_rect(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        radius: float | tuple[float, float, float, float],
    ) -> None:
        x = _finite_number(x, "x")
        y = _finite_number(y, "y")
        width = _finite_number(width, "width")
        height = _finite_number(height, "height")
        radii = _radius_values(radius)
        if width < 0 or height < 0:
            raise ValueError("Clip bounds and radius cannot be negative.")
        x, y, width, height = self._snap_rect(x, y, width, height)
        if width == 0 or height == 0:
            self._canvas.clipRect(self._module().Rect.MakeEmpty())
            return
        radii = tuple(
            self._pixel_snap(value, min(self.size.scale, self.size.scale_y or self.size.scale))
            for value in radii
        )
        skia = self._module()
        rect = skia.Rect.MakeXYWH(x, y, width, height)
        if any(radii):
            self._canvas.clipPath(_continuous_corner_path(skia, rect, radii), True)
        else:
            self._canvas.clipRect(rect, True)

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
