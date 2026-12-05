from __future__ import annotations

import pytest

from yuktara_ui.native import Button, Card, NativeTheme, TextField


@pytest.mark.parametrize(
    ("size", "height", "font", "radius", "pad_x", "pad_y"),
    [
        ("small", 32, 12, 9.6, 12, 8),
        ("medium", 40, 15, 12, 16, 10),
        ("large", 48, 18, 14.4, 20, 12),
    ],
)
def test_button_uses_canonical_control_metrics(size, height, font, radius, pad_x, pad_y):
    node = Button("Continue", size=size).build()
    assert node.background_min_height == height
    assert node.radius == pytest.approx(radius)
    assert node.font_size == font
    assert node.padding.left == pad_x
    assert node.padding.top == pad_y
    assert node.min_height == max(height, 44)


def test_text_field_uses_medium_control_metrics_by_default():
    node = TextField(placeholder="Email").build()
    assert node.height == 40
    assert node.font_size == 15
    assert node.radius == 12
    assert node.padding.left == 16
    assert node.padding.top == 10
    assert node.min_height == 44


def test_card_uses_canonical_container_radii():
    theme = NativeTheme()
    assert Card(theme=theme).build().radius == 24
    assert Card(theme=theme, variant="glass").build().radius == 28


def test_button_surface_keeps_canonical_height_inside_touch_target():
    from yuktara_ui.native.layout import LayoutEngine, LayoutNode, Rect

    node = Button("Continue", size="small").build()
    LayoutEngine().layout(LayoutNode.row(node), Rect(0, 0, 180, 44))
    assert node.bounds.height == 44
    assert node.background_bounds.height == 32
