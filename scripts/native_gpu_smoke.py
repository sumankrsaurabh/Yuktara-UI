"""Verify an SDL3-owned OpenGL context with Skia GPU drawing."""

from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from yuktara_ui.native import Label, column
from yuktara_ui.native.compose.runtime import NativeRuntime
from yuktara_ui.native.platform import SDL3Window
from yuktara_ui.native.rendering.renderer import RenderSize, SkiaRenderer


def main() -> None:
    width, height = 640, 360
    renderer = SkiaRenderer(RenderSize(width, height))
    window = SDL3Window(
        "Yuktara UI OpenGL + Skia GPU smoke",
        width,
        height,
        resizable=False,
        gpu_backend="opengl",
    )
    root = column(
        Label("SDL3 OpenGL + Skia GPU"),
        Label("This frame is drawn directly into the SDL OpenGL framebuffer."),
        spacing=12,
        padding=24,
    )
    runtime = NativeRuntime(lambda: root, renderer, width, height)
    submitted_frames = 0

    def frame_provider(active_runtime: NativeRuntime) -> None:
        nonlocal submitted_frames
        if not renderer.is_gpu_backed:
            raise RuntimeError("The renderer did not attach to the SDL OpenGL context.")
        if renderer.capabilities.name != "skia-opengl":
            raise RuntimeError("Skia did not report its active OpenGL backend.")
        if renderer.capabilities.hardware_accelerated != window.hardware_accelerated:
            raise RuntimeError("Renderer capabilities do not match the OpenGL driver.")
        active_runtime.render()
        renderer.flush_gpu()
        screenshot = renderer.to_png_bytes()
        if not screenshot.startswith(b"\x89PNG\r\n\x1a\n"):
            raise RuntimeError("The Skia GPU framebuffer did not produce a PNG snapshot.")
        skia = renderer._module()
        pixel = bytearray(4)
        pixel_info = skia.ImageInfo.Make(
            1,
            1,
            skia.ColorType.kRGBA_8888_ColorType,
            skia.AlphaType.kUnpremul_AlphaType,
        )
        decoded = skia.Image.MakeFromEncoded(skia.Data.MakeWithCopy(screenshot))
        if decoded is None or not decoded.readPixels(pixel_info, pixel, 4, 0, 0):
            raise RuntimeError("Could not decode the Skia GPU framebuffer snapshot.")
        if tuple(pixel) != (245, 247, 250, 255):
            raise RuntimeError(f"Unexpected rendered background pixel: {tuple(pixel)}.")
        submitted_frames += 1
        return None

    window.run_runtime(runtime, frame_provider, max_frames=3)
    if submitted_frames != 3:
        raise RuntimeError(f"Expected 3 submitted GPU frames, got {submitted_frames}.")
    print(
        "SDL3 OpenGL + Skia smoke test passed (3 frames); "
        f"vendor={window.gl_vendor!r}, renderer={window.gl_renderer!r}, "
        f"hardware_accelerated={window.hardware_accelerated}"
    )


if __name__ == "__main__":
    main()
