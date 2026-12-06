import pytest

from yuktara_ui.native import Align, Alignment, GridOverlay, LayoutEngine, Rect, SizedBox, Size
from yuktara_ui.native.layout import LayoutNode


def test_align_supports_independent_horizontal_and_vertical_axes():
    child = LayoutNode.box(intrinsic_size=Size(20, 10))
    aligned = Align(
        child,
        horizontal=Alignment.END,
        vertical=Alignment.CENTER,
        width="100%",
        height="100%",
    ).build()
    LayoutEngine().layout(aligned, Rect(0, 0, 100, 80))
    assert child.bounds == Rect(80, 35, 20, 10)


def test_align_can_stretch_one_axis_and_center_the_other():
    child = LayoutNode.box(intrinsic_size=Size(20, 10))
    aligned = Align(
        child,
        horizontal=Alignment.STRETCH,
        vertical=Alignment.CENTER,
        width="100%",
        height="100%",
    ).build()
    LayoutEngine().layout(aligned, Rect(0, 0, 120, 80))
    assert child.bounds == Rect(0, 35, 120, 10)


def test_sized_box_applies_fixed_and_minimum_dimensions():
    sized = SizedBox(
        LayoutNode.box(intrinsic_size=Size(20, 10)),
        width=160,
        min_height=44,
    ).build()
    LayoutEngine().layout(sized, Rect(0, 0, 200, 100))
    assert sized.bounds.width == 160
    assert sized.bounds.height == 44


def test_sized_box_can_be_an_empty_spacer():
    sized = SizedBox(width=24, height=16).build()
    LayoutEngine().layout(sized, Rect(0, 0, 100, 60))
    assert sized.bounds == Rect(0, 0, 24, 16)


@pytest.mark.parametrize("kwargs", [
    {"columns": 0},
    {"columns": True},
    {"gutter": -1},
    {"margin": float("inf")},
    {"baseline_step": 0},
    {"color": -1},
])
def test_grid_overlay_rejects_invalid_guides(kwargs):
    with pytest.raises((TypeError, ValueError)):
        GridOverlay(**kwargs)


def test_grid_overlay_builds_a_transparent_custom_paint_layer():
    overlay = GridOverlay(columns=4, gutter=12, margin=16, baseline_step=8).build()
    assert overlay.width == "100%"
    assert overlay.height == "100%"
    assert overlay.accessibility_label == "Layout grid guides"
    assert callable(overlay.paint_callback)
