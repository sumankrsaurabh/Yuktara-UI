"""Contract tests for the visual-effects public API."""
import pytest

from yuktara_ui import GlassStyle, Modifier, ShadowStyle
from yuktara_ui.native.layout import LayoutNode
from yuktara_ui.native.widgets.display import Text


def test_shadow_modifier_sets_shared_elevation_properties():
    node = Modifier().shadow(3, color=0x80445566).apply(LayoutNode())
    assert node.shadow_elevation == 3
    assert node.shadow_color == 0x80445566


def test_shadow_style_validation():
    with pytest.raises(ValueError):
        ShadowStyle(elevation=6)
    with pytest.raises(TypeError):
        ShadowStyle(elevation=True)


def test_glass_modifier_sets_backdrop_and_fallback_surface():
    style = GlassStyle(blur=16, tint=0xBBDDCCFF, border_width=1.25, radius=22)
    node = Modifier().glass(style).apply(LayoutNode())
    assert node.backdrop_blur == 16
    assert node.background == 0xBBDDCCFF
    assert node.border_color == 0x66FFFFFF
    assert node.border_width == 1.25
    assert node.radius == 22
    assert node.clip_children is True


def test_blur_and_opacity_modifiers_are_composable():
    node = Modifier().blur(12).opacity(0.6).apply(LayoutNode())
    assert node.backdrop_blur == 12
    assert node.opacity == 0.6


def test_glass_rejects_mixed_style_and_keywords():
    with pytest.raises(ValueError):
        Modifier().glass(GlassStyle(), blur=10)


def test_blur_and_opacity_reject_invalid_ranges():
    with pytest.raises(ValueError):
        Modifier().blur(-1)
    with pytest.raises(ValueError):
        Modifier().opacity(1.1)
    with pytest.raises(TypeError):
        Modifier().opacity(True)


def test_modifier_wrap_builds_widgets_before_applying_effects():
    node = Modifier().opacity(0.75).wrap(Text("Layered text"))
    assert isinstance(node, LayoutNode)
    assert node.opacity == 0.75


def test_hex_colors_are_normalized_to_argb_in_style_models():
    assert ShadowStyle(color="#abc").color == 0xFFAABBCC
    style = GlassStyle(tint="#112233", border_color="#80112233")
    assert style.tint == 0xFF112233
    assert style.border_color == 0x80112233
