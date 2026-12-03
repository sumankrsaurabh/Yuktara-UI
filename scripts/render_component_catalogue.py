"""Render the complete native component gallery to one tall PNG.

The catalogue reuses the live component builders from the interactive gallery
and paints their layout tree through the Skia CPU renderer. Some controls use
curated sample values (such as selected/checked states), so this is a visual
component overview rather than an untouched-state API reference.
"""
from __future__ import annotations

import argparse
import sys
from math import ceil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
sys.path.insert(0, str(EXAMPLES))

from yuktara_ui import LayoutEngine, NativeTheme, Rect, Text, column  # noqa: E402
from yuktara_ui.native.rendering import LayoutTreePainter  # noqa: E402
from yuktara_ui.native.rendering.renderer import (  # noqa: E402
    RenderSize,
    SkiaRenderer,
)
from component_gallery import ComponentGallery, PAGES  # noqa: E402


def render_catalogue(output: Path, width: int = 1440) -> tuple[int, int]:
    theme = NativeTheme()
    gallery = ComponentGallery()

    content = [
        Text("Yuktara UI", role="headline"),
        Text("Native component catalogue · all seven gallery categories", role="body"),
        Text(
            "Skia CPU render · default light theme · representative component examples",
            role="caption",
        ),
    ]
    for page in PAGES:
        content.append(
            column(
                Text(page, role="h2"),
                gallery._page(page),
                spacing=16,
            )
        )

    root = column(*content, spacing=28, padding=32)
    engine = LayoutEngine()
    engine.layout(root, Rect(0, 0, width, 24000))
    height = max(1, ceil(root.measured_size.height))
    if height > 24000:
        raise RuntimeError(
            f"Catalogue is {height}px tall; split it into multiple exports."
        )

    renderer = SkiaRenderer(RenderSize(width, height))
    try:
        engine.layout(root, Rect(0, 0, width, height))
        LayoutTreePainter(
            renderer, default_text_color=theme.foreground
        ).paint(root, clear_color=theme.background)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(renderer.to_png_bytes())
    finally:
        renderer.release_gpu()

    return width, height


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/yuktara-ui-component-catalogue.png"),
    )
    parser.add_argument("--width", type=int, default=1440)
    args = parser.parse_args()
    width, height = render_catalogue(args.output, args.width)
    print(f"Rendered {args.output} ({width} × {height}px)")


if __name__ == "__main__":
    main()
