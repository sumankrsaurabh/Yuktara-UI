from __future__ import annotations

import pytest

from yuktara_ui.native.layout import LayoutNode, Rect
from yuktara_ui.native.rendering.tree_painter import LayoutTreePainter
from yuktara_ui.native.widgets.surfaces import Surface


class RecordingRenderer:
    def __init__(self):
        self.calls = []

    def draw_shadow_rect(self, *args, **kwargs):
        self.calls.append(("shadow", args, kwargs))

    def draw_rect(self, *args, **kwargs):
        self.calls.append(("surface", args, kwargs))


def test_elevation_is_painted_before_surface_fill():
    node = LayoutNode(background=0xFFFFFFFF, radius=12, elevation_level=3)
    node.bounds = Rect(10, 20, 100, 60)
    renderer = RecordingRenderer()

    LayoutTreePainter(renderer).paint(node)

    assert [call[0] for call in renderer.calls] == ["shadow", "surface"]
    assert renderer.calls[0][2]["level"] == 3
    assert renderer.calls[0][2]["radius"] == 12


def test_surface_exposes_validated_elevation_level():
    node = Surface((), elevation_level=2).build()
    assert node.elevation_level == 2


@pytest.mark.parametrize("value", [-1, 6, 1.5, True])
def test_surface_rejects_invalid_elevation_level(value):
    with pytest.raises(ValueError, match="elevation_level"):
        Surface((), elevation_level=value)


@pytest.mark.parametrize("value", [-1, 6, 1.5, True])
def test_layout_node_rejects_invalid_elevation_level(value):
    with pytest.raises(ValueError, match="elevation_level"):
        LayoutNode(elevation_level=value)
