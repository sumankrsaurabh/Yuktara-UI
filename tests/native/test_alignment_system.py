import pytest

from yuktara_ui.native import (
    Align, Alignment, Divider, Grid, GridItem, GridOverlay, LayoutEngine,
    LayoutRules, LocalTheme, NativeTheme, Positioned, Rect, SizedBox, Size,
    column, row, stack,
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



def test_row_and_column_inherit_composition_local_spacing_rules():
    theme = NativeTheme(rules=LayoutRules(grid_unit=11))
    expected = theme.rules.space(2)
    with LocalTheme.provides(theme):
        horizontal = row(LayoutNode.box())
        vertical = column(LayoutNode.box())

    assert horizontal.spacing == expected
    assert vertical.spacing == expected


def test_row_and_column_reject_invalid_explicit_themes():
    with pytest.raises(TypeError, match="NativeTheme"):
        row(LayoutNode.box(), theme=object())
    with pytest.raises(TypeError, match="NativeTheme"):
        column(LayoutNode.box(), theme=object())


def test_align_rejects_baseline_alignment_outside_a_text_row():
    with pytest.raises(ValueError, match="row"):
        Align(LayoutNode.box(), horizontal=Alignment.BASELINE)
    with pytest.raises(ValueError, match="row"):
        Align(LayoutNode.box(), vertical=Alignment.BASELINE)


def test_grid_overlay_guides_match_track_and_gutter_edges():
    overlay = GridOverlay(columns=3, gutter=10, margin=20, baseline_step=50).build()
    overlay.bounds = Rect(0, 0, 300, 100)
    calls = []

    class RecordingRenderer:
        def save(self):
            pass

        def restore(self):
            pass

        def translate(self, _x, _y):
            pass

        def clip_rect(self, _x, _y, _width, _height):
            pass

        def draw_line(self, x1, y1, x2, y2, color, *, stroke_width=1):
            calls.append((x1, y1, x2, y2, color, stroke_width))

    overlay.paint_callback(RecordingRenderer(), overlay)
    vertical = sorted({call[0] for call in calls if call[0] == call[2] and call[1] == 0 and call[3] == 100})
    assert vertical == pytest.approx([20, 100, 110, 190, 200, 280])
    assert any(call[1] == call[3] == 50 for call in calls)


def test_grid_overlay_keeps_guides_inside_narrow_viewport():
    overlay = GridOverlay(columns=12, gutter=24, margin=24).build()
    overlay.bounds = Rect(0, 0, 20, 80)
    calls = []

    class RecordingRenderer:
        def save(self):
            pass

        def restore(self):
            pass

        def translate(self, _x, _y):
            pass

        def clip_rect(self, _x, _y, _width, _height):
            pass

        def draw_line(self, x1, y1, x2, y2, color, *, stroke_width=1):
            calls.append((x1, y1, x2, y2))

    overlay.paint_callback(RecordingRenderer(), overlay)
    assert calls
    assert all(0 <= min(x1, x2) <= max(x1, x2) <= 20 for x1, _, x2, _ in calls)



def test_vertical_divider_has_a_visible_natural_extent_in_centered_row():
    divider = Divider(vertical=True).build()
    root = row(LayoutNode.box(intrinsic_size=Size(20, 20)), divider)
    LayoutEngine().layout(root, Rect(0, 0, 200, 80))
    assert divider.bounds.height == 24
    assert divider.bounds.y == 28


def test_vertical_divider_explicit_extent_and_margin_are_composed():
    divider = Divider(vertical=True, extent=36, margin=8).build()
    root = row(LayoutNode.box(intrinsic_size=Size(20, 20)), divider)
    LayoutEngine().layout(root, Rect(0, 0, 200, 100))
    line = divider.children[0]
    assert line.bounds.height == 36
    assert line.bounds.y == divider.bounds.y + 8



def test_component_gallery_hero_keeps_fixed_height_on_compact_and_desktop():
    from examples.component_gallery_v2 import ComponentGalleryV2

    for width, height in ((430, 932), (1440, 1000)):
        root = ComponentGalleryV2().build()
        engine = LayoutEngine()
        bounds = Rect(0, 0, width, height)
        engine.layout(root, bounds)
        engine.layout(root, bounds)
        pending = [root]
        hero = None
        while pending:
            node = pending.pop()
            if node.accessibility_label == "Purple, blue and teal gradient gallery banner":
                hero = node
                break
            pending.extend(node.children)
        assert hero is not None
        assert hero.bounds.height == 188



def test_gallery_category_navigation_is_a_single_horizontal_scroller():
    from examples.component_gallery import _category_scroll

    navigation = _category_scroll([])
    assert navigation.kind == "scroll"
    assert navigation.scroll_axis == "horizontal"
    assert navigation.height == 48
    assert navigation.children[0].kind == "row"
    assert navigation.children[0].flex_wrap is False



def test_gallery_section_headings_fit_compact_content_width():
    from examples.component_gallery_v2 import ComponentGalleryV2

    root = ComponentGalleryV2().build()
    bounds = Rect(0, 0, 430, 932)
    engine = LayoutEngine()
    engine.layout(root, bounds)
    engine.layout(root, bounds)

    pending = [root]
    target = None
    while pending:
        node = pending.pop()
        if node.text == "Card interaction states":
            target = node
            break
        pending.extend(node.children)

    assert target is not None
    assert target.bounds.right <= bounds.right
    assert target.bounds.width > 0
    assert target.text_wrap is True
    # Specimen section headings use the shared compact 18px title style.
    assert target.font_size == 18



def test_gallery_specimen_titles_use_compact_wrapping_style():
    from examples.component_gallery import _sample
    from yuktara_ui import Text

    specimen = _sample("Card interaction states", Text("Example"))
    title = specimen.children[0]
    assert title.text == "Card interaction states"
    assert title.font_size == 18
    assert title.text_wrap is True
