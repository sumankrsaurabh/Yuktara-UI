from examples.rust_public_api_demo import Demo
from layout import LayoutNode


def test_composable_demo_returns_a_layout_node():
    root = Demo()

    assert isinstance(root, LayoutNode)
    assert root.kind == "column"
    assert callable(root.on_viewport_resize)