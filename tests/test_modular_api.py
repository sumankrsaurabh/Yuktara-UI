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