"""Tests for the canonical yuktara.* public API namespace layout."""
from __future__ import annotations

from yuktara.theme import dp
import yuktara
import yuktara.app as app_ns
import yuktara.lifecycle as lifecycle_ns
import yuktara.navigation as navigation_ns
import yuktara.state as state_ns
import yuktara.theme as theme_ns


def test_top_level_exposes_canonical_submodules():
    for name in ("app", "ui", "state", "lifecycle", "navigation", "theme"):
        assert name in yuktara.__all__
        assert getattr(yuktara, name) is not None


def test_canonical_namespaces_match_legacy_exports():
    from yuktara.ui import lifecycle as legacy_lifecycle
    from yuktara.ui import window as legacy_window

    assert app_ns.App is app_ns.AppWindow
    assert app_ns.AppWindow is legacy_window.AppWindow
    assert app_ns.set_content is legacy_window.set_content
    assert state_ns.remember_state is legacy_lifecycle.remember_state
    assert state_ns.composable is legacy_lifecycle.composable
    assert lifecycle_ns.ViewModel is legacy_lifecycle.ViewModel
    assert hasattr(navigation_ns, "NavHost")
    assert hasattr(theme_ns, "NativeTheme")
    assert hasattr(theme_ns, "FontConfig")


def test_unknown_namespace_attribute_raises():
    for ns in (app_ns, state_ns, lifecycle_ns, navigation_ns, theme_ns):
        try:
            getattr(ns, "DoesNotExist")
        except AttributeError:
            pass
        else:
            raise AssertionError(f"{ns.__name__} should raise AttributeError")


def test_public_widget_aliases_and_modifier_contract():
    from inspect import signature

    import component
    from component.lazy import LazyColumn
    from components.lazy import LazyColumn as RetainedColumn
    from yuktara import ui
    from yuktara.ui import compose

    assert LazyColumn is RetainedColumn
    for name in compose.WIDGETS:
        widget = getattr(ui, name)
        assert widget is getattr(compose, name) is getattr(component, name)
        params = signature(widget).parameters
        assert "modifier" in params, name
        assert not {"width", "height"}.intersection(params), name


def test_multiline_input_uses_modifier_and_row_height():
    import pytest
    from yuktara.ui import Modifier, TextArea, TextFieldOptions

    node = TextArea("draft", rows=8, modifier=Modifier().width(dp(410)),
                    field_options=TextFieldOptions(max_length=100))
    assert node.width == 410
    assert node._editor_node.text_wrap
    assert node._input_node.height > 96
    with pytest.raises(ValueError, match="rows"):
        TextArea(rows=0)


def test_root_import_defers_canonical_namespaces():
    import subprocess
    import sys

    subprocess.run([sys.executable, "-c",
                    "import sys, yuktara; assert not any(m.startswith('yuktara.') for m in sys.modules)"],
                   check=True)


def test_namespace_exports_resolve_and_preserve_shared_identity():
    from yuktara import architecture, ui
    from yuktara.ui import lifecycle, window

    for namespace in (app_ns, architecture, lifecycle_ns, navigation_ns, state_ns, theme_ns, ui):
        for name in namespace.__all__:
            value = getattr(namespace, name)
            assert value is getattr(namespace, name)
            for legacy in (lifecycle, window):
                if name in legacy.__all__:
                    assert value is getattr(legacy, name), name
