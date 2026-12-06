import pytest

from yuktara_ui.native import (
    Align, Alignment, Divider, Grid, GridItem, GridOverlay, LayoutEngine,
    Positioned, Rect, SizedBox, Size, column, stack,
)
from yuktara_ui.native.layout import LayoutNode
from yuktara_ui.native.layout.engine import hit_test


def test_align_supports_independent_horizontal_and_vertical_axes():
    child = LayoutNode.box(intrinsic_size=Size(20, 10))
    aligned = Align(child, horizontal=Alignment.END, vertical=Alignment.CENTER,
                    width="100%", height="100%").build()
    LayoutEngine().layout(aligned, Rect(0, 0, 100, 80))
    assert child.bounds == Rect(80, 35, 20, 10)


def test_align_can_stretch_one_axis_and_center_the_other():
    child = LayoutNode.box(intrinsic_size=Size(20, 10))
    aligned = Align(child, horizontal=Alignment.STRETCH, vertical=Alignment.CENTER,
                    width="100%", height="100%").build()
    LayoutEngine().layout(aligned, Rect(0, 0, 120, 80))
    assert child.bounds == Rect(0, 35, 120, 10)


def test_sized_box_applies_fixed_and_minimum_dimensions_inside_parent():
    sized = SizedBox(LayoutNode.box(intrinsic_size=Size(20, 10)),
                     width=160, min_height=44).build()
    root = LayoutNode.column(sized, cross_align=Alignment.START)
    LayoutEngine().layout(root, Rect(0, 0, 200, 100))
    assert sized.bounds == Rect(0, 0, 160, 44)


def test_sized_box_can_be_an_empty_spacer_inside_parent():
    sized = SizedBox(width=24, height=16).build()
    root = LayoutNode.column(sized, cross_align=Alignment.START)
    LayoutEngine().layout(root, Rect(0, 0, 100, 60))
    assert sized.bounds == Rect(0, 0, 24, 16)


def test_grid_items_fill_cells_and_keep_explicit_placement():
    first_content = LayoutNode.box(intrinsic_size=Size(20, 12))
    second_content = LayoutNode.box(intrinsic_size=Size(20, 12))
    grid = Grid([GridItem(first_content, row=0, column=0),
                 GridItem(second_content, row=0, column=1)],
                columns=2, column_gap=10, row_gap=8).build()
    LayoutEngine().layout(grid, Rect(0, 0, 210, 80))
    assert first_content.bounds == Rect(0, 0, 100, 12)
    assert second_content.bounds == Rect(110, 0, 100, 12)


@pytest.mark.parametrize("kwargs", [
    {"row": -1}, {"column": True}, {"row_span": 0}, {"column_span": False},
])
def test_grid_item_rejects_invalid_placement(kwargs):
    with pytest.raises(ValueError):
        GridItem(LayoutNode.box(), **kwargs)


def test_positioned_uses_layout_node_validation_for_dimensions():
    with pytest.raises(ValueError):
        Positioned(LayoutNode.box(), width=float("inf")).build()


@pytest.mark.parametrize("kwargs", [
    {"columns": 0}, {"columns": True}, {"gutter": -1},
    {"margin": float("inf")}, {"baseline_step": 0}, {"color": -1},
])
def test_grid_overlay_rejects_invalid_guides(kwargs):
    with pytest.raises((TypeError, ValueError)):
        GridOverlay(**kwargs)


def test_grid_overlay_is_a_noninteractive_custom_paint_layer():
    overlay = GridOverlay(columns=4, gutter=12, margin=16, baseline_step=8).build()
    assert overlay.width == "100%"
    assert overlay.height == "100%"
    assert overlay.accessibility_label == "Layout grid guides"
    assert overlay.accessibility_hidden is True
    assert overlay.hit_test_enabled is False
    assert callable(overlay.paint_callback)


def test_grid_overlay_does_not_steal_pointer_hits_from_content():
    content = LayoutNode.box(width="100%", height="100%",
                             accessibility_role="button",
                             on_click=lambda _event: None)
    overlay = GridOverlay(columns=4).build()
    root = stack(content, overlay)
    LayoutEngine().layout(root, Rect(0, 0, 100, 80))
    assert hit_test(root, 12, 12) is content


def test_divider_margin_insets_horizontal_rule():
    divider = Divider(margin=12).build()
    root = column(divider, cross_align=Alignment.STRETCH)
    LayoutEngine().layout(root, Rect(0, 0, 200, 32))
    line = divider.children[0]
    assert line.bounds == Rect(12, 0, 176, 1)


def test_divider_margin_insets_vertical_rule():
    divider = Divider(vertical=True, margin=10).build()
    root = LayoutNode.row(divider, height=100, cross_align=Alignment.STRETCH)
    LayoutEngine().layout(root, Rect(0, 0, 32, 100))
    line = divider.children[0]
    assert line.bounds == Rect(0, 10, 1, 80)


def test_gallery_uses_separate_input_and_selection_components():
    from examples.component_gallery_v2 import ComponentGalleryV2, _PAGE_BUILDERS

    gallery = ComponentGalleryV2()
    assert _PAGE_BUILDERS["Inputs"] == "_inputs"
    assert _PAGE_BUILDERS["Selection"] == "_selection"
    assert gallery._build_page("Inputs").kind == "column"
    assert gallery._build_page("Selection").kind == "column"
