"""Render the complete native component gallery to one tall PNG.

The catalogue reuses the live component builders from the interactive gallery
and paints their layout trees through the Skia CPU renderer. Each category is
rendered in a bounded canvas to prevent fill-sized examples from stretching
the complete document. Some controls use curated sample values, so this is a
visual overview rather than an untouched-state API reference.
"""
from __future__ import annotations

import argparse
import sys
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
sys.path.insert(0, str(EXAMPLES))

from yuktara_ui import Alignment, Grid, GridItem, LayoutEngine, LayoutRules, NativeTheme, Rect, Text, column  # noqa: E402
from yuktara_ui.native.rendering import LayoutTreePainter  # noqa: E402
from yuktara_ui.native.rendering.renderer import (  # noqa: E402
    RenderSize,
    SkiaRenderer,
)
from component_gallery import ComponentGallery, PAGES  # noqa: E402

PAGE_HEIGHT = 2200
PAGE_GAP = 24


def _render_tree(root, width: int, max_height: int, theme: NativeTheme) -> Image.Image:
    engine = LayoutEngine()
    engine.layout(root, Rect(0, 0, width, max_height))
    renderer = SkiaRenderer(RenderSize(width, max_height))
    try:
        engine.layout(root, Rect(0, 0, width, max_height))
        LayoutTreePainter(
            renderer, default_text_color=theme.foreground
        ).paint(root, clear_color=theme.background)
        rendered = Image.open(BytesIO(renderer.to_png_bytes())).convert("RGB")
    finally:
        renderer.release_gpu()

    background = Image.new("RGB", rendered.size, rendered.getpixel((0, 0)))
    difference = ImageChops.difference(rendered, background).convert("L")
    bounds = difference.point(lambda value: 255 if value > 8 else 0).getbbox()
    if bounds is not None:
        bottom = min(max_height, bounds[3] + 32)
        rendered = rendered.crop((0, 0, width, bottom))
    return rendered


def render_catalogue(output: Path, width: int = 1440) -> tuple[int, int]:
    theme = NativeTheme()
    gallery = ComponentGallery()
    column_span = LayoutRules().column_grid(width).columns

    header = column(
        Text("Yuktara UI", role="headline"),
        Text("Native component catalogue · all eleven gallery categories", role="body"),
        Text(
            "Skia CPU render · default light theme · shared responsive page grid",
            role="caption",
        ),
        spacing=8,
        cross_align=Alignment.STRETCH,
    )
    for child in header.children:
        if child.kind == "text":
            child.width = "100%"
    header_grid = Grid.for_viewport(
        (GridItem(header, column_span=column_span),), width, theme=theme
    ).build()
    sections = [_render_tree(header_grid, width, 320, theme)]
    for page in PAGES:
        page_root = column(
            Text(page, role="h3"),
            gallery._page(page),
            spacing=16,
            cross_align=Alignment.STRETCH,
        )
        page_grid = Grid.for_viewport(
            (GridItem(page_root, column_span=column_span),), width, theme=theme
        ).build()
        sections.append(_render_tree(page_grid, width, PAGE_HEIGHT, theme))

    background = sections[0].getpixel((0, 0))
    total_height = sum(section.height for section in sections)
    total_height += PAGE_GAP * (len(sections) - 1)
    catalogue = Image.new("RGB", (width, total_height), background)
    y = 0
    for section in sections:
        catalogue.paste(section, (0, y))
        y += section.height + PAGE_GAP

    output.parent.mkdir(parents=True, exist_ok=True)
    catalogue.save(output, format="PNG", optimize=True)
    return width, total_height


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
