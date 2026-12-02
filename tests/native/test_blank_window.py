from types import SimpleNamespace

import pytest

from examples.blank_window import App
from yuktara_ui import (
    Alignment,
    Box,
    LocalTheme,
    NativeTheme,
    Text,
    flush_recompositions,
    run_app,
)
from yuktara_ui.native.layout import LayoutEngine, Rect
from yuktara_ui.native import application


def test_default_window_size_scales_to_monitor_ratio_and_caps_height(monkeypatch):
    monkeypatch.setattr(
        "yuktara_ui.native.application._primary_display_size",
        lambda: (1920, 1080),
    )
    assert application._default_window_size() == (1067, 600)

    monkeypatch.setattr(
        "yuktara_ui.native.application._primary_display_size",
        lambda: (1366, 768),
    )
    width, height = application._default_window_size()
    assert height == round(768 * 0.6)
    assert width / height == pytest.approx(1366 / 768, abs=0.002)


def test_default_window_size_uses_sixteen_nine_fallback(monkeypatch):
    monkeypatch.setattr(
        "yuktara_ui.native.application._primary_display_size", lambda: None
    )
    assert application._default_window_size() == (1067, 600)


def test_text_composable_builds_a_heading_node():
    root = App()

    LayoutEngine().layout(root, Rect(0, 0, 800, 600))
    nodes = []
    pending = [root]
    while pending:
        node = pending.pop()
        nodes.append(node)
        pending.extend(node.children)
    assert any(node.text == "Yuktara UI" for node in nodes)
    assert any(node.accessibility_role == "heading" for node in nodes)


def test_blank_window_gallery_covers_the_main_component_families():
    root = App()
    nodes = []
    pending = [root]
    while pending:
        node = pending.pop()
        nodes.append(node)
        pending.extend(node.children)

    labels = {node.accessibility_label for node in nodes if node.accessibility_label}
    text_labels = {node.text for node in nodes if node.text is not None}
    assert {
        "Actions",
        "Text and forms",
        "Selection",
        "Content and surfaces",
        "Navigation",
        "Feedback and progress",
        "Data and disclosure",
        "Date and time",
        "Forms and groups",
        "Menus and overlays",
        "Sheet surface",
    } <= text_labels
    assert "Create" in text_labels
    assert "Email address" in labels
    assert "Volume" in labels
    assert "Avery Johnson" in labels
    assert "Illustrated landscape at sunset" in labels
    assert "Overview" in text_labels
    assert "Upload progress" in labels
    assert "Table" in labels
    assert "Date and time" in text_labels
    assert "Choose a file" in labels
    assert "Price range" in labels
    assert "Delete this project?" in labels
    assert any(node.kind == "scroll" for node in nodes)
    file_picker = next(node for node in nodes if node.accessibility_label == "Choose a file")
    file_picker.on_click(None)
    assert file_picker.accessibility_value == "example.pdf"


@pytest.mark.parametrize("width,height", [(820, 461), (1067, 600), (1366, 768)])
def test_gallery_fits_desktop_windows(width, height):
    root = App()
    LayoutEngine().layout(root, Rect(0, 0, width, height))
    nodes = []
    pending = [root]
    while pending:
        node = pending.pop()
        nodes.append(node)
        pending.extend(node.children)

    viewport = next(node for node in nodes if node.kind == "scroll")
    assert root.bounds.width == width
    assert root.bounds.height == height
    assert viewport.bounds.width == pytest.approx(width - 48)
    assert viewport.bounds.height > 0
    assert viewport.bounds.x == 24
    assert viewport.bounds.right <= width
    assert viewport.bounds.bottom <= height - 24


def test_gallery_search_category_and_appearance_controls_are_live():
    root = App()

    def collect_nodes(start):
        nodes = []
        pending = [start]
        while pending:
            node = pending.pop()
            nodes.append(node)
            pending.extend(node.children)
        return nodes

    dark_button = next(
        node for node in collect_nodes(root)
        if node.accessibility_label == "Dark"
    )
    dark_button.on_click(None)
    flush_recompositions()
    root = root._recompose_scope._node
    assert root.background == NativeTheme.dark().background
    heading = next(node for node in collect_nodes(root) if node.text == "Yuktara UI")
    assert heading.text_color == NativeTheme.dark().foreground

    high_contrast_control = next(
        node for node in collect_nodes(root)
        if node.accessibility_label == "High contrast"
    )
    high_contrast_control.on_click(None)
    flush_recompositions()
    root = root._recompose_scope._node
    assert root._recompose_scope is not None
    assert NativeTheme.dark().primary != next(
        node.background for node in collect_nodes(root)
        if node.accessibility_label == "Create"
    )

    actions_button = next(
        node for node in collect_nodes(root)
        if node.accessibility_label == "Actions" and callable(node.on_click)
    )
    actions_button.on_click(None)
    flush_recompositions()
    root = root._recompose_scope._node
    visible_text = {node.text for node in collect_nodes(root) if node.text is not None}
    assert "Actions" in visible_text
    assert "Text and forms" not in visible_text

    all_button = next(
        node for node in collect_nodes(root)
        if node.accessibility_label == "All" and callable(node.on_click)
    )
    all_button.on_click(None)
    flush_recompositions()
    root = root._recompose_scope._node
    search_field = next(
        node for node in collect_nodes(root)
        if node.accessibility_label == "Search components and examples"
    )
    search_field.on_text_input(SimpleNamespace(text="Date and time"))
    flush_recompositions()
    root = root._recompose_scope._node
    visible_text = {node.text for node in collect_nodes(root) if node.text is not None}
    assert "Date and time" in visible_text
    assert "Create" not in visible_text


def test_box_centers_text_and_validates_content():
    root = Box(Text("Hello"), content_alignment=Alignment.CENTER)
    LayoutEngine().layout(root, Rect(0, 0, 800, 600))
    text = root.children[0]
    assert text.bounds.x + text.bounds.width / 2 == pytest.approx(400)
    assert text.bounds.y + text.bounds.height / 2 == pytest.approx(300)

    with pytest.raises(TypeError, match="Expected a LayoutNode"):
        Box("Hello")


def test_text_uses_the_current_composition_theme():
    theme = NativeTheme(primary=0xFF123456)
    with LocalTheme.provides(theme):
        root = Text("Themed", color=theme.primary)

    assert root.text == "Themed"
    assert root.text_color == theme.primary


def test_run_app_applies_automatic_window_size_and_theme(monkeypatch):
    captured = {}

    class FakeDesktopApp:
        def __init__(self, **kwargs):
            captured.update(kwargs)

        def run(self, screen):
            captured["screen"] = screen

    monkeypatch.setattr(application, "DesktopApp", FakeDesktopApp)
    monkeypatch.setattr(application, "_default_window_size", lambda: (960, 540))
    theme = NativeTheme()
    run_app(App, title="Example", theme=theme)

    assert captured["title"] == "Example"
    assert (captured["width"], captured["height"]) == (960, 540)
    assert captured["theme"] is theme
    assert captured["screen"] is App
