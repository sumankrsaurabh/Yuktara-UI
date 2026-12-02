"""Tests for the focused public package modules."""

import pytest

import yuktara_ui
from yuktara_ui import LayoutRules, NativeTheme
from yuktara_ui.layout import Alignment, Insets, LayoutNode, Size
from yuktara_ui.widgets import Accordion, DataTable


def test_root_exports_design_rule_helpers():
    assert yuktara_ui.golden_split is not None
    assert yuktara_ui.golden_rect is not None
    assert yuktara_ui.LayoutRules is LayoutRules


def test_native_theme_has_validated_layout_rules():
    rules = LayoutRules(density="compact")
    assert NativeTheme(rules=rules).rules is rules
    with pytest.raises(TypeError, match="NativeTheme.rules"):
        NativeTheme(rules=None)


def test_modular_layout_and_widget_imports_resolve():
    assert LayoutNode is not None
    assert Insets is not None
    assert Alignment is not None
    assert Size is not None
    assert Accordion.__name__ == "Accordion"
    assert DataTable.__name__ == "DataTable"


def test_compose_object_api_builds_layout_nodes():
    from yuktara_ui import (
        ComposeBox,
        ComposeButton,
        ComposeColumn,
        ComposeRow,
        ComposeText,
        Composable,
        StatefulComposable,
        UI,
    )

    class Greeting(Composable):
        def render(self):
            count = self.state(0)
            return UI.Column(
                UI.Text(f"Count: {count.value}"),
                UI.Button(
                    "Increment",
                    on_click=lambda _event: count.update(lambda value: value + 1),
                ),
            )

    greeting = Greeting().build()
    assert greeting.kind == "column"
    assert len(greeting.children) == 2
    assert ComposeBox is not None
    assert ComposeButton is not None
    assert ComposeColumn is not None
    assert ComposeRow is not None
    assert ComposeText is not None
    assert Composable is not None
    assert StatefulComposable is Composable


def test_composable_state_survives_rebuilds():
    from yuktara_ui import Composable, UI

    class Counter(Composable):
        def render(self):
            self.count = self.state(0)
            return UI.Text(str(self.count.value))

    counter = Counter()
    counter.build()
    state = counter.count
    state.value = 1
    updated = counter.build()

    assert counter.count is state
    assert updated.text == "1"