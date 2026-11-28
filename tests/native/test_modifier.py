from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from yuktara_ui.native import Insets, LayoutNode, Modifier, NativeTheme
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