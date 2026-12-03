from __future__ import annotations

from math import inf

import pytest

from yuktara_ui.design_rules import LayoutRules
from yuktara_ui.native import (
    BoxWithConstraints,
    Button,
    CompositionLocal,
    CompositionLocalProvider,
    Constraints,
    LayoutNode,
    LazyColumn,
    LocalRules,
    LocalTheme,
    NativeTheme,
    Surface,
    TextField,
)


def test_composition_local_nests_and_restores_values():
    local = CompositionLocal(lambda: "default")

    assert local.current == "default"
    with local.provides("outer"):
        assert local.current == "outer"
        with CompositionLocalProvider({local: "inner"}):
            assert local.current == "inner"
        assert local.current == "outer"
    assert local.current == "default"


def test_local_theme_and_rules_are_available_during_composition():
    theme = NativeTheme(rules=LayoutRules(grid_unit=7))
    rules = LayoutRules(grid_unit=9)
    with CompositionLocalProvider(LocalTheme.provides(theme), LocalRules.provides(rules)):
        assert LocalTheme.current is theme
        assert LocalRules.current is rules
    assert LocalTheme.current is not theme
    assert LocalRules.current is not rules


def test_builtin_components_inherit_the_provided_theme_by_default():
    theme = NativeTheme.dark()
    with LocalTheme.provides(theme):
        button = Button("Save")
        surface = Surface(variant="low")
        field = TextField()

    assert button.theme is theme
    assert button.build().background == theme.primary
    assert surface.theme is theme
    assert surface.build().background == theme.surface_container_low
    assert field.theme is theme
    assert field.build().background == theme.surface_container_lowest


def test_lazy_column_composes_only_window_and_keeps_locals_for_scroll_recomposition():
    rules = LayoutRules(grid_unit=5)
    composed: list[int] = []

    def item(index: int) -> LayoutNode:
        assert LocalRules.current is rules
        composed.append(index)
        return LayoutNode("text", text=str(index))

    lazy = LazyColumn(
        count=100,
        item_content=item,
        item_height=10,
        height=20,
        spacing=0,
        overscan=1,
    )
    with LocalRules.provides(rules):
        viewport = lazy.build()

    assert composed == [0, 1, 2, 3, 4]
    lazy.scroll_to(50)
    assert composed[-5:] == [4, 5, 6, 7, 8]
    assert viewport.children[1].text == "4"
    assert viewport.text_scroll_y == 50


def test_lazy_column_spacing_is_included_once_in_virtual_content_extent():
    composed = []
    lazy = LazyColumn(
        count=100,
        item_content=lambda index: composed.append(index) or LayoutNode("text", text=str(index)),
        item_height=10,
        height=20,
        spacing=5,
        overscan=0,
    )
    viewport = lazy.build()

    # 100 ten-point items plus 99 five-point gaps.
    expected_extent = 100 * 10 + 99 * 5
    assert viewport.children[-1].height == expected_extent - 2 * 10 - 2 * 5

    lazy.scroll_to(10_000)
    assert lazy.scroll_offset == expected_extent - 20
    assert [node.text for node in viewport.children if node.text is not None] == ["98", "99"]
    assert viewport.children[0].height == 98 * 15 - 5


def test_lazy_column_empty_and_validation_edges():
    lazy = LazyColumn(count=0, item_content=lambda _index: None)
    assert lazy.build().children == []
    with pytest.raises(ValueError):
        LazyColumn(count=-1, item_content=lambda _index: None)
    with pytest.raises(ValueError):
        LazyColumn(count=1, item_content=lambda _index: None, overscan=-1)


def test_lazy_row_virtualizes_visible_items_and_scrolls_horizontally():
    from yuktara_ui.native import LazyRow

    composed = []
    lazy = LazyRow(
        count=100,
        item_content=lambda index: composed.append(index) or LayoutNode("box"),
        item_width=20,
        width=40,
        height=30,
        spacing=0,
        overscan=0,
    )
    viewport = lazy.build()

    assert composed == [0, 1, 2]
    lazy.scroll_to(60)

    assert composed[-3:] == [3, 4, 5]
    assert viewport.scroll_x == 60
    assert viewport.scroll_axis == "horizontal"


def test_lazy_column_uses_captured_local_spacing_after_provider_exits():
    rules = LayoutRules(grid_unit=10)
    composed: list[int] = []
    lazy = LazyColumn(
        count=20,
        item_content=lambda index: composed.append(index) or LayoutNode("text"),
        item_height=10,
        height=10,
        overscan=0,
    )

    with LocalRules.provides(rules):
        lazy.build()
    lazy.scroll_to(100)

    assert composed[-1] == 5
    assert lazy.scroll_offset == 100


def test_box_with_constraints_recomposes_on_resize_in_captured_scope():
    theme = NativeTheme()
    seen: list[tuple[float, float]] = []

    def content(constraints: Constraints) -> LayoutNode:
        assert LocalTheme.current is theme
        seen.append((constraints.max_width, constraints.max_height))
        return LayoutNode.box(width=constraints.max_width if constraints.max_width != inf else 1)

    box = BoxWithConstraints(content)
    with LocalTheme.provides(theme):
        node = box.build()

    assert seen == [(inf, inf)]
    node.on_viewport_resize(320, 240)
    assert seen[-1] == (320, 240)
    assert box.constraints == Constraints(max_width=320, max_height=240)
    assert box._viewport.children[0].width == 320


def test_box_with_constraints_rejects_non_callable_content():
    with pytest.raises(TypeError):
        BoxWithConstraints(None)