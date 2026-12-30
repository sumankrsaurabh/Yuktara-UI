import pytest
from unittest.mock import Mock

import yuktara.ui as ui
from compose.composition_local import LocalTheme, LocalWindow
from compose.runtime import DesktopApp
from compose.state import composable, flush_recompositions
from core.theme import NativeTheme
from yuktara.ui.lifecycle import LifecycleOwner, ViewModel, remember_state
from yuktara.ui.material3 import Card, Dropdown, SegmentedButton, TextField
from yuktara.ui.window import AppWindow, set_content


def test_core_and_material3_namespaces_export_the_expected_components():
    assert {"Button", "Text", "Row", "Column", "Box", "Spacer"} <= set(ui.__all__)
    assert all(callable(value) for value in (Card, Dropdown, SegmentedButton, TextField))
    assert callable(SegmentedButton)
    assert {"Alignment", "Arrangement"} <= set(ui.__all__)
    assert not any(hasattr(ui, name) for name in ("LayoutNode", "MainAxisAlignment", "Rect", "Constraints"))


def test_lifecycle_namespace_remembers_mutable_state():
    values = []

    @composable
    def screen():
        state = remember_state(4)
        values.append(state)
        return ui.Text(str(state.value))

    root = screen()
    scope = root._recompose_scope
    remembered = values[0]
    remembered.value = 5
    flush_recompositions()

    assert isinstance(values[0].value, int)
    assert values[0].value == 5
    assert values[1] is remembered
    assert scope._node.text == "5"
    assert LifecycleOwner.__name__ == "LifecycleOwner"
    assert ViewModel.__name__ == "ViewModel"


def test_app_window_binds_a_component_as_content_and_runs_it(monkeypatch):
    presented = []

    def run(_window, root_builder, **_kwargs):
        presented.append(root_builder())

    monkeypatch.setattr(DesktopApp, "run", run)
    window = AppWindow(title="Test")
    set_content(window, ui.Text("Ready"))
    window.run()

    assert presented[0].text == "Ready"


def test_app_window_requires_content_and_rejects_noncomponents():
    with pytest.raises(RuntimeError, match="set_content"):
        AppWindow().run()
    with pytest.raises(TypeError, match="UI component"):
        set_content(AppWindow(), object())
    with pytest.raises(TypeError, match="AppWindow"):
        set_content(object(), ui.Text("Not a window"))


def test_borderless_example_builds():
    from examples.borderless_design import screen as borderless_screen
    theme = NativeTheme.light()
    with LocalTheme.provides(theme), LocalWindow.provides(Mock()):
        borderless = borderless_screen()
    assert borderless.kind == "column"


def test_weather_example_builds():
    from examples.weather_app import build_weather_app

    weather = build_weather_app(NativeTheme.light())
    assert weather.kind == "box"
