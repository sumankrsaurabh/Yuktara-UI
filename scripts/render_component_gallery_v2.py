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


def _find_node(node, *, accessibility_label: str):
    if node.accessibility_label == accessibility_label:
        return node
    for child in node.children:
        found = _find_node(child, accessibility_label=accessibility_label)
        if found is not None:
            return found
    return None


def render_viewport(width: int, height: int) -> Image.Image:
    # Build the actual V2 responsive shell. AdaptiveLayout chooses the
    # expanded sidebar or compact horizontal-navigation variant by width.
    root = ComponentGalleryV2().build()
    engine = LayoutEngine()
    bounds = Rect(0, 0, width, height)
    engine.layout(root, bounds)
    hero = _find_node(
        root,
        accessibility_label="Purple, blue and teal gradient gallery banner",
    )
    if hero is None:
        raise AssertionError("The component gallery hero CustomPaint node is missing")
    if abs(hero.bounds.height - 188.0) > 0.5:
        raise AssertionError(
            f"Gallery hero must retain 188 logical pixels at {width}px width; "
            f"measured {hero.bounds.height:.1f}px"
        )

    renderer = SkiaRenderer(RenderSize(width, height))
    try:
        engine.layout(root, bounds)
        # Verify the second layout pass used by this renderer is idempotent too.
        hero = _find_node(
            root,
            accessibility_label="Purple, blue and teal gradient gallery banner",
        )
        if hero is None or abs(hero.bounds.height - 188.0) > 0.5:
            measured = None if hero is None else hero.bounds.height
            raise AssertionError(
                f"Gallery hero changed size on the render pass at {width}px width: {measured}"
            )
        print(
            f"Gallery hero bounds at {width}px: "
            f"x={hero.bounds.x:.1f}, y={hero.bounds.y:.1f}, "
            f"width={hero.bounds.width:.1f}, height={hero.bounds.height:.1f}"
        )
        LayoutTreePainter(
            renderer, default_text_color=THEME.foreground
        ).paint(root, clear_color=THEME.background)
        image = Image.open(__import__("io").BytesIO(renderer.to_png_bytes())).convert("RGB")

        # Inspect a vertical run of pixels near the right side of the hero,
        # away from the overlaid text and badges. A short run indicates that
        # only a narrow strip of the intended gradient was actually painted.
        sample_x = round(width * (0.80 if width < 905 else 0.68))
        scan_limit = min(height, 400 if width < 905 else 230)
        chromatic_rows = [
            y for y in range(scan_limit)
            if max(image.getpixel((sample_x, y))) - min(image.getpixel((sample_x, y))) > 40
        ]
        longest_run = 0
        current_run = 0
        previous_y = None
        for y in chromatic_rows:
            current_run = current_run + 1 if previous_y == y - 1 else 1
            longest_run = max(longest_run, current_run)
            previous_y = y
        if longest_run < 120:
            raise AssertionError(
                f"Gallery hero gradient spans only {longest_run}px at {width}px width; "
                "expected at least 120px of visible vertical fill"
            )
        return image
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
