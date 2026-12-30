from yuktara.ui import Arrangement
from types import SimpleNamespace

import pytest

from compose.animations import AnimationClock, animate_float_as_state
from compose.state import composable, flush_recompositions, mutable_state_of
from components import Icon, Text
from yuktara.ui import Button
from core.typography import FontConfig
from core.units import (
    Dp, Duration, Percent, TextUnit, dp, duration_seconds, milliseconds, percent,
    seconds, sp,
)
from layout import Constraints, Insets, LayoutEngine, LayoutNode, Rect, Size


def test_unit_constructors_and_geometry_keep_dimensions_separate():
    assert dp(12).value == 12
    assert sp(16).value == 16
    assert percent(50).value == 50
    assert seconds(0.25).value == 0.25
    assert milliseconds(250).value == 0.25
    assert duration_seconds(milliseconds(250)) == 0.25
    assert FontConfig(size=sp(18)).size == 18

    assert Size(dp(20), 8).width == 20
    assert Insets.all(dp(4)).left == 4
    assert Rect(dp(2), 3, dp(40), 20).right == 42
    constraints = Constraints(min_width=dp(2), max_width=dp(80))
    assert constraints.min_width == 2 and constraints.max_width == 80

    parent = LayoutNode.box(LayoutNode.box(width=percent(50)), width=200, height=80)
    LayoutEngine().layout(parent, Rect(0, 0, 200, 80))
    assert parent.children[0].bounds.width == 100

    with pytest.raises(TypeError):
        Size(sp(16), 8)
    with pytest.raises(TypeError):
        FontConfig(size=dp(18))
    with pytest.raises(ValueError):
        sp(0)
    with pytest.raises(ValueError):
        percent(float("inf"))
    with pytest.raises(ValueError):
        Duration(-1)


def test_layout_nodes_normalize_units_on_construction_and_assignment():
    node = LayoutNode.box(
        width=dp(120),
        height=percent(50),
        padding=dp(8),
        spacing=dp(4),
    )
    assert node.width == 120
    assert node.height == "50%"
    assert node.padding == Insets.all(8)
    assert node.spacing == 4

    node.width = dp(80)
    assert node.width == 80

    with pytest.raises(TypeError):
        LayoutNode.box(width=sp(16))
    with pytest.raises(TypeError):
        node.width = seconds(1)
    with pytest.raises(TypeError):
        LayoutNode.box(spacing=percent(10))

    node.font_size = sp(18)
    assert node.font_size == 18


def test_text_uses_text_units_and_buttons_inherit_defaults_without_mutation():
    component = Text("Run")
    node = Button(lambda: None, component.text)

    assert node.font_size == 14
    assert node.accessibility_role == "button"
    assert component.size is None
    assert component.role is None
    assert component.weight is None

    custom = Text("Run", size=sp(20), weight="normal")
    assert Button(lambda: None, content=custom.build).children[0].font_size == 20
    with pytest.raises(TypeError):
        Text("Run", size=dp(20))
    with pytest.raises(TypeError):
        Text("Run", size=20)


def test_icon_accepts_layout_units_and_rejects_text_units():
    assert Icon("plus", size=dp(24)).build().width == 24
    with pytest.raises(TypeError):
        Icon("plus", size=sp(24)).build()


def test_font_config_and_layout_reject_wrong_unit_dimensions():
    assert isinstance(dp(1), Dp)
    assert isinstance(sp(1), TextUnit)
    assert isinstance(percent(1), Percent)
    with pytest.raises(TypeError):
        LayoutNode.box(font_size=dp(16))


def test_layout_text_cache_keys_full_font_configuration_and_exact_width():
    class Measurer:
        font_path = "font-a.ttf"

        def __init__(self):
            self.calls = []

        def config_for(self, family, size, weight):
            return FontConfig(family=family, size=sp(size), weight=weight, font_path=self.font_path)

        def measure(self, text, config, **options):
            self.calls.append((text, config, options["max_width"]))
            return SimpleNamespace(width=10, height=12, lines=())

    measurer = Measurer()
    engine = LayoutEngine(text_measurer=measurer)
    node = LayoutNode("text", text="cached")

    engine.measure(node, Constraints(0, 100.001, 0, 30))
    engine.measure(node, Constraints(0, 100.004, 0, 30))
    measurer.font_path = "font-b.ttf"
    engine.measure(node, Constraints(0, 100.004, 0, 30))
    engine.measure(node, Constraints(0, 100.004, 0, 30))

    assert len(measurer.calls) == 3


def test_duration_unit_is_converted_to_seconds_at_animation_boundary():
    clock = AnimationClock()
    target = mutable_state_of(0.0)
    states = []

    @composable
    def animated_value():
        states.append(
            animate_float_as_state(
                target.value,
                duration_ms=milliseconds(200),
                clock=clock,
            )
        )
        return LayoutNode.box()

    animated_value()
    target.value = 10.0
    flush_recompositions()

    clock.tick(0.1)
    assert 0 < states[-1].value < 10
    clock.tick(0.11)
    assert states[-1].value == 10


@pytest.mark.parametrize("value", [0, 12, 1.5, True, "50%", sp(12), seconds(1)])
def test_public_layout_sizes_require_explicit_units(value):
    from yuktara import ui

    for build in (
        lambda: ui.Shape(value),
        lambda: ui.Shape.corners(dp(8), value, dp(0), dp(4)),
        lambda: ui.CutCornerShape(value),
        lambda: ui.RoundedCornerShape(dp(10), value),
        lambda: ui.Modifier().size(value),
        lambda: ui.Modifier().padding(horizontal=value),
        lambda: ui.Modifier().offset(value),
        lambda: ui.Modifier().clip(value),
        lambda: ui.Modifier().background(0xFFFFFFFF, value),
        lambda: ui.Modifier().border(value, 0xFFFFFFFF),
        lambda: ui.Modifier().blur(value),
        lambda: ui.PaddingValues.all(value),
        lambda: ui.BorderStroke(value, 0xFFFFFFFF),
        lambda: ui.Icon("plus", size=value),
        lambda: ui.CircularProgressIndicator(size=value),
        lambda: ui.Card(radius=value),
        lambda: ui.Row(horizontalArrangement=Arrangement.spacedBy(value)),
        lambda: ui.HorizontalDivider(thickness=value),
    ):
        with pytest.raises(TypeError, match="dp"):
            build()


@pytest.mark.parametrize("value", [14, 1.5, True, dp(12), percent(50)])
def test_public_typography_requires_sp(value):
    from yuktara import ui

    with pytest.raises(TypeError, match="sp"):
        ui.Text("Hello", size=value)
    with pytest.raises(TypeError, match="sp"):
        ui.Text("Hello", line_height=value)
    with pytest.raises(TypeError, match="sp"):
        ui.TextFieldOptions(letter_spacing=value)
    with pytest.raises(TypeError, match="sp"):
        FontConfig(size=value)


def test_typed_dimensions_reach_layout_as_numbers():
    from yuktara import ui

    label = ui.Text("Test", size=sp(16), line_height=sp(24), letter_spacing=sp(1))
    assert (label.font_size, label.text_line_height, label.text_letter_spacing) == (16, 24, 1)
    node = ui.OutlinedButton(
        lambda: None, "Test", shape=ui.CutCornerShape(dp(10)),
        content_padding=ui.PaddingValues.symmetric(horizontal=dp(12), vertical=dp(6)),
        border=ui.BorderStroke(dp(1.5), 0xFF000000),
        modifier=ui.Modifier().size(percent(50), dp(44)),
    )
    assert (node.width, node.height) == ("50%", 44)
    assert (node.padding.left, node.padding.top, node.border_width) == (12, 6, 1.5)
    assert ui.Row(label, horizontalArrangement=Arrangement.spacedBy("8dp")).spacing == 8


def test_postfix_units_use_same_validation_as_calls():
    from yuktara.theme import dp, percent, sp
    from yuktara.ui import Modifier, RoundedCornerShape, Text

    assert 24 * dp == dp(24)
    assert 12.5 * sp == sp(12.5)
    assert 50 * percent == percent(50)
    assert Modifier().size(50 * percent, 44 * dp).content_size() == ("50%", 44)
    assert RoundedCornerShape(16 * dp).radius == 16
    assert Text("Title", size=20 * sp).font_size == 20
    assert Modifier().offset(-3 * dp, 2 * dp)
    with pytest.raises(TypeError):
        True * dp
    with pytest.raises(ValueError):
        0 * sp
    with pytest.raises(TypeError):
        Modifier().height(20 * sp)
