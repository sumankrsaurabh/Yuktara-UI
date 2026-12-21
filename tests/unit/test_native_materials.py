import ctypes
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from compose.application import DesktopApp, TitleBar, run_app
from integrations.materials import CocoaTitleBar, windows_material


@pytest.mark.parametrize("platform, native, frosted", [
    ("win32", TitleBar.MICA, TitleBar.ACRYLIC),
    ("darwin", TitleBar.LIQUID_GLASS, TitleBar.VIBRANCY),
    ("linux", TitleBar.AUTO, TitleBar.AUTO),
    ("emscripten", TitleBar.AUTO, TitleBar.AUTO),
])
def test_portable_title_bar_presets(platform, native, frosted):
    assert TitleBar.NATIVE.resolve(platform) is native
    assert TitleBar.FROSTED.resolve(platform) is frosted
    for mode in TitleBar:
        if mode not in TitleBar.options(platform):
            assert mode.resolve(platform) is TitleBar.AUTO
        else:
            assert mode.resolve(platform) in TitleBar.options(platform)


def test_launch_helper_accepts_preset_and_string(monkeypatch):
    launched = []
    monkeypatch.setattr(DesktopApp, "run", lambda app, screen: launched.append(app.title_bar_mode))
    run_app(lambda: None, title_bar_mode=TitleBar.NATIVE)
    run_app(lambda: None, title_bar_mode="mica")
    assert launched == [TitleBar.NATIVE, "mica"]
    with pytest.raises(ValueError):
        DesktopApp(title_bar_mode="typo")


@pytest.mark.parametrize("platform, expected", [
    ("win32", TitleBar.MICA_ALT), ("darwin", TitleBar.VIBRANCY), ("linux", TitleBar.AUTO),
])
def test_per_platform_choice(monkeypatch, platform, expected):
    monkeypatch.setattr(sys, "platform", platform)
    assert TitleBar.for_platform(windows="mica_alt", macos=TitleBar.VIBRANCY) is expected
    with pytest.raises(ValueError, match="Windows"):
        TitleBar.for_platform(windows=TitleBar.LIQUID_GLASS)
    with pytest.raises(ValueError, match="macOS"):
        TitleBar.for_platform(macos=TitleBar.MICA)


@pytest.mark.parametrize("mode, expected", [
    ("auto", 0), ("none", 1), ("mica", 2), ("acrylic", 3), ("mica_alt", 4), ("transparent", 0),
])
def test_windows_material_attributes(mode, expected):
    attrs = {}

    def set_attribute(hwnd, key, data, size):
        assert hwnd == 42 and size == 4
        attrs[key] = ctypes.cast(data, ctypes.POINTER(ctypes.c_uint32)).contents.value
        return 0

    assert windows_material(42, mode, True, set_attribute) == mode
    assert attrs == {20: 1, 35: 0xFFFFFFFE if mode == "transparent" else 0xFFFFFFFF, 38: expected}
    assert windows_material(42, mode, False, lambda *_: -1) == "auto"


@pytest.mark.parametrize("glass, reduce, result", [
    (True, False, "liquid_glass"), (False, False, "vibrancy"), (True, True, "auto"),
])
def test_mac_accessory_fallback_and_cleanup(monkeypatch, glass, reduce, result):
    kit, window, objc = Mock(), Mock(), Mock()
    objc.objc_object.return_value = window
    monkeypatch.setitem(sys.modules, "AppKit", kit)
    monkeypatch.setitem(sys.modules, "objc", objc)
    kit.NSWorkspace.sharedWorkspace().accessibilityDisplayShouldReduceTransparency.return_value = reduce
    label = kit.NSTextField.labelWithString_.return_value
    label.intrinsicContentSize.return_value = SimpleNamespace(width=120)
    if not glass:
        kit.NSGlassEffectView = None
    title = CocoaTitleBar(42)
    assert title.apply(DesktopApp(title_bar_mode="liquid_glass").title_bar_mode, True) == result
    if reduce:
        window.addTitlebarAccessoryViewController_.assert_not_called()
        return
    if glass:
        kit.NSGlassEffectView.alloc().initWithFrame_.return_value.setContentView_.assert_called_once()
    else:
        kit.NSVisualEffectView.alloc().initWithFrame_.return_value.addSubview_.assert_called_once()
    window.addTitlebarAccessoryViewController_.assert_called_once_with(title.accessory)
    window.titlebarAccessoryViewControllers.return_value = [object(), title.accessory]
    title.apply("auto", None)
    window.removeTitlebarAccessoryViewControllerAtIndex_.assert_called_once_with(1)
    window.setTitleVisibility_.assert_called_with(window.titleVisibility())
    assert title.accessory is None
