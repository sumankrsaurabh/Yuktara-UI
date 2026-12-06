"""Showcase the public custom graphics API with native Skia rendering.

Run: python -m examples.custom_graphics_showcase
"""
from __future__ import annotations

from yuktara_ui import (
    CustomPaint,
    LinearGradient,
    Paint,
    Path,
    RadialGradient,
    Text,
    column,
    run_app,
)


def paint_artwork(canvas):
    width = canvas.bounds.width
    height = canvas.bounds.height

    canvas.draw_linear_gradient_rect(
        0, 0, width, height,
        LinearGradient((0xFF111827, 0xFF263B5C), vertical=True),
        radius=18,
    )
    canvas.draw_radial_gradient_rect(
        width * 0.68, height * 0.36, width * 0.26, height * 0.55,
        RadialGradient((0xAA79B8FF, 0x0079B8FF), width * 0.81, height * 0.64, width * 0.25),
        radius=18,
    )

    wave = (
        Path()
        .move_to(width * 0.08, height * 0.68)
        .cubic_to(width * 0.28, height * 0.34, width * 0.42, height * 0.92, width * 0.62, height * 0.57)
        .cubic_to(width * 0.75, height * 0.34, width * 0.86, height * 0.48, width * 0.94, height * 0.22)
    )
    canvas.draw_path(wave, Paint(color=0xFFB9D8FF, style="stroke", stroke_width=3))
    canvas.draw_circle(width * 0.68, height * 0.36, 5, Paint(color=0xFFFFFFFF))
    canvas.draw_text("CUSTOM GRAPHICS", width * 0.08, height * 0.18, color=0xFFFFFFFF)


def build_showcase():
    return column(
        Text("Yuktara UI · Custom Graphics", role="headline"),
        Text("Vector paths, transforms and native gradient paints", role="body"),
        CustomPaint(
            painter=paint_artwork,
            width="100%",
            height=320,
            accessibility_label="Custom vector artwork with linear and radial gradients",
        ).build(),
        spacing=14,
        padding=24,
    )


if __name__ == "__main__":
    run_app(build_showcase, title="Yuktara UI · Custom Graphics")
