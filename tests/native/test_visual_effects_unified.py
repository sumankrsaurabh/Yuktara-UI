"""Unified visual-effects contract tests for the native renderer."""
import pytest

from yuktara_ui.native import GlassStyle, Modifier, ShadowStyle
from yuktara_ui.native.layout import LayoutNode, Rect
from yuktara_ui.native.rendering.tree_painter import LayoutTreePainter
from yuktara_ui.native.widgets.surfaces import Surface


class RecordingRenderer:
    def __init__(self):
        self.calls = []

    def draw_backdrop_blur(self, *args, **kwargs):
        self.calls.append("backdrop")

    def draw_shadow_rect(self, *args, **kwargs):
        self.calls.append("shadow")

    def draw_rect(self, *args, **kwargs):
        self.calls.append("surface")


def test_modifier_shadow_uses_shared_node_contract():
    node = Modifier().shadow(3, color="#80445566").apply(LayoutNode())
    assert node.shadow_elevation == 3
    assert node.shadow_color == 0x80445566


def test_shadow_style_validates_elevation_and_color():
    assert ShadowStyle(2, "#abc").color == 0xFFAABBCC
    with pytest.raises(ValueError):
        ShadowStyle(6)
    with pytest.raises(TypeError):
        ShadowStyle(True)


def test_surface_elevation_uses_same_shadow_field():
    node = Surface((), elevation_level=2).build()
    assert node.shadow_elevation == 2


@pytest.mark.parametrize("value", [-1, 6, 1.5, True])
def test_surface_rejects_invalid_elevation(value):
    with pytest.raises((TypeError, ValueError)):
        Surface((), elevation_level=value)


def test_glass_modifier_sets_blur_tint_and_clip():
    node = Modifier().glass(GlassStyle(blur=12, tint="#112233")).apply(LayoutNode())
    assert node.backdrop_blur == 12
    assert node.background == 0xFF112233
    assert node.clip_children is True


def test_shadow_is_painted_between_backdrop_and_surface():
    node = Modifier().glass(blur=10).shadow(2).apply(LayoutNode(background=0xFFFFFFFF))
    node.bounds = Rect(0, 0, 80, 48)
    renderer = RecordingRenderer()
    LayoutTreePainter(renderer).paint(node)
    assert renderer.calls == ["backdrop", "shadow", "surface"]
