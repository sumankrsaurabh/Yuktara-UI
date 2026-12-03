from __future__ import annotations

from types import SimpleNamespace

import pytest

from yuktara_ui.native import (
    Accordion, AccordionItem, Avatar, Chip, DataTable, FloatingActionButton, ListTile, NativeTheme, ProgressBar, ScrollView, Surface, Card, AppBar,
)


def test_floating_action_button_sizes_are_accessible_and_consistent():
    theme = NativeTheme()
    for size, expected in (("small", 48), ("regular", 56), ("large", 96)):
        node = FloatingActionButton("Create item", size=size, theme=theme).build()
        assert node.accessibility_role == "button"
        assert node.accessibility_label == "Create item"
        assert node.width == expected
        assert node.height == expected
        assert node.min_width == expected
        assert node.min_height == expected


def test_extended_fab_keeps_text_and_accessible_label():
    node = FloatingActionButton("New document", icon="+", extended=True).build()

    assert node.kind == "row"
    assert node.children[1].text == "New document"
    assert callable(node.children[0].paint_callback)
    assert node.accessibility_label == "New document"
    assert node.width is None
    assert node.min_height == 56
    assert node.padding.left == node.padding.right


def test_fab_disabled_state_has_no_activation():
    node = FloatingActionButton("Create", disabled=True).build()

    assert node.on_click is None
    assert node.accessibility_disabled is True


def test_chip_variants_and_selection_semantics():
    for variant in Chip.VARIANTS:
        node = Chip("Filter", variant=variant, selected=True).build()
        assert node.accessibility_label == "Filter"
        assert node.accessibility_selected is True
        assert node.min_height == NativeTheme().minimum_touch_target


def test_chip_variants_follow_filter_selection_and_touch_target_metrics():
    theme = NativeTheme()
    filled = Chip("Selected", selected=True, variant="filled", theme=theme).build()
    outlined = Chip("Selected", selected=True, variant="outlined", theme=theme).build()
    filter_chip = Chip("Selected", selected=True, variant="filter", theme=theme).build()
    assist = Chip("Selected", selected=True, variant="assist", theme=theme).build()

    assert filled.background == theme.primary
    assert filled.children[-1].text_color == theme.on_primary
    assert filled.border_width == 0
    assert outlined.background == theme.primary_soft
    assert outlined.border_color == theme.primary
    assert filter_chip.background == theme.primary_soft
    assert filter_chip.border_width == 0
    assert filter_chip.children[0].paint_callback is not None
    assert filter_chip.children[0].accessibility_hidden is True
    assert assist.background == theme.surface_container_low
    assert filled.radius == theme.radius_pill
    assert filled.height == theme.minimum_touch_target
    assert filled.children[-1].font_weight == "medium"
    assert filled.children[-1].text_letter_spacing == 0.5
    assert filter_chip.children[-1].accessibility_hidden is True


def test_chip_uses_semantic_state_layers_for_hover_and_pressed():
    from yuktara_ui.native.colors import Color, apply_state_layer

    theme = NativeTheme()
    node = Chip("Filter", on_click=lambda: None, theme=theme).build()
    resting = node.background
    foreground = theme.on_surface

    node.on_pointer_enter(None)
    expected_hover = apply_state_layer(
        Color((resting >> 16) & 255, (resting >> 8) & 255, resting & 255,
              (resting >> 24) & 255),
        Color((foreground >> 16) & 255, (foreground >> 8) & 255,
              foreground & 255, (foreground >> 24) & 255),
        "hover",
    ).to_argb()
    assert node.background == expected_hover

    node.on_pointer_down(None)
    expected_pressed = apply_state_layer(
        Color((resting >> 16) & 255, (resting >> 8) & 255, resting & 255,
              (resting >> 24) & 255),
        Color((foreground >> 16) & 255, (foreground >> 8) & 255,
              foreground & 255, (foreground >> 24) & 255),
        "pressed",
    ).to_argb()
    assert node.background == expected_pressed

    node.on_pointer_leave(None)
    assert node.background == resting


def test_chip_keeps_a_32_pixel_visual_inside_a_48_pixel_hit_target():
    from yuktara_ui.native.layout import LayoutEngine, Rect

    node = Chip("All", selected=True, variant="filter").build()
    LayoutEngine().layout(node, Rect(0, 0, 160, 48))

    assert node.bounds.height == 48
    assert node.background_bounds.height == 32
    assert node.radius == NativeTheme().radius_pill


def test_chip_hit_target_includes_the_clear_space_around_its_visual():
    from yuktara_ui.native.layout import Constraints, LayoutEngine, Rect, hit_test

    calls = []
    node = Chip("All", on_click=lambda: calls.append("selected")).build()
    engine = LayoutEngine()
    engine.measure(node, Constraints(0, 200, 0, 44))
    engine.arrange(node, Rect(0, 0, node.measured_size.width, 44))

    target = hit_test(node, node.bounds.x + node.bounds.width / 2, node.bounds.y + 1)

    assert target is node
    target.on_click(None)
    assert calls == ["selected"]


def test_chip_click_and_disabled_behavior():
    calls = []
    active = Chip("Selected", on_click=lambda: calls.append("clicked")).build()
    active.on_click(None)
    active.children[-1].on_pointer_up(None)
    disabled = Chip("Locked", disabled=True, on_click=lambda event: calls.append("bad")).build()

    assert calls == ["clicked", "clicked"]
    assert active.focus_ring_color == NativeTheme().focus
    assert active.accessibility_actions == ("activate",)
    assert disabled.on_click is None
    assert disabled.accessibility_disabled is True
    assert active.on_key_down(SimpleNamespace(key=SimpleNamespace(keycode=32, mod=0))) is True
    assert calls == ["clicked", "clicked", "clicked"]


def test_removable_chip_uses_accessible_vector_close_icon():
    removed = []
    node = Chip("Filter", on_delete=lambda: removed.append("Filter")).build()
    close = node.children[1]

    assert node.accessibility_role == "group"
    assert close.text is None
    assert close.paint_callback is not None
    assert close.accessibility_label == "Remove Filter"
    close.on_click(None)
    assert removed == ["Filter"]


def test_avatar_has_stable_dimensions_and_accessible_description():
    theme = NativeTheme()
    node = Avatar("Suman Kumar", initials="SK", size="large", theme=theme).build()

    assert node.text == "SK"
    assert node.width == 56
    assert node.height == 56
    assert node.radius == theme.radius_pill
    assert node.accessibility_role == "image"
    assert node.accessibility_label == "Suman Kumar"
    assert node.text_align == "center"
    assert node.text_vertical_align == "center"
    assert node.font_weight == "medium"


def test_avatar_typography_scales_with_avatar_size():
    theme = NativeTheme()

    small = Avatar("Avery Johnson", size="small", theme=theme).build()
    medium = Avatar("Avery Johnson", size="medium", theme=theme).build()
    large = Avatar("Avery Johnson", size="large", theme=theme).build()

    assert [small.font_size, medium.font_size, large.font_size] == [
        theme.type_label_medium,
        theme.type_label_large,
        theme.type_body_large,
    ]


def test_avatar_rejects_missing_accessible_name():
    with pytest.raises(ValueError, match="accessible label"):
        Avatar("")


def test_list_tile_composes_leading_title_subtitle_and_trailing():
    tile = ListTile(
        "Documents",
        subtitle="12 files",
        leading=Avatar("Documents", initials="D"),
        trailing=Chip("Synced"),
    ).build()

    assert tile.accessibility_role == "listitem"
    assert tile.accessibility_label == "Documents"
    assert len(tile.children) == 3
    title_block = tile.children[1]
    assert title_block.children[0].text == "Documents"
    assert title_block.children[1].text == "12 files"
    assert tile.min_height == 72
    assert title_block.children[0].font_size == NativeTheme().type_body_large
    assert title_block.children[1].font_size == NativeTheme().type_body_medium


def test_list_tile_dense_metric_stays_touch_friendly_and_compact():
    theme = NativeTheme()
    regular = ListTile("Regular", subtitle="Description", theme=theme).build()
    dense = ListTile("Dense", dense=True, theme=theme).build()
    dense_two_line = ListTile(
        "Dense", subtitle="Description", dense=True, theme=theme
    ).build()

    assert regular.min_height == 72
    assert dense.min_height == 48
    assert dense_two_line.min_height == 64
    assert regular.children[0].children[0].font_weight == "medium"
    assert regular.radius == theme.radius_extra_small


def test_list_tile_divider_paints_inside_row_inset():
    from unittest.mock import MagicMock
    from yuktara_ui.native.layout import LayoutEngine, Rect

    theme = NativeTheme()
    tile = ListTile("First", show_divider=True, theme=theme).build()
    LayoutEngine().layout(tile, Rect(10, 20, 300, 56))
    renderer = MagicMock()

    tile.paint_callback(renderer, tile)

    renderer.draw_rect.assert_called_once_with(
        26.0, 75.0, 268.0, 1, theme.outline_variant
    )


def test_list_tile_click_reaches_deep_text_and_selected_semantics():
    calls = []
    tile = ListTile(
        "Open settings",
        selected=True,
        on_click=lambda event: calls.append("open"),
    ).build()
    title = tile.children[0].children[0]

    assert tile.accessibility_role == "button"
    assert tile.accessibility_selected is True
    assert title.on_click is None
    assert title.on_pointer_up is not None
    title.on_pointer_up(None)
    assert calls == ["open"]


def test_list_tile_uses_neutral_hover_and_pressed_states_without_losing_selection():
    theme = NativeTheme()
    tile = ListTile(
        "Selected item",
        selected=True,
        on_click=lambda _event: None,
        theme=theme,
    ).build()

    assert tile.focus_ring_color == theme.focus
    assert tile.focus_ring_width == 2.0
    tile.on_pointer_enter(None)
    assert tile.background == theme.primary_soft
    tile.on_pointer_down(None)
    assert tile.background == theme.primary_soft
    tile.on_pointer_leave(None)
    assert tile.background == theme.primary_soft


def test_unselected_list_tile_uses_neutral_hover_and_pressed_surfaces():
    theme = NativeTheme()
    tile = ListTile(
        "Item",
        on_click=lambda _event: None,
        theme=theme,
    ).build()

    tile.on_pointer_enter(None)
    assert tile.background == theme.surface_container_low
    tile.on_pointer_down(None)
    assert tile.background == theme.surface_container_high
    tile.on_pointer_up(None)
    assert tile.background == theme.surface_container_low
    tile.on_pointer_leave(None)
    assert tile.background == theme.surface


def test_static_and_disabled_list_tiles_do_not_advertise_keyboard_focus():
    theme = NativeTheme()
    static = ListTile("Static", theme=theme).build()
    disabled = ListTile(
        "Disabled", disabled=True, on_click=lambda _event: None, theme=theme
    ).build()

    assert static.focus_ring_color is None
    assert disabled.focus_ring_color is None


def test_disabled_list_tile_does_not_install_row_activation():
    tile = ListTile(
        "Unavailable",
        disabled=True,
        on_click=lambda event: pytest.fail("disabled tile activated"),
    ).build()

    assert tile.accessibility_disabled is True
    assert tile.on_click is None


def test_progress_bar_validates_geometry_and_accessible_name():
    with pytest.raises(ValueError, match="height"):
        ProgressBar(height=0)
    with pytest.raises(ValueError, match="accessible name"):
        ProgressBar(label=" ")
    with pytest.raises(TypeError, match="finite numbers"):
        ProgressBar(maximum=float("inf"))


def test_progress_bar_set_value_rejects_non_finite_and_updates_semantics():
    bar = ProgressBar(value=25, minimum=0, maximum=50)
    node = bar.build()

    bar.set_value(40)
    assert node.accessibility_range_value == 40
    assert node.accessibility_value == "80%"

    with pytest.raises(ValueError, match="finite number"):
        bar.set_value(float("nan"))
    with pytest.raises(ValueError, match="finite number"):
        bar.set_value(True)


def test_accordion_header_uses_shared_focus_and_pointer_hierarchy():
    theme = NativeTheme()
    accordion = Accordion(
        items=(AccordionItem("Advanced settings", "Details"),),
        theme=theme,
    )
    header = accordion.build().children[0].children[0]

    assert header.focus_ring_color == theme.focus
    assert header.focus_ring_width == 2.0
    assert header.accessibility_actions == ("activate",)
    header.on_pointer_enter(None)
    assert header.background == theme.surface_container
    header.on_pointer_down(None)
    assert header.background == theme.surface_container_high
    header.on_pointer_leave(None)
    assert header.background == theme.surface_container_low


def test_data_table_row_states_preserve_selection_and_accessibility():
    theme = NativeTheme()
    changes = []
    table = DataTable(
        columns=("Name", "Status"),
        rows=(("Alpha", "Ready"), ("Beta", "Pending")),
        on_row_select=changes.append,
        theme=theme,
    )
    root = table.build()
    first, second = root.children[1:]

    assert first.focus_ring_color == theme.focus
    assert first.accessibility_actions == ("activate",)
    second.on_pointer_enter(None)
    assert second.background == theme.surface_container_low
    second.on_pointer_down(None)
    assert second.background == theme.surface_container
    second.on_click(None)
    assert table.selected_row == 1
    assert second.accessibility_selected is True
    assert second.background == theme.primary_soft
    assert changes == [1]
    second.on_pointer_leave(None)
    assert second.background == theme.primary_soft
    first.on_pointer_leave(None)
    assert first.background == theme.surface


def test_scroll_view_uses_layout_scroll_offsets_and_clamps_vertical_motion():
    from yuktara_ui.native.layout import LayoutEngine, LayoutNode, Rect, Size
    from yuktara_ui.native.widgets._keycodes import _KEY_DOWN

    view = ScrollView(LayoutNode.box(height=300, intrinsic_size=Size(100, 300)), height=100)
    node = view.build()
    LayoutEngine().layout(node, Rect(0, 0, 100, 100))

    assert node.max_scroll_y == 200
    assert view._on_key(SimpleNamespace(key=SimpleNamespace(keycode=_KEY_DOWN, mod=0))) is True
    assert node.scroll_y == 40
    view.scroll_by(1000)
    assert node.scroll_y == 200
    assert node.accessibility_orientation == "vertical"


def test_scroll_view_supports_horizontal_keyboard_scrolling():
    from yuktara_ui.native.layout import LayoutEngine, LayoutNode, Rect, Size
    from yuktara_ui.native.widgets._keycodes import _KEY_LEFT, _KEY_RIGHT

    view = ScrollView(
        LayoutNode.box(width=400, height=40, intrinsic_size=Size(400, 40)),
        width=120,
        height=60,
        axis="horizontal",
    )
    node = view.build()
    LayoutEngine().layout(node, Rect(0, 0, 120, 60))

    assert node.max_scroll_x == 280
    right = SimpleNamespace(key=SimpleNamespace(keycode=_KEY_RIGHT, mod=0))
    left = SimpleNamespace(key=SimpleNamespace(keycode=_KEY_LEFT, mod=0))
    assert view._on_key(right) is True
    assert node.scroll_x == 40
    assert view._on_key(left) is True
    assert node.scroll_x == 0
    assert node.accessibility_orientation == "horizontal"


@pytest.mark.parametrize("step", [0, -1, float("inf"), float("nan"), True])
def test_scroll_view_rejects_invalid_step(step):
    from yuktara_ui.native.layout import LayoutNode

    with pytest.raises((TypeError, ValueError)):
        ScrollView(LayoutNode.box(), step=step)


def test_content_components_validate_inputs():
    with pytest.raises(ValueError, match="size"):
        FloatingActionButton("Create", size="tiny")
    with pytest.raises(ValueError, match="variant"):
        Chip("Filter", variant="purple")
    with pytest.raises(TypeError, match="booleans"):
        ListTile("Title", selected="yes")
    with pytest.raises(TypeError, match="on_click"):
        Chip("Action", on_click="not callable")
    with pytest.raises(TypeError, match="show_divider"):
        ListTile("Title", show_divider="yes")
