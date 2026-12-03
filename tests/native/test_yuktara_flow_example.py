from examples.yuktara_flow import YuktaraFlow
from yuktara_ui.native.layout import LayoutEngine, Rect


def _walk(node):
    yield node
    for child in node.children:
        yield from _walk(child)


def _activate_navigation(root, label):
    item = next(
        node for node in _walk(root)
        if node.accessibility_label == label and node.accessibility_role == "navigationitem"
    )
    item.on_click(None)


def test_yuktara_flow_builds_and_lays_out_real_workspace_screens():
    app = YuktaraFlow()
    engine = LayoutEngine()

    for screen in ("Today", "Tasks", "Projects", "Settings"):
        root = app.build()
        _activate_navigation(root, screen)
        root = app.build()
        engine.layout(root, Rect(0, 0, 1280, 860))
        assert any(
            node.accessibility_label == screen and node.accessibility_selected
            for node in _walk(root)
        )

    assert not any(node.text == "Components" for node in _walk(root))


def test_yuktara_flow_uses_theme_surface_and_scrollable_dashboard():
    root = YuktaraFlow().build()
    LayoutEngine().layout(root, Rect(0, 0, 1366, 728))
    nodes = tuple(_walk(root))

    viewport = next(node for node in nodes if node.kind == "scroll")
    sidebar = next(node for node in nodes if node.accessibility_label == "Main navigation")
    footer = next(node for node in nodes if node.text == "Saved on this device")

    assert root.background is not None
    assert viewport.bounds.height < viewport.children[0].bounds.height
    assert viewport.max_scroll_y > 0
    assert footer.bounds.bottom <= sidebar.bounds.bottom
