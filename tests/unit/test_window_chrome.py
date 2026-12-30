import ctypes
from unittest.mock import Mock

import pytest

from compose.application import run_app
from compose.composition_local import LocalWindow
from compose.runtime import DesktopApp
from components.surfaces import AppBar
from integrations.materials import apply_windows_corner_preference
from integrations.events import EventType, InputEvent, PointerEvent
from integrations.sdl3 import (
    SDL3Window,
    SDL_HITTEST_NORMAL,
    SDL_HITTEST_RESIZE_BOTTOMRIGHT,
    SDL_HITTEST_RESIZE_LEFT,
    SDL_HITTEST_RESIZE_TOP,
    SDL_HITTEST_RESIZE_TOPLEFT,
    _window_resize_hit_test,
)


from examples.borderless_design import _window_controls
from compose.composition_local import LocalTheme


def test_app_bar_can_initiate_native_drag_when_configured():
    window = Mock()
    with LocalWindow.provides(window):
        bar = AppBar("Workspace", draggable=True).build()

    bar.on_pointer_down(None)

    window.start_window_drag.assert_called_once_with()


def test_app_bar_drag_is_opt_in():
    with LocalWindow.provides(Mock()):
        bar = AppBar("Workspace").build()

    assert bar.on_pointer_down is None


def test_app_bar_does_not_start_native_drag_for_touch_input():
    window = Mock()
    with LocalWindow.provides(window):
        bar = AppBar("Workspace", draggable=True).build()

    event = InputEvent(
        EventType.POINTER_DOWN,
        pointer=PointerEvent(10, 10, button=1, source="touch"),
    )
    bar.on_pointer_down(event)

    window.start_window_drag.assert_not_called()


def test_mac_window_controls_use_components_and_invoke_window_actions():
    window = Mock()
    controls = _window_controls(window, "darwin")

    assert [button.accessibility_label for button in controls.children] == ["Close", "Minimize", "Zoom"]
    for button in controls.children:
        button.on_click()

    window.request_close.assert_called_once_with()
    window.minimize.assert_called_once_with()
    window.toggle_maximize.assert_called_once_with()


def test_mac_window_control_icons_are_always_painted_by_icon_components():
    controls = _window_controls(Mock(), "darwin")
    nodes = controls.children

    assert all(callable(node.paint_callback) for node in nodes)


@pytest.mark.parametrize(
    ("platform", "labels", "variants"),
    [
        ("darwin", ["Close", "Minimize", "Zoom"], ["filled", "tonal", "filled"]),
        ("win32", ["Minimize", "Maximize", "Close"], ["standard", "standard", "standard"]),
        ("linux", ["Minimize", "Maximize", "Close"], ["tonal", "tonal", "tonal"]),
    ],
)
def test_window_controls_use_platform_specific_styles(platform, labels, variants):
    window = Mock()
    controls = _window_controls(window, platform)

    assert [button.accessibility_label for button in controls.children] == labels
    theme = LocalTheme.current
    backgrounds = {"standard": None, "tonal": theme.primary_soft, "filled": theme.primary}
    expected = [backgrounds[style] for style in variants]
    if platform == "darwin":
        expected[0] = theme.danger
    assert [button.background for button in controls.children] == expected
    for button in controls.children:
        button.on_click()

    window.request_close.assert_called_once_with()
    window.minimize.assert_called_once_with()
    window.toggle_maximize.assert_called_once_with()


def test_windows_close_control_uses_accessible_destructive_icon_component():
    close = _window_controls(Mock(), "win32").children[-1]
    node = close
    assert node.text_color == LocalTheme.current.danger
    assert node.accessibility_role == "button"
    assert node.accessibility_label == "Close"
    assert callable(node.paint_callback)


def test_borderless_resize_hit_testing_maps_edges_and_corners():
    edge = 8

    assert _window_resize_hit_test(1, 1, 100, 80, edge) == SDL_HITTEST_RESIZE_TOPLEFT
    assert _window_resize_hit_test(50, 1, 100, 80, edge) == SDL_HITTEST_RESIZE_TOP
    assert _window_resize_hit_test(1, 40, 100, 80, edge) == SDL_HITTEST_RESIZE_LEFT
    assert _window_resize_hit_test(99, 79, 100, 80, edge) == SDL_HITTEST_RESIZE_BOTTOMRIGHT
    assert _window_resize_hit_test(50, 40, 100, 80, edge) == SDL_HITTEST_NORMAL


def test_window_corner_radius_maps_to_windows_native_corner_preference():
    attributes = {}

    def set_attribute(hwnd, attribute, data, size):
        assert hwnd == 42
        assert attribute == 33
        assert size == ctypes.sizeof(ctypes.c_uint32)
        attributes[attribute] = ctypes.cast(
            data, ctypes.POINTER(ctypes.c_uint32)
        ).contents.value
        return 0

    assert apply_windows_corner_preference(42, 12, set_attribute)
    assert attributes == {33: 2}
    assert apply_windows_corner_preference(42, 0, set_attribute)
    assert attributes == {33: 1}


def test_desktop_app_exposes_resize_constraints_and_window_corner_radius():
    app = DesktopApp(
        resizable=False,
        min_width=0,
        min_height=0,
        window_corner_radius=12,
    )

    assert not app.resizable
    assert (app.min_width, app.min_height) == (0, 0)
    assert app.window_corner_radius == 12


@pytest.mark.parametrize("value", [-1, float("inf"), True, "12"])
def test_window_corner_radius_rejects_invalid_values(value):
    with pytest.raises((TypeError, ValueError)):
        SDL3Window(window_corner_radius=value)


def test_run_app_forwards_custom_window_chrome_options(monkeypatch):
    launched = []

    def run(app, _screen):
        launched.append(app)

    monkeypatch.setattr(DesktopApp, "run", run)
    run_app(
        lambda: None,
        borderless=True,
        resizable=True,
        min_width=480,
        min_height=300,
        window_corner_radius=16,
    )

    app, = launched
    assert app.borderless and app.resizable
    assert (app.min_width, app.min_height) == (480, 300)
    assert app.window_corner_radius == 16
