from types import SimpleNamespace

import pytest

from yuktara_ui.native import (
    BottomSheet,
    Button,
    CircularProgressIndicator,
    DisclosureGroup,
    FlowRow,
    Form,
    GroupBox,
    Label,
    NativeTheme,
    RangeSlider,
    Scaffold,
    Section,
    SearchBar,
    SecureField,
    Snackbar,
    Stepper,
)
from yuktara_ui.native.layout import LayoutEngine, Rect


def test_flow_row_wraps_children_to_viewport_width():
    root = FlowRow(
        [Button("One"), Button("Two"), Button("Three")],
        width=180,
    ).build()

    LayoutEngine().layout(root, Rect(0, 0, 180, 160))

    assert root.flex_wrap
    assert len(root.flex_lines) > 1
    assert all(child.bounds.right <= 180 for child in root.children)


def test_range_slider_pointer_updates_ordered_values_and_callback():
    changes = []
    slider = RangeSlider(start=20, end=80, on_change=lambda a, b: changes.append((a, b)))
    node = slider.build()
    LayoutEngine().layout(node, Rect(0, 0, 240, 44))

    node.on_pointer_down(SimpleNamespace(pointer=SimpleNamespace(x=60)))
    node.on_pointer_move(SimpleNamespace(pointer=SimpleNamespace(x=120)))
    node.on_pointer_up()

    assert slider.start <= slider.end
    assert slider.start != 20
    assert changes
    assert node.accessibility_value == f"{slider.start:g}–{slider.end:g}"


def test_range_slider_validates_bounds_and_step():
    with pytest.raises(ValueError):
        RangeSlider(start=80, end=20)
    with pytest.raises(ValueError):
        RangeSlider(step=0)

def test_disabled_range_slider_removes_actions_focus_and_touch_capture():
    node = RangeSlider(disabled=True).build()

    assert node.accessibility_disabled is True
    assert node.accessibility_actions == ()
    assert node.focus_ring_color is None
    assert node.focus_ring_width == 0
    assert node.on_pointer_down is None
    assert node.on_pointer_move is None
    assert node.on_pointer_up is None
    assert node.on_key_down is None
    assert node.blocks_touch_scroll is False

    theme = NativeTheme()
    node = RangeSlider(disabled=True, theme=theme).build()
    node.bounds = Rect(0, 0, 240, 44)
    colors = []
    renderer = SimpleNamespace(
        draw_rect=lambda _x, _y, _w, _h, color, **_kwargs: colors.append(color),
        draw_stroke_rect=lambda _x, _y, _w, _h, color, **_kwargs: colors.append(color),
    )
    node.paint_callback(renderer, node)
    assert theme.disabled_text in colors
    assert theme.primary not in colors


def test_stepper_updates_value_and_respects_limits():
    values = []
    stepper = Stepper(value=1, minimum=0, maximum=2, on_change=values.append)
    node = stepper.build()

    node.children[2].on_click()
    assert stepper.value == 2
    assert node.children[1].text == "2"
    assert node.children[2].on_click is None
    node.children[0].on_click()
    assert values == [2, 1]


def test_stepper_restores_keyboard_activation_when_boundary_button_enables():
    from yuktara_ui.native.widgets._keycodes import _KEY_RETURN

    stepper = Stepper(value=0, minimum=0, maximum=2)
    root = stepper.build()
    decrement, _value, increment = root.children

    assert decrement.accessibility_disabled is True
    assert decrement.on_key_down is None

    increment.on_click()
    assert stepper.value == 1
    assert decrement.accessibility_disabled is False
    assert decrement.focus_ring_color == stepper.theme.focus
    assert decrement.on_key_down is not None

    handled = decrement.on_key_down(
        SimpleNamespace(key=SimpleNamespace(keycode=_KEY_RETURN, mod=0))
    )
    assert handled is True
    assert stepper.value == 0
    assert decrement.accessibility_disabled is True
    assert decrement.on_key_down is None


def test_search_bar_clears_value_and_notifies():
    values = []
    search = SearchBar(value="query", on_change=values.append)
    root = search.build()

    assert root.children[0].paint_callback is not None
    assert len(root.children) == 3
    root.children[-1].on_click()

    assert search.value == ""
    assert search.field_node.text == "Search"
    assert len(root.children) == 2
    assert values == [""]


def test_search_bar_uses_one_outline_and_expands_input_inside_it():
    search = SearchBar(width=520)
    root = search.build()
    field = search.field_node

    assert field.background is None
    assert field.border_color is None
    assert field.border_width == 0
    assert field.padding.left == field.padding.right == search.theme.space_2
    assert field.weight == 1

    LayoutEngine().layout(root, Rect(0, 0, 520, 48))
    assert field.bounds.x > root.bounds.x
    assert field.bounds.right < root.bounds.right
    assert root.bounds.width == 520
    assert field.bounds.width > 450
    assert search._search_icon.width == search.theme.rules.icon_md
    assert root.radius == search.theme.radius_pill

    field.on_focus()
    assert root.border_color == search.theme.focus
    assert field.border_width == 0
    field.on_blur()
    assert root.border_color == search.theme.outline_variant
    assert field.border_width == 0


def test_secure_field_masks_display_and_accessibility_values():
    field = SecureField(value="secret", placeholder="Password")
    node = field.build()

    assert node.text == "••••••"
    assert node.accessibility_value == "Password entered"
    assert "secret" not in node.text
    assert field.value == "secret"


def test_circular_progress_exposes_range_semantics_and_paints():
    progress = CircularProgressIndicator(value=0.5)
    node = progress.build()
    calls = []
    renderer = SimpleNamespace(draw_line=lambda *args, **kwargs: calls.append(args))
    node.paint_callback(renderer, node)

    assert node.accessibility_role == "progressbar"
    assert node.accessibility_value == "50%"
    assert len(calls) == 64


def test_indeterminate_circular_progress_rotates_with_runtime_frames():
    from test_reactivity_runtime import FakeRenderer
    from yuktara_ui.native import NativeRuntime

    spinner = CircularProgressIndicator(label="Loading")
    runtime = NativeRuntime(spinner.build, FakeRenderer(), 100, 80)
    runtime.start()
    initial_phase = runtime.root._spinner_phase
    initial_frames = runtime.frame_count
    try:
        runtime.advance_time(100)

        assert runtime.root._spinner_phase != initial_phase
        assert runtime.frame_count == initial_frames + 1
        assert runtime.root.accessibility_range_value is None
    finally:
        runtime.stop()


def test_indeterminate_spinner_paints_the_arc_at_its_current_phase():
    from yuktara_ui.native.layout import Rect

    spinner = CircularProgressIndicator()
    node = spinner.build()
    node.bounds = Rect(0, 0, 40, 40)
    colors_by_phase = []
    for phase in (0.0, 0.25):
        calls = []
        node._spinner_phase = phase
        node.paint_callback(
            SimpleNamespace(draw_line=lambda *args, **_kwargs: calls.append(args)),
            node,
        )
        colors_by_phase.append(tuple(call[4] for call in calls))

    assert colors_by_phase[0] != colors_by_phase[1]


def test_snackbar_action_and_bottom_sheet_semantics():
    actions = []
    snackbar = Snackbar("Saved", "Undo", lambda: actions.append("undo")).build()
    snackbar.children[1].on_click()

    sheet = BottomSheet(Label("Account"), title="Settings").build()

    assert actions == ["undo"]
    assert snackbar.accessibility_live == "polite"
    assert sheet.accessibility_role == "dialog"
    assert sheet.accessibility_label == "Settings"
    assert sheet.background == NativeTheme().surface_container_low
    assert NativeTheme().radius_medium == sheet.radius


def test_form_groupbox_scaffold_and_disclosure_group_compose():
    disclosure = DisclosureGroup("Advanced", Label("Details"))
    form = Form([Section(Label("Name"), title="Profile"), disclosure])
    form_node = form.build()
    group = GroupBox(Label("Content"), title="Group").build()
    scaffold = Scaffold(Label("Body"), top_bar=Label("Toolbar")).build()

    disclosure_node = form_node.children[1]
    header = disclosure_node.children[0]
    assert header.focus_ring_color == NativeTheme().focus
    assert header.focus_ring_width == 2.0
    header.on_pointer_enter(None)
    assert header.background == NativeTheme().surface_container
    header.on_pointer_down(None)
    assert header.background == NativeTheme().surface_container_high
    header.on_pointer_leave(None)
    assert header.background == NativeTheme().surface_container_low
    header.on_click()

    assert form_node.accessibility_role == "form"
    assert group.accessibility_label == "Group"
    assert group.background == NativeTheme().surface_container
    assert scaffold.accessibility_role == "application"
    assert disclosure.expanded
    assert len(disclosure_node.children) == 2



def test_search_bar_validates_callbacks_at_construction():
    from yuktara_ui.native import SearchBar

    with pytest.raises(TypeError, match="on_change"):
        SearchBar(on_change="not callable")
    with pytest.raises(TypeError, match="on_submit"):
        SearchBar(on_submit="not callable")


def test_numeric_controls_require_accessible_labels():
    from yuktara_ui.native import CircularProgressIndicator, RangeSlider, Slider, Stepper

    with pytest.raises(ValueError, match="label"):
        Slider(label="")
    with pytest.raises(ValueError, match="label"):
        RangeSlider(label=" ")
    with pytest.raises(ValueError, match="label"):
        Stepper(label="")
    with pytest.raises(ValueError, match="label"):
        CircularProgressIndicator(label="")
