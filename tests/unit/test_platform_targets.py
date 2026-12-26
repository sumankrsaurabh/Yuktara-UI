from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
from unittest.mock import Mock

import pytest

from dependencies import manager
from compose.application import DesktopApp, WebFrame, WebStyle, run_app
from dependencies.targets import bundle
pytest.importorskip("examples.component_gallery")
from examples.component_gallery import GALLERY_PAGES, build_component_gallery
from integrations.browser import BrowserHost
from integrations.services import PlatformServices
from integrations.dispatcher import InputDispatcher
from layout import LayoutEngine, Rect
from rendering.canvas import css_color


def test_web_style_configuration(monkeypatch):
    style = WebStyle(frame=WebFrame.GLASS, scheme="dark", toolbar=True, css=":root { --radius: 8px }")
    launched = []
    monkeypatch.setattr(DesktopApp, "run", lambda app, screen: launched.append(app.web_style))
    run_app(lambda: None, web_style=style)
    assert launched == [style]
    assert DesktopApp().web_style.frame is WebFrame.FULL
    with pytest.raises(ValueError):
        WebStyle(frame="unknown")
    with pytest.raises(ValueError):
        WebStyle(scheme="unknown")
    services = PlatformServices()
    assert not services.set_web_style(style)
    assert not services.supports_css("display", "grid")
    assert not services.matches_media("(prefers-color-scheme: dark)")
    services.browser = Mock()
    document = services.browser.document
    nodes = {key: Mock() for key in ("web-toolbar", "web-title", "app-css")}
    document.getElementById.side_effect = nodes.__getitem__
    assert services.set_web_style(style)
    document.documentElement.setAttribute.assert_any_call("data-frame", "glass")
    assert nodes["app-css"].textContent == style.css
    assert not nodes["web-toolbar"].hidden
    services.set_web_style(WebStyle())
    assert nodes["app-css"].textContent == "" and nodes["web-toolbar"].hidden


def test_desktop_platform_actions():
    window = Mock()
    window.system_theme.return_value = "dark"
    services = PlatformServices(window)
    assert services.system_theme == "dark"
    results = []
    services.copy_text("Python", results.append)
    window.set_clipboard_text.assert_called_once_with("Python")
    services.toggle_fullscreen(results.append)
    window.toggle_fullscreen.assert_called_once_with()
    services.save_text("notes.txt", "draft", results.append)
    window.show_save_file_dialog.call_args.args[0]((), -1)
    assert results == [None, None, "Save cancelled."]
    window.set_clipboard_text.side_effect = RuntimeError("Access denied")
    services.copy_text("draft", results.append)
    assert results[-1] == "Access denied"
    with pytest.raises(ValueError):
        services.save_text("../notes.txt", "draft", results.append)


def test_cached_sdl_is_available_offline(monkeypatch):
    monkeypatch.setattr(manager, "available_sdl3_runtime", lambda: "cached-library")
    monkeypatch.setattr(manager, "auto_install_enabled", lambda: False)
    assert manager.ensure_sdl3_runtime() == "cached-library"


def test_web_bundle_contains_only_entry_framework_and_assets():
    entry = Path(__file__).resolve().parents[2] / "examples/portable.py"
    output = BytesIO()
    bundle(entry, output)
    with ZipFile(output) as archive:
        assert archive.read("main.py") == entry.read_bytes()
        assert not any(name.endswith("component_gallery.py") for name in archive.namelist())
        assert "integrations/browser.py" in archive.namelist()
        assert "assets/logos/company-logo.svg" in archive.namelist()
        assert not any(Path(name).is_absolute() for name in archive.namelist())


@pytest.mark.parametrize("page", GALLERY_PAGES)
def test_gallery_pages_layout(page):
    root = build_component_gallery(initial_page=page)
    LayoutEngine().layout(root, Rect(0, 0, 1320, 850))
    pending = [root]
    regions = []
    while pending:
        node = pending.pop()
        if node.kind == "scroll" and node.accessibility_role == "region" and node.accessibility_label == page:
            regions.append(node)
        pending.extend(node.children)
    assert len(regions) == 1
    assert regions[0].content_size.height > 0


def test_browser_coordinates_and_color():
    class Runtime:
        width = 800
        height = 400
        dispatcher = InputDispatcher(build_component_gallery())

        def dispatch(self, event):
            self.pointer = event.pointer

    runtime = Runtime()
    browser = BrowserHost(runtime)
    for source, expected in (("touch", (.25, .25)), ("mouse", (200, 100))):
        browser.pointer("POINTER_DOWN", source, 1, 200, 100, 1, 1, 1, 0, 0, 0)
        assert (runtime.pointer.x, runtime.pointer.y) == expected
    assert css_color(0x80112233) == "#11223380"
