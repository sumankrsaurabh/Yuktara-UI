from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import components as ui
from components import _studio as studio
pytest.importorskip("examples.component_gallery")
from examples.component_gallery import ComponentGallery
from layout import LayoutEngine, Rect


def walk(root):
    yield root
    for child in root.children:
        yield from walk(child)


def test_public_registry_is_complete_and_disjoint():
    names = [n for _, group in studio.CATEGORIES for n in group]
    registered = [n for group in studio.REGISTRIES.values() for n in group]
    assert len(studio.CATEGORIES) == 13
    assert sorted(names) == sorted(registered) == sorted(set(ui.__all__) | set(studio.public.WIDGETS))
    assert set(studio.ADAPTERS) == set(names)
    assert studio.WIDGETS <= studio.RECIPES.keys()
    assert "Button" in studio.search("enabled")
    assert "Spreadsheet" in studio.search("visible_columns")


def test_public_examples_and_previews():
    engine = LayoutEngine()
    hosts = dict(window=Mock(), services=Mock(), device_service=Mock(), player=Mock(),
                 draw_frame=Mock(), camera_view="Camera", map_service=Mock(), web_service=Mock())
    hosts["map_service"].map_view.return_value = "Map"
    hosts["web_service"].web_view.return_value = "Browser"
    for name, adapter in studio.ADAPTERS.items():
        namespace = {}
        source = adapter.example()
        try:
            exec(compile(source, name, "exec"), namespace)
            if adapter.hosts:
                result = namespace["preview"](*(hosts[k] for k in adapter.hosts))
            else:
                result = namespace["result"]
            if name in studio.WIDGETS:
                assert isinstance(result, ui.LayoutNode), name
            for theme in (ui.NativeTheme.light(), ui.NativeTheme.dark()):
                node = adapter.build(theme, hosts=hosts)
                engine.layout(node, Rect(0, 0, 460, 280))
        except RuntimeError as exc:
            if name not in ("Barcode", "QRCode") or not isinstance(exc.__cause__, ImportError):
                raise
            assert "codes" in str(exc)
        assert studio.metadata(name).description


def test_errors_are_visible_and_a_fresh_preview_recovers():
    node, error = studio.preview("Button", ui.NativeTheme(), {"content": ui.Text("")})
    assert error and node.text == error
    assert studio.preview("Button", ui.NativeTheme())[1] is None
    assert studio.preview("MapView", ui.NativeTheme())[1]


@pytest.mark.parametrize("width,inspector", [(1280, True), (960, False), (480, False)])
def test_responsive_inspector_and_live_edit(width, inspector):
    gallery = ComponentGallery()
    gallery.show("Button")
    root = gallery.build()
    LayoutEngine().layout(root, Rect(0, 0, width, 800))
    assert any(n.accessibility_label == "Property inspector" for n in walk(root)) == inspector
    if inspector:
        stage = next(n for n in walk(root) if n.kind == "column" and n.accessibility_label == "Live preview")
        switch = next(n for n in walk(root) if n.accessibility_role == "switch"
                      and n.accessibility_label == "enabled")
        switch.on_click(None)
        assert stage.children[0].accessibility_disabled
        assert "enabled=False" in studio.ADAPTERS["Button"].example(gallery.edits["Button"])
    assert gallery._shortcut(SimpleNamespace(key=SimpleNamespace(keycode=1073741903, modifiers=192)))
    assert gallery.location.value.detail == "Switch"


def test_startup_builds_only_current_page(monkeypatch):
    calls = []
    original = studio.Adapter.build
    def record(self, *args, **kwargs):
        calls.append(self.name)
        return original(self, *args, **kwargs)
    monkeypatch.setattr(studio.Adapter, "build", record)
    gallery = ComponentGallery()
    gallery.build()
    assert 0 < len(calls) < len(studio.WIDGETS)
    assert len(calls) == len(set(calls))
