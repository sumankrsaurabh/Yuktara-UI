"""Render the refreshed V2 gallery at desktop and compact native viewport sizes."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image
from yuktara_ui import LayoutEngine, Rect
from yuktara_ui.native.rendering import LayoutTreePainter
from yuktara_ui.native.rendering.renderer import RenderSize, SkiaRenderer

from examples.component_gallery_v2 import ComponentGalleryV2, THEME


def render_viewport(width: int, height: int) -> Image.Image:
    # Build the actual V2 responsive shell. AdaptiveLayout chooses the
    # expanded sidebar or compact horizontal-navigation variant by width.
    root = ComponentGalleryV2().build()
    engine = LayoutEngine()
    bounds = Rect(0, 0, width, height)
    engine.layout(root, bounds)
    renderer = SkiaRenderer(RenderSize(width, height))
    try:
        engine.layout(root, bounds)
        LayoutTreePainter(
            renderer, default_text_color=THEME.foreground
        ).paint(root, clear_color=THEME.background)
        return Image.open(__import__("io").BytesIO(renderer.to_png_bytes())).convert("RGB")
    finally:
        renderer.release_gpu()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/gallery-v2"))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    for name, width, height in (
        ("desktop", 1440, 1000),
        ("compact", 430, 932),
    ):
        image = render_viewport(width, height)
        path = args.output_dir / f"yuktara-ui-gallery-v2-{name}.png"
        image.save(path, format="PNG", optimize=True)
        print(f"Rendered {path} ({width} × {height}px)")


if __name__ == "__main__":
    main()
