"""Pixel-level regression tests for the native Skia CPU renderer.

These tests are run by the dedicated Skia visual workflow, not the dependency-free
cross-platform unit-test matrix.
"""
from __future__ import annotations

from io import BytesIO

import pytest

skia = pytest.importorskip("skia")
Image = pytest.importorskip("PIL.Image")

from yuktara_ui.native import LayoutEngine, NativeTheme, Rect
from yuktara_ui.native.layout import LayoutNode
from yuktara_ui.native.rendering import LayoutTreePainter
from yuktara_ui.native.rendering.renderer import RenderSize, SkiaRenderer


PALETTES = ("teal", "blue")
SCHEMES = ("light", "dark", "light-high-contrast", "dark-high-contrast")


def _rgba(argb: int) -> tuple[int, int, int, int]:
    return (
        (argb >> 16) & 0xFF,
        (argb >> 8) & 0xFF,
        argb & 0xFF,
        (argb >> 24) & 0xFF,
    )


@pytest.mark.parametrize("palette", PALETTES)
@pytest.mark.parametrize("scheme", SCHEMES)
def test_skia_rasterizes_theme_surface_and_primary_component_pixels(palette, scheme):
    theme = NativeTheme.for_palette(palette, scheme)
    renderer = SkiaRenderer(RenderSize(64, 64))
    try:
        root = LayoutNode(
            kind="box",
            background=theme.surface,
            children=[
                LayoutNode(
                    kind="box",
                    width=24,
                    height=24,
                    background=theme.primary,
                )
            ],
        )
        LayoutEngine().layout(root, Rect(0, 0, 64, 64))
        LayoutTreePainter(renderer, default_text_color=theme.foreground).paint(
            root, clear_color=theme.background
        )

        png = renderer.to_png_bytes()
        rendered = Image.open(BytesIO(png)).convert("RGBA")

        assert rendered.size == (64, 64)
        assert rendered.getpixel((12, 12)) == _rgba(theme.primary)
        assert rendered.getpixel((48, 48)) == _rgba(theme.surface)
    finally:
        renderer.release_gpu()
