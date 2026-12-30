from yuktara.theme import dp
import pytest

from components.button import Shape
from components.overlay_manager import OverlayManager
from compose.composition_local import LocalOverlayManager
from integrations.dispatcher import SDLK_UP
from integrations.events import EventType, InputEvent, KeyEvent
from layout import LayoutEngine, LayoutNode, Rect
from text.measure import TextMeasurer
from yuktara import ui
from yuktara.theme import Shapes


def test_shared_shape_presets_and_legacy_radius():
    assert ui.Shape is Shape and ui.Shapes is Shapes
    assert Shapes.pill == Shape.pill() == Shapes.circle
    shape = Shape.corners(dp(6), dp(12), dp(18), dp(0))
    for modifier in (
        ui.Modifier().background(0xFFFFFFFF, shape),
        ui.Modifier().border(dp(1), 0xFFFFFFFF, shape),
        ui.Modifier().clip(shape),
        ui.Modifier().shape(shape),
    ):
        node = modifier.apply(LayoutNode.box())
        assert node.corner_radii == (6, 12, 18, 0)
    assert ui.Card(ui.Text("Card"), shape=shape).corner_radii == shape.corner_radii
    assert ui.Surface(ui.Text("Surface"), radius=dp(9)).radius == 9
    assert ui.TextField(shape=shape)._input_node.corner_radii == shape.corner_radii
    with pytest.raises(ValueError, match="either"):
        ui.Card(ui.Text("Card"), shape=shape, radius=dp(4))
    for invalid in (-1, float("inf"), float("nan")):
        with pytest.raises(ValueError):
            Shape(dp(invalid))


def test_button_defaults_and_centered_clipped_group():
    for build in (ui.Button, ui.TextButton, ui.FilledTonalButton, ui.OutlinedButton, ui.ElevatedButton):
        assert build(lambda: None, "Open").radius == Shapes.pill.radius
        assert build(lambda: None, "Open", shape=Shapes.left).corner_radii == Shapes.left.corner_radii
    label = "Create a new project with a long name"
    button = ui.Button(lambda: None, modifier=ui.Modifier().size(dp(160), dp(60)),
                       content=lambda: (ui.Icon("plus"), ui.Text(label)))
    LayoutEngine(TextMeasurer()).layout(button, Rect(0, 0, 160, 60))
    icon, text = button.children
    for child in (icon, text):
        assert child.bounds.y + child.bounds.height / 2 == pytest.approx(30)
    assert icon.bounds.x + text.bounds.x + text.bounds.width == pytest.approx(160)
    assert text.text_layout.lines[0].text.endswith("\u2026")
    assert text.text == label and label in button.accessibility_label


def test_searchable_selector_and_item_shapes():
    overlays = OverlayManager()
    with LocalOverlayManager.provides(overlays):
        field = ui.Dropdown("One", options=("One", "Two"), label="Pick", searchable=True,
                            shape=Shapes.medium, item_shape=Shapes.top, modifier=ui.Modifier().width(dp(210)))
    engine = LayoutEngine(TextMeasurer())
    engine.layout(LayoutNode.column(field), Rect(0, 0, 480, 480))
    trigger = field._trigger
    assert trigger.radius == Shapes.medium.radius
    trigger.on_click(None)
    overlays.layout(engine, 480, 480)
    menu = overlays.top.node
    assert menu.bounds.width == trigger.bounds.width == 210
    search, items = menu.children
    assert search._input_node.radius == Shapes.medium.radius
    selected, other = items.children
    assert selected.corner_radii == other.corner_radii == Shapes.top.corner_radii
    assert selected.accessibility_selected and selected.children[-1].accessibility_hidden
    assert not other.accessibility_selected


def test_up_from_unselected_dropdown_chooses_last():
    changes = []
    trigger = ui.Dropdown(options=("One", "Two"), on_value_change=changes.append)
    trigger.on_key_down(InputEvent(EventType.KEY_DOWN, key=KeyEvent(SDLK_UP, SDLK_UP, 0)))
    assert changes == ["Two"]


def test_logical_and_absolute_corners():
    from yuktara.theme import CutCornerShape, dp

    assert ui.RectangleShape == Shapes.rectangle
    assert ui.CircleShape is Shapes.circle
    assert ui.RoundedCornerShape(dp(8)) == Shape(dp(8))
    assert ui.RoundedCornerShape(dp(12), dp(4), dp(8), dp(2), rtl=True) == ui.AbsoluteRoundedCornerShape(dp(4), dp(12), dp(2), dp(8))
    assert CutCornerShape(dp(12), dp(4), dp(8), dp(2), rtl=True) == ui.AbsoluteCutCornerShape(dp(4), dp(12), dp(2), dp(8))
    assert CutCornerShape(dp(100)).points(80, 20)[0] == (10, 0)


def test_path_geometry_and_hit_testing():
    from layout import hit_test

    assert Shapes.squircle.contains(10, 10, 100, 100)
    assert not Shapes.oval.contains(10, 10, 100, 100)
    assert len(ui.StarShape(7).vertices) == 14
    for shape in (Shapes.squircle, Shapes.cut, Shapes.diamond, Shapes.star, Shapes.oval):
        node = ui.Button(lambda: None, "OK", shape=shape)
        LayoutEngine().layout(node, Rect(0, 0, 100, 100))
        assert hit_test(node, 1, 1) is None
        assert hit_test(node, 50, 50) is node
    node = ui.Modifier().clip(Shapes.star).background(0xFF000000).border(dp(1), 0xFFFFFFFF).apply(LayoutNode.box())
    assert node.outline is Shapes.star
    assert ui.Modifier().shape(Shapes.circle).apply(node).outline is None


@pytest.mark.parametrize("factory", [
    lambda: ui.SquircleShape(float("nan")),
    lambda: ui.StarShape(2),
    lambda: ui.PolygonShape(1),
    lambda: ui.GenericShape([(0, 0), (1, 1), (2, 0)]),
    lambda: ui.CutCornerShape(dp(-1)),
])
def test_invalid_geometry(factory):
    with pytest.raises(ValueError):
        factory()


def test_rounder_shared_corner_scale_and_explicit_overrides():
    from yuktara.theme import NativeTheme

    for theme in (NativeTheme.light(), NativeTheme.dark()):
        assert theme.radius_small == Shapes.small.radius == theme.rules.radius_sm == 16
        assert theme.radius_medium == Shapes.medium.radius == theme.rules.radius_md == 20
        assert theme.radius_large == Shapes.large.radius == theme.rules.radius_lg == 24
        assert theme.radius_extra_large == Shapes.extra_large.radius == theme.rules.radius_xl == 36
        assert ui.Card(ui.Text("Card"), theme=theme).radius == 24
        assert ui.TextField(theme=theme)._input_node.radius == 24
        assert ui.Surface(ui.Text("Flat"), shape=Shapes.rectangle, theme=theme).radius == 0
        assert ui.Button(lambda: None, "Save", theme=theme).radius == Shapes.pill.radius
