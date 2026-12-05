from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from yuktara_ui.native import Insets, LayoutEngine, LayoutNode, Modifier, NativeTheme, Rect, Size
from yuktara_ui.design_rules import LayoutRules


def test_modifier_is_immutable_and_preserves_outer_to_inner_order():
    base = LayoutNode("text", text="Hello")
    original = Modifier()
    modifier = original.padding(16).background(0xFFFF0000)

    assert original._steps == ()
    with pytest.raises(FrozenInstanceError):
        modifier._steps = ()

    result = modifier.apply(base)

    assert result.background == 0xFFFF0000
    assert result.padding == Insets.all(16)
    assert result.children == [base]

    reversed_result = Modifier().background(0xFFFF0000).padding(16).apply(LayoutNode("text"))
    assert reversed_result.background is None
    assert reversed_result.padding == Insets.all(16)
    assert reversed_result.children[0].background == 0xFFFF0000


def test_modifier_applies_sizing_spacing_and_semantics():
    theme = NativeTheme(rules=LayoutRules(grid_unit=5, density="regular"))
    node = LayoutNode("box")
    modifier = (
        Modifier()
        .size(120, 40)
        .fill_max_width(2)
        .spacing_units(3)
        .semantics(role="group", label="Toolbar", hint="Actions", test_tag="toolbar")
    )

    result = modifier.apply(node, theme)

    assert result.width is None
    assert result.padding == Insets.all(15)
    assert result.children[0].width == 120
    assert result.children[0].height == 40
    assert result.children[0].weight == 2
    assert result.accessibility_role == "group"
    assert result.accessibility_label == "Toolbar"
    assert result.accessibility_hint == "Actions"
    assert result.key == "toolbar"


def test_clickable_sets_enabled_callback_and_disabled_semantics():
    callback = lambda: None
    node = LayoutNode("box")

    enabled = Modifier().clickable(callback, label="Save").apply(node)
    assert enabled.on_click is callback
    assert enabled.accessibility_role == "button"
    assert enabled.accessibility_label == "Save"
    assert enabled.accessibility_disabled is False

    disabled = Modifier().clickable(callback, enabled=False, role="link").apply(LayoutNode("box"))
    assert disabled.on_click is None
    assert disabled.accessibility_role == "link"
    assert disabled.accessibility_disabled is True

def test_fill_max_width_defaults_to_parent_percentage_and_keeps_legacy_weight():
    fluid = Modifier().fill_max_width().apply(LayoutNode("box"))
    assert fluid.width == "100%"
    assert fluid.weight == 0

    legacy = Modifier().fill_max_width(2).apply(LayoutNode("box"))
    assert legacy.width is None
    assert legacy.weight == 2


def test_percentage_sizing_resolves_against_parent_content_box():
    child = Modifier().width("50%").min_width(72).max_width(120).apply(
        LayoutNode("box", intrinsic_size=Size(20, 10))
    )
    root = LayoutNode.row(child)
    LayoutEngine().layout(root, Rect(0, 0, 200, 40))
    assert child.bounds.width == 100


def test_padding_supports_independent_edges_and_nested_layers():
    node = LayoutNode("box")
    result = Modifier().padding(top=4, right=8, bottom=12, left=16).padding(
        horizontal=2, vertical=3
    ).apply(node)

    assert result.padding == Insets.symmetric(horizontal=2, vertical=3)
    assert result.children[0].padding == Insets(4, 8, 12, 16)
    assert result.children[0].children == [node]


def test_fill_max_size_and_explicit_weight_are_separate_apis():
    filled = Modifier().fill_max_size().apply(LayoutNode("box"))
    assert filled.width == "100%"
    assert filled.height == "100%"
    assert filled.weight == 0

    weighted = Modifier().weight(2, basis="25%").apply(LayoutNode("box"))
    assert weighted.weight == 2
    assert weighted.flex_basis == "25%"


@pytest.mark.parametrize(
    ("available", "expected"),
    [(320, 160), (600, 300), (1024, 512), (1440, 720)],
)
def test_percentage_width_tracks_parent_across_window_sizes(available, expected):
    child = Modifier().width("50%").apply(LayoutNode("box", intrinsic_size=Size(24, 12)))
    root = LayoutNode.column(child)
    LayoutEngine().layout(root, Rect(0, 0, available, 240))
    assert child.bounds.width == expected


def test_percentage_fill_respects_parent_padding_and_max_width():
    child = Modifier().fill_max_width().max_width(480).apply(LayoutNode("box"))
    parent = LayoutNode.column(child, padding=Insets.symmetric(horizontal=24))
    LayoutEngine().layout(parent, Rect(0, 0, 1200, 300))
    assert child.bounds.width == 480
    assert child.bounds.x == 24


def test_layered_padding_composes_without_mutating_original_child():
    original = LayoutNode("box", intrinsic_size=Size(40, 20))
    result = Modifier().padding(16).padding(horizontal=8, vertical=4).apply(original)
    engine = LayoutEngine()
    engine.layout(result, Rect(0, 0, 240, 160))

    # The root is assigned the viewport; each padding layer then insets
    # the next layer without mutating the original child.
    assert result.bounds == Rect(0, 0, 240, 160)
    assert result.children[0].bounds == Rect(8, 4, 224, 152)
    assert result.children[0].children[0].bounds == Rect(24, 20, 192, 120)
