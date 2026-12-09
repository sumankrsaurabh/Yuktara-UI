"""Launch the live native component gallery with either Yuktara brand palette.

Examples:
    python -m examples.palette_showcase
    python -m examples.palette_showcase --palette blue
    python -m examples.palette_showcase --palette teal --scheme dark
    python -m examples.palette_showcase --palette blue --scheme dark-high-contrast
"""
from __future__ import annotations

import argparse
from collections.abc import Sequence

from yuktara_ui.native import NativeTheme, run_app

from examples.component_gallery import ComponentGallery


PALETTES = ("teal", "blue")
SCHEMES = ("light", "dark", "light-high-contrast", "dark-high-contrast")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Explore Yuktara UI's live native components and brand themes."
    )
    parser.add_argument(
        "--palette",
        choices=PALETTES,
        default="teal",
        help="Brand palette to preview (default: teal).",
    )
    parser.add_argument(
        "--scheme",
        choices=SCHEMES,
        default="light",
        help="Color scheme to preview (default: light).",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    theme = NativeTheme.for_palette(args.palette, args.scheme)
    run_app(
        ComponentGallery().build,
        title=f"Yuktara UI — {args.palette.title()} / {args.scheme}",
        theme=theme,
    )


if __name__ == "__main__":
    main()
