from __future__ import annotations

import pytest

from yuktara_ui.native import Button, Card, Dialog, NativeTheme, Popover, TextField, inner_radius, nested_radius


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
    assert node.min_height == max(height, 48)


def test_text_field_uses_medium_control_metrics_by_default():
    node = TextField(placeholder="Email").build()
    assert node.height == 40
    assert node.font_size == 15
    assert node.radius == 12
    assert node.padding.left == 16
    assert node.padding.top == 10
    assert node.min_height == 48


def test_card_uses_canonical_container_radii():
    theme = NativeTheme()
    assert Card(theme=theme).build().radius == 24
    assert Card(theme=theme, variant="glass").build().radius == 28


def test_button_surface_keeps_canonical_height_inside_touch_target():
    from yuktara_ui.native.layout import LayoutEngine, LayoutNode, Rect

    node = Button("Continue", size="small").build()
    LayoutEngine().layout(LayoutNode.row(node), Rect(0, 0, 180, 48))
    assert node.bounds.height == 48
    assert node.background_bounds.height == 32


@pytest.mark.parametrize(
    ("outer", "inset", "minimum", "expected"),
    [
        (24, 8, 0, 16),
        (24, 12, 0, 12),
        (24, 20, 0, 4),
        (24, 32, 4, 4),
        (28, 8, 4, 20),
    ],
)
def test_inner_radius_is_inverse_of_nested_outer_radius(outer, inset, minimum, expected):
    assert inner_radius(outer, inset, minimum=minimum) == expected
    assert nested_radius(expected, inset) == max(outer, inset + minimum)


def test_nested_radius_uses_tightest_edge_for_asymmetric_padding():
    from yuktara_ui.native import nested_radius_for_insets

    assert nested_radius_for_insets(12, 8, 16, 12, 24) == 20


@pytest.mark.parametrize(("viewport", "expected"), [(320, 320), (448, 448), (720, 448)])
def test_dialog_width_adapts_to_available_viewport(viewport, expected):
    from yuktara_ui.native.layout import LayoutEngine, LayoutNode, Rect

    dialog = Dialog("Preferences", content="Account settings").build()
    root = LayoutNode.column(dialog)
    LayoutEngine().layout(root, Rect(0, 0, viewport, 600))
    assert dialog.bounds.width == expected


@pytest.mark.parametrize(("viewport", "expected"), [(240, 240), (264, 264), (480, 264)])
def test_popover_width_respects_available_viewport(viewport, expected):
    from yuktara_ui.native.layout import LayoutEngine, LayoutNode, Rect

    popover = Popover("More actions").build()
    root = LayoutNode.column(popover)
    LayoutEngine().layout(root, Rect(0, 0, viewport, 400))
    assert popover.bounds.width == expected
