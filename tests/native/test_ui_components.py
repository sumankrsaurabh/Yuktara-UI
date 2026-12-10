import pytest

from yuktara_ui.native import (
    Badge, Button, Card, Checkbox, Chip, Divider, IconButton, Label, NativeTheme, ProgressBar,
    RadioGroup, Switch, build_accessibility_tree, column, row,
)
from yuktara_ui.native.layout import LayoutEngine, Rect
from yuktara_ui.native.platform.dispatcher import InputDispatcher
from yuktara_ui.native.platform.events import EventType, InputEvent, PointerEvent
from yuktara_ui.native.rendering import LayoutTreePainter


class RecordingRenderer:
    def __init__(self):
        self.calls = []

    def clear(self, color):
        self.calls.append(("clear", color))

    def draw_rect(self, x, y, width, height, color, *, radius=0):
        self.calls.append(("rect", x, y, width, height, color, radius))

    def draw_stroke_rect(self, x, y, width, height, color, *, stroke_width=1, radius=0):
        self.calls.append(("stroke", x, y, width, height, color, stroke_width, radius))

    def draw_text(self, text, x, y, *, color, font):
        self.calls.append(("text", text, x, y, color, font.size))


def click(node, x=5, y=5):
    engine = LayoutEngine()
    engine.layout(node, Rect(0, 0, 400, 200))
    dispatcher = InputDispatcher(node)
    event = InputEvent(EventType.POINTER_DOWN, pointer=PointerEvent(x=x, y=y, button=1))
    dispatcher.dispatch(event)
    dispatcher.dispatch(InputEvent(EventType.POINTER_UP, pointer=PointerEvent(x=x, y=y, button=1)))


def test_button_variants_and_disabled_semantics():
    for variant in Button.VARIANTS:
        node = Button("Apply", variant=variant).build()
        assert node.accessibility_role == "button"
        assert node.accessibility_label == "Apply"
    disabled = Button("Unavailable", disabled=True).build()
    assert disabled.on_click is None
    assert disabled.accessibility_disabled is True
    with pytest.raises(ValueError):
        Button("Bad", variant="neon")


def test_button_uses_consistent_semantic_state_layers():
    theme = NativeTheme()
    node = Button("Save", theme=theme).build()
    resting = node.background
    node.on_pointer_enter(None)
    hover = node.background
    node.on_pointer_down(None)
    pressed = node.background
    node.on_pointer_leave(None)
    assert hover != resting
    assert pressed != hover
    assert node.background == resting

    quiet = Button("Cancel", variant="ghost", theme=theme).build()
    assert quiet.background is None
    quiet.on_pointer_enter(None)
    assert quiet.background == theme.primary_soft
    quiet.on_pointer_down(None)
    assert quiet.background == theme.secondary_soft


def test_button_click_dispatches_once():
    calls = []
    node = Button("Save", on_click=lambda event: calls.append("saved")).build()
    click(node)
    assert calls == ["saved"]


def test_label_validation_and_text_properties():
    node = Label("Heading", size=22, weight="bold", max_lines=2).build()
    assert node.text == "Heading"
    assert node.font_size == 22
    assert node.font_weight == "bold"
    assert node.text_max_lines == 2
    with pytest.raises(ValueError):
        Label("Bad", align="middle")


def test_card_composes_widgets_and_paints_border():
    root = Card((Label("Title"), Badge("Ready", "success"))).build()
    assert root.kind == "column"
    assert root.border_width == 1
    assert [child.text for child in root.children] == ["Title", "Ready"]
    LayoutEngine().layout(root, Rect(0, 0, 300, 120))
    renderer = RecordingRenderer()
    LayoutTreePainter(renderer).paint(root)
    assert any(call[0] == "stroke" for call in renderer.calls)


def test_badge_semantic_status_and_variants():
    for variant in Badge.VARIANTS:
        node = Badge("Status", variant=variant).build()
        assert node.accessibility_role == "status"
    with pytest.raises(ValueError):
        Badge("Status", variant="purple").build()


def test_checkbox_toggles_model_and_live_semantics():
    changes = []
    widget = Checkbox("Remember me", on_change=changes.append)
    node = widget.build()
    node.on_click(None)
    assert widget.checked is True
    assert node.text is None
    assert node.children[0].text is None
    assert node.accessibility_checked is True
    assert changes == [True]


def test_checkbox_paints_own_vector_indicator():
    from unittest.mock import MagicMock

    theme = NativeTheme(radius_extra_small=3)
    widget = Checkbox("Remember me", checked=True, theme=theme)
    node = widget.build()
    indicator = node.children[0]
    renderer = MagicMock()

    indicator.paint_callback(renderer, indicator)

    assert renderer.draw_rect.call_count == 1
    assert renderer.draw_rect.call_args.kwargs["radius"] == theme.radius_extra_small
    renderer.draw_svg.assert_called_once()
    assert "M20 6" in renderer.draw_svg.call_args.args[0]


def test_interactive_controls_use_shared_minimum_target_height():
    from yuktara_ui.native.widgets.dropdown import Dropdown
    from yuktara_ui.native.widgets.selection import SegmentedControl, Slider
    from yuktara_ui.native.widgets.text_input import TextField

    theme = NativeTheme()
    checkbox = Checkbox("Remember me", theme=theme).build()
    switch = Switch("Notifications", theme=theme).build()
    slider = Slider(width=240, theme=theme).build()
    button = Button("Action", theme=theme).build()
    text_field = TextField(theme=theme).build()
    from yuktara_ui.native import RangeSlider, TabItem, Tabs
    range_slider = RangeSlider(theme=theme).build()
    tabs = Tabs((TabItem("Overview"), TabItem("Activity")), theme=theme).build()
    dropdown = Dropdown(("One", "Two"), theme=theme).build()
    segmented = SegmentedControl(("One", "Two"), theme=theme).build()
    radio_group = RadioGroup(("One", "Two"), theme=theme).build()
    icon_button = IconButton("plus", "Add", theme=theme).build()
    chip = Chip("A", on_click=lambda: None, theme=theme).build()

    assert checkbox.min_width == theme.minimum_touch_target
    assert checkbox.min_height == theme.minimum_touch_target
    assert switch.children[0].height == theme.minimum_touch_target
    assert slider.min_width == theme.minimum_touch_target
    assert slider.height == theme.minimum_touch_target
    assert icon_button.width == theme.minimum_touch_target
    assert icon_button.height == theme.minimum_touch_target
    assert chip.min_width == theme.minimum_touch_target
    assert chip.min_height == theme.minimum_touch_target
    assert button.min_width == theme.minimum_touch_target
    assert button.min_height == theme.minimum_touch_target
    assert text_field.min_width == theme.minimum_touch_target
    assert text_field.min_height == theme.minimum_touch_target
    assert range_slider.min_width == theme.minimum_touch_target
    assert range_slider.height == theme.minimum_touch_target
    assert all(tab.min_width == theme.minimum_touch_target for tab in tabs.children[0].children)
    assert all(tab.min_height == theme.minimum_touch_target for tab in tabs.children[0].children)
    assert text_field.radius == 12
    assert dropdown.children[0].min_width == theme.minimum_touch_target
    assert dropdown.children[0].min_height == theme.minimum_touch_target
    assert dropdown.children[0].radius == theme.radius_small
    assert all(node.min_width == theme.minimum_touch_target for node in segmented.children)
    assert all(node.min_height == theme.minimum_touch_target for node in segmented.children)
    assert all(node.min_width == theme.minimum_touch_target for node in radio_group.children)
    assert all(node.min_height == theme.minimum_touch_target for node in radio_group.children)


def test_radio_group_paints_circles_and_updates_selection_semantics():
    from unittest.mock import MagicMock

    group = RadioGroup(options=("One", "Two"), value="One")
    root = group.build()
    first, second = root.children
    renderer = MagicMock()

    first.children[0].paint_callback(renderer, first.children[0])

    assert renderer.draw_circle.call_count == 2
    second.on_click(None)
    assert group.value == "Two"
    assert first.accessibility_selected is False
    assert second.accessibility_selected is True


def test_radio_group_focus_outline_uses_rounded_theme_geometry():
    theme = NativeTheme()
    node = RadioGroup(options=("Developer", "Admin"), theme=theme).build().children[1]

    assert node.radius == theme.radius_small
    assert node.focus_ring_color == theme.focus


def test_disabled_checkbox_does_not_toggle():
    widget = Checkbox("Locked", disabled=True)
    node = widget.build()
    assert node.on_click is None
    widget._toggle()
    assert widget.checked is False


def test_switch_updates_track_and_semantics():
    from yuktara_ui.native.compose.animations import AnimationClock, LocalAnimationClock

    changes = []
    widget = Switch("Notifications", on_change=changes.append)
    clock = AnimationClock()
    with LocalAnimationClock.provides(clock):
        root = widget.build()
    target = root.children[0]
    track = target.children[0]
    target.on_click(None)
    assert widget.checked is True
    assert target.accessibility_checked is True
    assert target.width == 48
    assert target.height == 48
    assert widget._position == 0
    assert clock.tick(0.075) == 1
    assert 0 < widget._position < 1
    assert callable(track.paint_callback)
    clock.tick(0.075)
    assert widget._position == 1
    assert changes == [True]


def test_radio_group_updates_selection_and_tree():
    changes = []
    widget = RadioGroup(("Day", "Week", "Month"), value="Day", on_change=changes.append)
    root = widget.build()
    root.children[1].on_click(None)
    assert widget.value == "Week"
    assert root.children[0].accessibility_selected is False
    assert root.children[1].accessibility_selected is True
    assert changes == ["Week"]


def test_radio_group_rejects_unknown_value_and_duplicate_options():
    with pytest.raises(ValueError):
        RadioGroup(("A", "B"), value="C")
    with pytest.raises(ValueError):
        RadioGroup(("A", "A"))


def test_progress_bar_bounds_and_semantic_value():
    bar = ProgressBar(68).build()
    assert bar.accessibility_role == "progressbar"
    assert bar.accessibility_value == "68%"
    with pytest.raises(ValueError):
        ProgressBar(101)
    with pytest.raises(ValueError):
        ProgressBar(-1)


def test_progress_bar_layout_allocates_fill_ratio():
    bar = ProgressBar(25).build()
    LayoutEngine().layout(bar, Rect(0, 0, 400, 8))
    assert bar.children[0].bounds.width == pytest.approx(100)
    assert bar.children[1].bounds.width == pytest.approx(300)


def test_divider_dimension_and_validation():
    horizontal = Divider().build()
    vertical = Divider(vertical=True, thickness=2).build()
    assert horizontal.height == 1
    assert vertical.width == 2
    with pytest.raises(ValueError):
        Divider(thickness=0).build()


def test_row_column_helpers_accept_widgets_and_nodes():
    root = column(Label("A"), row(Label("B"), Badge("C")))
    assert root.kind == "column"
    assert root.children[1].kind == "row"


def test_accessibility_tree_preserves_control_state():
    root = column(Checkbox("Accept", checked=True), Badge("Ready"))
    LayoutEngine().layout(root, Rect(0, 0, 300, 100))
    tree = build_accessibility_tree(root)
    assert tree.role == "group"
    assert tree.children[0].role == "checkbox"
    assert tree.children[0].checked is True
    assert tree.children[1].role == "status"


def test_dark_theme_exposes_complete_semantic_palette():
    theme = NativeTheme.dark()
    assert theme.name == "yuktara-teal-dark"
    assert theme.primary != NativeTheme().primary
    assert theme.on_primary != 0
    assert theme.danger_soft != theme.warning_soft


def test_spacer_expands_in_linear_layout_and_rejects_negative_flex():
    from yuktara_ui.native import Spacer
    left = Label("Left").build()
    spacer = Spacer().build()
    right = Label("Right").build()
    root = row(left, spacer, right, spacing=0)
    LayoutEngine().layout(root, Rect(0, 0, 300, 40))
    assert spacer.bounds.width > 0
    with pytest.raises(ValueError):
        Spacer(flex=-1).build()


def test_interactive_card_has_accessible_button_state_and_pointer_feedback():
    calls = []
    card = Card(
        (Label("Project overview"),), on_click=lambda _event: calls.append("open"),
        accessibility_label="Open project overview",
    )
    node = card.build()
    assert node.accessibility_role == "button"
    assert node.accessibility_label == "Open project overview"
    assert node.min_width >= card.theme.minimum_touch_target
    assert node.min_height >= card.theme.minimum_touch_target
    assert node.focus_ring_color == card.theme.focus
    assert node.focus_ring_width >= 2
    node.on_pointer_enter(None)
    assert node.border_color == card.theme.primary
    node.on_pointer_down(None)
    assert node.background == card.theme.surface_container_high
    node.on_pointer_up(None)
    node.on_click(None)
    assert calls == ["open"]


def test_card_selected_and_disabled_states_are_semantic():
    selected = Card((Label("Plan"),), selected=True).build()
    assert selected.accessibility_selected is True
    assert selected.background == NativeTheme().primary_soft
    disabled = Card(
        (Label("Locked"),), on_click=lambda _event: None,
        accessibility_label="Locked item", disabled=True,
    ).build()
    assert disabled.accessibility_disabled is True
    assert disabled.on_click is None
    assert disabled.on_pointer_enter is None
    assert disabled.focus_ring_color is None
    with pytest.raises(ValueError):
        Card((Label("Missing name"),), on_click=lambda _event: None)


def test_radio_group_has_named_group_descriptions_and_error_semantics():
    group = RadioGroup(
        ("Standard", "Express"), value="Standard", label="Delivery method",
        helper_text="Choose one delivery option",
        descriptions={"Standard": "Arrives in 5–7 days", "Express": "Arrives in 1–2 days"},
        error_text="Choose a delivery method", required=True, card_style=True,
    )
    root = group.build()
    assert root.accessibility_role == "radiogroup"
    assert root.accessibility_label == "Delivery method"
    assert root.accessibility_required is True
    assert root.accessibility_invalid is True
    assert root.accessibility_value == "Standard"
    option_group = root.children[2]
    standard, express = option_group.children
    assert standard.accessibility_selected is True
    assert standard.accessibility_hint == "Arrives in 5–7 days"
    assert standard.border_width == 2
    assert express.border_width == 1


def test_radio_group_is_one_tab_stop_and_arrow_keys_select_options():
    from types import SimpleNamespace
    from yuktara_ui.native.widgets._keycodes import _KEY_RIGHT

    group = RadioGroup(("One", "Two", "Three"), value="One")
    root = group.build()
    dispatcher = InputDispatcher(root)
    assert dispatcher._focusables() == [root]
    dispatcher._keyboard_modality = True
    dispatcher._set_focus(root)
    assert root.on_key_down(SimpleNamespace(key=SimpleNamespace(keycode=_KEY_RIGHT, mod=0))) is True
    assert group.value == "Two"
    assert root.accessibility_value == "Two"
    assert root.children[1].focus_visible is True
    assert root.children[0].accessibility_selected is False
    assert root.children[1].accessibility_selected is True


def test_card_clicks_through_content_and_keeps_one_keyboard_stop():
    calls = []
    node = Card(
        (Label("Open details"),), on_click=lambda _event: calls.append("open"),
        accessibility_label="Open details",
    ).build()
    LayoutEngine().layout(node, Rect(0, 0, 300, 120))
    label = node.children[0]
    dispatcher = InputDispatcher(node)
    x, y = label.bounds.x + 2, label.bounds.y + 2
    dispatcher.dispatch(InputEvent(EventType.POINTER_DOWN, pointer=PointerEvent(x=x, y=y, button=1)))
    dispatcher.dispatch(InputEvent(EventType.POINTER_UP, pointer=PointerEvent(x=x, y=y, button=1)))
    assert calls == ["open"]
    assert dispatcher.focused is node
    assert dispatcher._focusables() == [node]


def test_selected_card_adds_non_color_selection_marker():
    node = Card((Label("Selected plan"),), selected=True).build()
    marker = node.children[-1]
    assert marker.text == "✓"
    assert marker.accessibility_hidden is True
    assert node.accessibility_selected is True


def test_clickable_card_rejects_nested_interactive_controls():
    with pytest.raises(ValueError, match="nested interactive controls"):
        Card(
            (Button("Inner action", on_click=lambda _event: None),),
            on_click=lambda _event: None,
            accessibility_label="Open card",
        ).build()


def test_radio_card_selects_from_the_option_description_hit_area():
    group = RadioGroup(
        ("Basic", "Pro"),
        value="Basic",
        descriptions={"Basic": "For personal use", "Pro": "For teams"},
        card_style=True,
    )
    root = group.build()
    LayoutEngine().layout(root, Rect(0, 0, 420, 240))
    pro = root.children[1]
    description = pro.children[1].children[1]
    dispatcher = InputDispatcher(root)
    x, y = description.bounds.x + 2, description.bounds.y + 2
    dispatcher.dispatch(InputEvent(EventType.POINTER_DOWN, pointer=PointerEvent(x=x, y=y, button=1)))
    dispatcher.dispatch(InputEvent(EventType.POINTER_UP, pointer=PointerEvent(x=x, y=y, button=1)))
    assert group.value == "Pro"
    assert pro.accessibility_selected is True


def test_disabled_radio_group_is_not_a_keyboard_tab_stop():
    root = RadioGroup(("One", "Two"), disabled=True).build()
    assert root.accessibility_disabled is True
    assert InputDispatcher(root)._focusables() == []
