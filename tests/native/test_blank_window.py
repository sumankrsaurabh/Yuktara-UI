import pytest

from examples.component_gallery import ComponentGallery, PAGES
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
    root = ComponentGallery().build()

    LayoutEngine().layout(root, Rect(0, 0, 800, 600))
    nodes = []
    pending = [root]
    while pending:
        node = pending.pop()
        nodes.append(node)
        pending.extend(node.children)
    assert any(node.text == "Yuktara UI" for node in nodes)
    assert any(node.accessibility_role == "heading" for node in nodes)


def test_component_gallery_covers_every_catalog_page():
    root = ComponentGallery().build()
    LayoutEngine().layout(root, Rect(0, 0, 1180, 820))
    nodes = []
    pending = [root]
    while pending:
        node = pending.pop()
        nodes.append(node)
        pending.extend(node.children)

    text_labels = {node.text for node in nodes if node.text is not None}
    assert set(PAGES) <= text_labels
    assert "Yuktara UI" in text_labels
    assert "Card variants" in text_labels
    assert any(node.kind == "scroll" for node in nodes)


@pytest.mark.parametrize("width,height,variant", [(390, 844, 0), (820, 461, 0), (904, 600, 0), (905, 600, 1), (1067, 600, 1), (1366, 768, 1)])
def test_gallery_fits_responsive_windows(width, height, variant):
    root = ComponentGallery().build()
    LayoutEngine().layout(root, Rect(0, 0, width, height))
    nodes = []
    pending = [root]
    while pending:
        node = pending.pop()
        nodes.append(node)
        pending.extend(node.children)

    viewport = next(node for node in nodes if node.key == "gallery-content-scroll")
    assert root.bounds.width == width
    assert root.bounds.height == height
    assert root.responsive_active_index == variant
    # The gallery now reserves a fixed category rail and lets the content
    # pane consume the remaining width instead of stretching beneath the rail.
    assert viewport.bounds.width > 0
    assert viewport.bounds.x >= 24
    assert viewport.bounds.right <= width
    assert viewport.bounds.height > 0
    assert viewport.bounds.bottom <= height - 24


def test_gallery_navigation_changes_the_selected_page():
    gallery = ComponentGallery()
    root = gallery.build()
    LayoutEngine().layout(root, Rect(0, 0, 1180, 820))
    pending = [root]
    nodes = []
    while pending:
        node = pending.pop()
        nodes.append(node)
        pending.extend(node.children)
    navigation = next(node for node in nodes if node.text == "Inputs")
    navigation.on_click(None)
    flush_recompositions()
    root = gallery.build()
    LayoutEngine().layout(root, Rect(0, 0, 1180, 820))
    pending = [root]
    nodes = []
    while pending:
        node = pending.pop()
        nodes.append(node)
        pending.extend(node.children)
    assert any(node.text == "Inputs" for node in nodes)
    assert any(node.text == "Text field" for node in nodes)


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
    run_app(ComponentGallery, title="Example", theme=theme)

    assert captured["title"] == "Example"
    assert (captured["width"], captured["height"]) == (960, 540)
    assert captured["theme"] is theme
    assert captured["screen"] is ComponentGallery


def test_more_catalogue_builds_all_fifty_native_specimens():
    gallery = ComponentGallery()
    root = gallery._more_catalogue()
    LayoutEngine().layout(root, Rect(0, 0, 1200, 900))

    nodes = []
    pending = [root]
    while pending:
        node = pending.pop()
        nodes.append(node)
        pending.extend(node.children)

    labels = {node.text for node in nodes if node.text is not None}
    for number, title in (
        (1, "SPLIT BUTTON"), (10, "DATE FIELD"), (20, "SWITCH WITH DESCRIPTION"),
        (30, "SKELETON CARD"), (40, "STACKED BAR"), (50, "SLIDER WITH VALUE BUBBLE"),
    ):
        assert f"{number:02} · {title}" in labels
    assert sum(
        1 for label in labels
        if isinstance(label, str) and len(label) >= 5 and label[:2].isdigit() and label[2:4] == " ·"
    ) == 50
