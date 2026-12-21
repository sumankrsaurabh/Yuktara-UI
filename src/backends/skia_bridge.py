"""Pixel extraction bridge from Skia raster images to SDL RGBA textures."""

from __future__ import annotations

from .sdl3 import PixelFrame


def skia_image_to_rgba(
    image,
    *,
    skia_module,
    width: int,
    height: int,
    buffer: bytearray | None = None,
    opaque: bool = False,
) -> PixelFrame:
    """Read a Skia image into tightly packed RGBA8 bytes.

    The explicit color/alpha types avoid assuming the host's native N32 order.
    Pass a reusable ``buffer`` across frames to avoid per-frame allocations.
    """
    if image is None:
        raise ValueError("Cannot extract pixels from a None Skia image.")
    if width <= 0 or height <= 0:
        raise ValueError("Image dimensions must be positive.")

    row_bytes = width * 4
    expected_bytes = row_bytes * height
    if buffer is not None:
        if len(buffer) != expected_bytes:
            raise ValueError(
                f"Expected reusable buffer of {expected_bytes} bytes, got {len(buffer)}."
            )
        pixels = buffer
    else:
        pixels = bytearray(expected_bytes)

    alpha_type = (
        skia_module.AlphaType.kOpaque_AlphaType
        if opaque
        else skia_module.AlphaType.kUnpremul_AlphaType
    )
    info = skia_module.ImageInfo.Make(
        width,
        height,
        skia_module.ColorType.kRGBA_8888_ColorType,
        alpha_type,
    )
    ok = image.readPixels(info, pixels, row_bytes, 0, 0)
    if not ok:
        raise RuntimeError("Skia could not convert the image to RGBA8888.")
    return PixelFrame(width, height, pixels if buffer is not None else bytes(pixels), row_bytes)


def renderer_frame(
    renderer,
    *,
    skia_module,
    buffer: bytearray | None = None,
    opaque: bool = False,
) -> PixelFrame:
    """Convenience adapter for Yuktara UI's SkiaRenderer."""
    size = renderer.size
    return skia_image_to_rgba(
        renderer.snapshot(),
        skia_module=skia_module,
        width=size.pixel_width,
        height=size.pixel_height,
        buffer=buffer,
        opaque=opaque,
    )