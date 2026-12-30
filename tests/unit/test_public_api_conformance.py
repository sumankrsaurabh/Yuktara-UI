"""Conformance suite for the canonical yuktara.ui public API surface."""
from __future__ import annotations
from components import Text

import pytest

import yuktara.ui as ui
import yuktara.ui.lifecycle as lifecycle
import yuktara.ui.window as window
from layout import LayoutEngine, LayoutNode, Rect


def test_yuktara_ui_exports_canonical_widgets_and_helpers():
    expected = {
        "Box",
        "Button",
        "Canvas",
        "Column",
        "Icon",
        "Image",
        "Modifier",
        "NativeTheme",
        "Row",
        "Spacer",
        "Surface",
        "SystemThemeObserver",
        "Text",
        "detect_system_dark",
    }
    assert expected.issubset(set(ui.__all__))
    for name in expected:
        assert getattr(ui, name) is not None


def test_yuktara_ui_lifecycle_exports_state_and_transaction_apis():
    expected = {
        "DerivedState",
        "LifecycleOwner",
        "State",
        "ViewModel",
        "composable",
        "derived_state_of",
        "disposable_effect",
        "flush_recompositions",
        "launched_effect",
        "mutable_state_of",
        "remember",
        "remember_state",
        "remember_updated_state",
        "side_effect",
        "snapshot_transaction",
    }
    assert expected.issubset(set(lifecycle.__all__))
    for name in expected:
        assert getattr(lifecycle, name) is not None


def test_yuktara_ui_window_exports_expected_surface():
    assert {"AppWindow", "detect_system_dark", "set_content"} == set(
        window.__all__
    )


@pytest.mark.parametrize(
    "factory",
    [
        lambda: ui.Box(),
        lambda: ui.Button(lambda: None, "Click"),
        lambda: ui.Column(content=(ui.Text("Title"),)),
        lambda: ui.Row(content=(ui.Spacer(),)),
        lambda: ui.Spacer(),
        lambda: ui.Surface(),
        lambda: ui.Text("Hello"),
    ],
)
def test_core_widgets_build_and_layout_cleanly(factory):
    widget = factory()
    node = widget.build() if hasattr(widget, "build") else widget
    assert isinstance(node, LayoutNode)
    LayoutEngine().layout(node, Rect(0, 0, 200, 60))
    assert node.bounds.width >= 0 and node.bounds.height >= 0
