"""Deterministic visual golden tests for the Rust Skia renderer fast path."""
from __future__ import annotations

import hashlib
import pytest

from backends.rust_renderer import RustSkiaRenderer
from layout import LayoutEngine, LayoutNode, Rect
from rendering import RenderSize

try:
    from layout._layout_accel import NativeSkiaSurface
except ImportError:
    NativeSkiaSurface = None


def _render_hash(root: LayoutNode, width: int, height: int, clear: int = 0xFFFFFFFF) -> str:
    renderer = RustSkiaRenderer(RenderSize(width, height))
    LayoutEngine().layout(root, Rect(0, 0, width, height))
    assert renderer.paint_simple_tree(root, clear_color=clear, default_text_color=0xFF000000)
    return hashlib.sha256(renderer._surface.rgba_pixels()).hexdigest()


@pytest.mark.skipif(NativeSkiaSurface is None, reason="Rust renderer extension not installed")
def test_visual_golden_card_with_border_shadow_and_opacity():
    def build_scene():
        return LayoutNode.box(
            LayoutNode.box(
                LayoutNode.box(
                    width=20,
                    height=12,
                    background=0xFF2563EB,
                    radius=3.0,
                    opacity=0.8,
                ),
                width=40,
                height=24,
                background=0xFFFFFFFF,
                border_color=0xFFCBD5E1,
                border_width=1.0,
                shadow_elevation=2,
                radius=6.0,
                clip_children=True,
                align="center",
            ),
            width=64,
            height=48,
            align="center",
        )

    first = _render_hash(build_scene(), 64, 48)
    second = _render_hash(build_scene(), 64, 48)
    assert first == second

    changed = build_scene()
    changed.children[0].border_color = 0xFFFF0000
    assert _render_hash(changed, 64, 48) != first
