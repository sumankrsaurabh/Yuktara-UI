import pytest

from yuktara_ui.native import (
    Calendar, Checkbox, DatePicker, Dropdown, NativeTheme, RadioGroup, SegmentedControl, Slider, Switch, TabItem, Tabs, TextArea, TextField,
    build_accessibility_tree, column, OverlayManager,
)
from yuktara_ui.native.layout import LayoutEngine, Rect
from yuktara_ui.native.platform.dispatcher import InputDispatcher
from yuktara_ui.native.platform.events import EventType, InputEvent, KeyEvent, PointerEvent


KEY_BACKSPACE = 8
KEY_RETURN = 13
KEY_LEFT = (1 << 30) | 80
KEY_RIGHT = (1 << 30) | 79
KEY_HOME = (1 << 30) | 74
KEY_END = (1 << 30) | 77
KEY_DOWN = (1 << 30) | 81
KEY_UP = (1 << 30) | 82
KEY_ESCAPE = 27
MOD_SHIFT = 0x0001
MOD_CTRL = 0x0040


def pointer(event_type, x, y, *, source="mouse"):
    return InputEvent(event_type, pointer=PointerEvent(x=x, y=y, button=1, source=source))


def key(code, modifiers=0):
    return InputEvent(EventType.KEY_DOWN, key=KeyEvent(code, 0, modifiers))


def text(value):
    return InputEvent(EventType.TEXT_INPUT, text=value)


def layout(node, width=480, height=360):
    LayoutEngine().layout(node, Rect(0, 0, width, height))
    return node


def click(dispatcher, node, x, y):
    layout(node)
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, x, y))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, x, y))


def test_text_field_receives_committed_text_and_calls_change():
    changes = []
    field = TextField(placeholder="Name", on_change=changes.append)
    node = layout(field.build())
    dispatcher = InputDispatcher(node)
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, 30, 20))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, 30, 20))
    assert dispatcher.focused is node
    dispatcher.dispatch(text("Suman"))
    assert field.value == "Suman"
    assert changes == ["Suman"]
    assert node.accessibility_value == "Suman"
    assert node.text == "Suman"
    assert node.text_cursor == len("Suman")


def test_text_inputs_use_shared_insets_and_align_single_line_text_center():
    theme = NativeTheme()
    field = TextField(theme=theme).build()
    area = TextArea(theme=theme).build()

    for node in (field, area):
        assert node.padding.top == node.padding.bottom == 10
        assert node.padding.left == node.padding.right == 16
    assert field.text_vertical_align == "center"
    assert area.text_vertical_align == "start"


def test_text_field_uses_label_and_semantic_validation_state():
    theme = NativeTheme()
    field = TextField(
        placeholder="name@example.com",
        label="Email address",
        error_text="Enter a valid email address",
        theme=theme,
    )
    node = field.build()

    assert node.accessibility_label == "Email address"
    assert node.accessibility_invalid is True
    assert node.accessibility_hint == "Enter a valid email address"
    assert node.border_color == theme.danger
    assert node.border_width == 2
    assert node.focus_ring_color == theme.focus

    field._focus()
    assert node.border_color == theme.danger
    assert node.focus_ring_color == theme.focus
    field._pointer_enter()
    field._blur()
    assert node.border_color == theme.danger
    assert node.accessibility_invalid is True


def test_text_area_and_secure_field_inherit_field_semantics():
    from yuktara_ui.native import SecureField

    area = TextArea(label="Description", error_text="Required").build()
    password = SecureField(label="Password", error_text="Too short").build()

    assert area.accessibility_label == "Description"
    assert area.accessibility_invalid is True
    assert password.accessibility_label == "Password"
    assert password.accessibility_invalid is True
    assert password.accessibility_value == ""


def test_text_field_hover_uses_outline_and_focus_keeps_focus_color():
    field = TextField()
    node = field.build()
    resting = node.border_color

    field._pointer_enter()
    assert node.border_color == field.theme.outline
    field._focus()
    field._pointer_leave()
    assert node.border_color == field.theme.focus
    field._blur()
    assert node.border_color == resting


def test_text_field_backspace_delete_home_end_and_arrow_keys():
    field = TextField("abcd")
    node = layout(field.build())
    dispatcher = InputDispatcher(node)
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, 20, 20))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, 20, 20))
    dispatcher.dispatch(key(KEY_HOME))
    dispatcher.dispatch(key(KEY_RIGHT))
    dispatcher.dispatch(key(KEY_BACKSPACE))
    assert field.value == "bcd"
    dispatcher.dispatch(key(KEY_END))
    dispatcher.dispatch(key(127))
    assert field.value == "bcd"
    dispatcher.dispatch(key(KEY_LEFT))
    dispatcher.dispatch(key(KEY_BACKSPACE))
    assert field.value == "bd"


def test_text_field_ctrl_a_replaces_selection_and_respects_max_length():
    field = TextField("hello", max_length=8)
    node = layout(field.build())
    dispatcher = InputDispatcher(node)
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, 30, 20))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, 30, 20))
    dispatcher.dispatch(key(ord("a"), MOD_CTRL))
    dispatcher.dispatch(text("Yuktara UI"))
    assert field.value == "Yuktara "


def test_text_field_shift_navigation_creates_selection():
    field = TextField("abcdef")
    node = layout(field.build())
    dispatcher = InputDispatcher(node)
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, 10, 20))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, 10, 20))
    dispatcher.dispatch(key(KEY_END))
    dispatcher.dispatch(key(KEY_LEFT, MOD_SHIFT))
    dispatcher.dispatch(key(KEY_LEFT, MOD_SHIFT))
    assert field.selection == (4, 6)
    dispatcher.dispatch(text("XY"))
    assert field.value == "abcdXY"


def test_text_field_single_line_removes_newlines_and_submit_callback():
    submitted = []
    field = TextField(on_submit=submitted.append)
    node = layout(field.build())
    dispatcher = InputDispatcher(node)
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, 8, 20))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, 8, 20))
    dispatcher.dispatch(text("one\ntwo"))
    assert field.value == "onetwo"
    dispatcher.dispatch(key(KEY_RETURN))
    assert submitted == ["onetwo"]


def test_text_field_disabled_and_readonly_are_not_editable():
    disabled = TextField("locked", disabled=True).build()
    readonly = TextField("read only", read_only=True).build()
    assert disabled.on_text_input is None
    assert disabled.on_key_down is None
    readonly.on_text_input(text("x"))
    assert readonly.accessibility_disabled is False
    assert readonly.text == "read only"
    readonly.on_key_down(key(KEY_LEFT))
    readonly.on_text_input(text("x"))
    assert readonly.text == "read only"


def test_text_area_supports_newlines_and_vertical_navigation():
    area = TextArea("first\nlast")
    node = layout(area.build(), 360, 180)
    dispatcher = InputDispatcher(node)
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, 120, 44))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, 120, 44))
    dispatcher.dispatch(key(KEY_END))
    dispatcher.dispatch(text("!"))
    assert area.value.endswith("last!")
    assert "\n" in area.value
    dispatcher.dispatch(key(KEY_UP))
    assert area.cursor < len(area.value)


def test_text_area_enter_inserts_newline():
    area = TextArea("abc")
    node = layout(area.build())
    dispatcher = InputDispatcher(node)
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, 10, 20))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, 10, 20))
    dispatcher.dispatch(key(KEY_END))
    dispatcher.dispatch(key(KEY_RETURN))
    assert area.value == "abc\n"


def test_text_inputs_validate_dimensions_and_length():
    with pytest.raises(ValueError):
        TextField(width=0)
    with pytest.raises(ValueError):
        TextField(max_length=-1)
    with pytest.raises(ValueError):
        TextArea(height=0)


def test_tab_key_moves_focus_and_shift_tab_reverses():
    first = TextField("one").build()
    second = TextField("two").build()
    root = layout(column(first, second))
    dispatcher = InputDispatcher(root)
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, first.bounds.x + 2, first.bounds.y + 2))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, first.bounds.x + 2, first.bounds.y + 2))
    assert dispatcher.focused is first
    dispatcher.dispatch(key(9))
    assert dispatcher.focused is second
    dispatcher.dispatch(key(9, MOD_SHIFT))
    assert dispatcher.focused is first


def test_dropdown_opens_selects_closes_and_updates_semantics():
    changes = []
    dropdown = Dropdown(("Daily", "Weekly", "Monthly"), on_change=changes.append)
    root = dropdown.build()
    dispatcher = InputDispatcher(root)
    layout(root, 300, 180)
    header = root.children[0]
    assert header.children[1].paint_callback is not None
    click(dispatcher, root, header.bounds.x + 10, header.bounds.y + 10)
    assert dropdown.is_open is True
    assert header.accessibility_expanded is True
    assert header.children[1].paint_callback is not None
    layout(root, 300, 180)
    option = root.children[2]
    click(dispatcher, root, option.bounds.x + 10, option.bounds.y + 8)
    assert dropdown.value == "Weekly"
    assert dropdown.is_open is False
    assert changes == ["Weekly"]
    assert header.accessibility_value == "Weekly"
    assert header.children[0].text == "Weekly"


def test_dropdown_keyboard_open_navigate_select_and_escape():
    dropdown = Dropdown(("A", "B", "C"))
    root = layout(dropdown.build(), 300, 180)
    dispatcher = InputDispatcher(root)
    header = root.children[0]
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, header.bounds.x + 4, header.bounds.y + 4))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, header.bounds.x + 4, header.bounds.y + 4))
    assert dropdown.is_open is True
    dispatcher.dispatch(key(KEY_DOWN))
    dispatcher.dispatch(key(KEY_RETURN))
    assert dropdown.value == "B"
    dispatcher.dispatch(key(KEY_DOWN))
    dispatcher.dispatch(key(KEY_ESCAPE))
    assert dropdown.is_open is False


def test_dropdown_supports_persistent_label_helper_and_error_hierarchy():
    dropdown = Dropdown(
        ("India", "Japan"),
        placeholder="Choose a country",
        label="Country",
        helper_text="Select your billing country",
    )
    root = dropdown.build()

    assert root.children[0].text == "Country"
    assert root.children[1].accessibility_role == "combobox"
    assert root.children[1].accessibility_label == "Country"
    assert root.children[2].text == "Select your billing country"

    invalid = Dropdown(("A", "B"), label="Category", error_text="Choose a category")
    invalid_root = invalid.build()
    assert invalid_root.children[0].text == "Category"
    assert invalid_root.children[-1].text == "Choose a category"
    assert invalid_root.children[-1].text_color == invalid.theme.danger
    assert invalid_root.children[1].border_color == invalid.theme.danger


def test_dropdown_focus_and_hover_states_are_distinct():
    dropdown = Dropdown(("A", "B"))
    header = dropdown.build().children[0]

    header.on_pointer_enter()
    assert header.border_color == dropdown.theme.outline
    header.on_pointer_leave()
    assert header.border_color == dropdown.theme.outline_variant
    header.on_focus()
    assert header.border_color == dropdown.theme.focus
    assert header.border_width == 2
    header.on_blur()
    assert header.border_color == dropdown.theme.outline_variant
    assert header.border_width == 1


def test_dropdown_exposes_shared_focus_ring_and_accessible_validation():
    theme = NativeTheme()
    dropdown = Dropdown(
        ("Personal", "Business"),
        label="Account type",
        helper_text="Choose the type of account",
        error_text="Select an account type",
        theme=theme,
    )
    header = dropdown.build().children[1]

    assert header.focus_ring_color == theme.focus
    assert header.focus_ring_width == 2
    assert header.accessibility_hint == "Select an account type"
    assert header.accessibility_invalid is True

    dropdown._pointer_enter()
    assert header.border_color == theme.danger
    dropdown._focus()
    assert header.border_color == theme.danger
    dropdown._blur()
    assert header.border_color == theme.danger
    assert header.border_width == 2


def test_disabled_dropdown_visual_state_overrides_validation_decoration():
    dropdown = Dropdown(
        ("A", "B"),
        label="Category",
        error_text="Required",
        disabled=True,
    )
    header = dropdown.build().children[1]

    assert header.background == dropdown.theme.disabled_surface
    assert header.border_color == dropdown.theme.disabled_text
    assert header.accessibility_invalid is True
    dropdown._pointer_enter()
    assert header.border_color == dropdown.theme.disabled_text


def test_dropdown_rejects_invalid_options_and_value():
    with pytest.raises(ValueError):
        Dropdown(())
    with pytest.raises(ValueError):
        Dropdown(("A", "A"))
    with pytest.raises(ValueError):
        Dropdown(("A", "B"), value="C")


def test_slider_pointer_drag_snaps_to_step_and_reports_value():
    changes = []
    slider = Slider(value=20, minimum=0, maximum=100, step=5, on_change=changes.append)
    node = layout(slider.build(), 300, 60)
    dispatcher = InputDispatcher(node)
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, node.bounds.right - 10, 14))
    dispatcher.dispatch(pointer(EventType.POINTER_MOTION, node.bounds.right + 40, 14))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, node.bounds.right + 40, 14))
    assert slider.value == 100
    assert changes[-1] == 100
    assert node.accessibility_value == "100"


def test_composable_slider_keeps_pointer_capture_across_value_recomposition():
    from yuktara_ui.native import NativeRuntime, composable, mutable_state_of

    value = mutable_state_of(10)

    @composable
    def screen():
        return Slider(
            value=value.value,
            step=1,
            on_change=lambda next_value: setattr(value, "value", next_value),
        ).build()

    from test_reactivity_runtime import FakeRenderer

    runtime = NativeRuntime(screen, FakeRenderer(), 260, 60)
    runtime.start()
    try:
        initial_frames = runtime.frame_count
        runtime.dispatch(pointer(EventType.POINTER_DOWN, 40, 20))
        runtime.dispatch(pointer(EventType.POINTER_MOTION, 110, 20))
        middle_value = value.value
        assert runtime.root.accessibility_range_value == middle_value
        assert runtime.frame_count > initial_frames
        runtime.dispatch(pointer(EventType.POINTER_MOTION, 210, 20))

        assert middle_value > 10
        assert value.value > middle_value
        assert runtime.dispatcher.has_capture
        interaction = runtime.root._slider_interaction_state
        runtime.advance_time(60)
        assert 1 < interaction.thumb_scale < 1.24
        assert runtime.root._slider_interaction_state is interaction
        runtime.dispatch(pointer(EventType.POINTER_UP, 210, 20))
        assert not runtime.dispatcher.has_capture
    finally:
        runtime.stop()


def test_slider_pointer_cancel_releases_drag_capture():
    from test_reactivity_runtime import FakeRenderer
    from yuktara_ui.native import NativeRuntime

    slider = Slider(value=10)
    runtime = NativeRuntime(slider.build, FakeRenderer(), 260, 60)
    runtime.start()
    try:
        runtime.dispatch(pointer(EventType.POINTER_DOWN, 40, 20))
        assert slider._dragging
        runtime.dispatch(pointer(EventType.POINTER_CANCEL, 40, 20))
        assert not slider._dragging
        assert not runtime.dispatcher.has_capture
    finally:
        runtime.stop()


def test_slider_thumb_animates_without_lagging_its_value():
    from test_reactivity_runtime import FakeRenderer
    from yuktara_ui.native import NativeRuntime

    slider = Slider(value=10, step=1)
    runtime = NativeRuntime(slider.build, FakeRenderer(), 260, 60)
    runtime.start()
    initial_frames = runtime.frame_count
    try:
        runtime.dispatch(pointer(EventType.POINTER_DOWN, 40, 20))
        dragged_value = slider.value
        assert slider._thumb_scale == 1

        runtime.advance_time(60)
        assert 1 < slider._thumb_scale < 1.24
        assert slider.value == dragged_value
        assert runtime.frame_count > initial_frames

        runtime.dispatch(pointer(EventType.POINTER_UP, 40, 20))
        runtime.advance_time(120)
        assert slider._thumb_scale == 1
    finally:
        runtime.stop()


def test_touch_slider_drag_does_not_scroll_its_parent():
    from yuktara_ui.native.layout import LayoutNode, Size

    slider = Slider(value=0, width=200)
    slider_node = slider.build()
    content = column(
        slider_node,
        LayoutNode("box", height=200, intrinsic_size=Size(200, 200)),
    )
    scroll = LayoutNode.scroll(content, width=220, height=60)
    layout(scroll, 220, 60)
    dispatcher = InputDispatcher(scroll)
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, 30, 20, source="touch"))
    dispatcher.dispatch(pointer(EventType.POINTER_MOTION, 180, 50, source="touch"))

    assert slider.value > 0
    assert scroll.scroll_y == 0


def test_slider_keyboard_arrows_home_end_and_disabled():
    slider = Slider(value=50, step=10)
    node = layout(slider.build(), 240, 28)
    dispatcher = InputDispatcher(node)
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, 120, 14))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, 120, 14))
    dispatcher.dispatch(key(KEY_RIGHT))
    assert slider.value == 60
    dispatcher.dispatch(key(KEY_HOME))
    assert slider.value == 0
    dispatcher.dispatch(key(KEY_END))
    assert slider.value == 100
    locked = Slider(20, disabled=True).build()
    assert locked.on_pointer_down is None
    assert locked.on_key_down is None
    assert locked.accessibility_actions == ()
    assert locked.focus_ring_color is None
    assert locked.focus_ring_width == 0
    assert locked.on_focus is None
    assert locked.on_blur is None
    assert locked.blocks_touch_scroll is False


def test_slider_paints_track_fill_and_thumb():
    from test_ui_components import RecordingRenderer
    slider = Slider(value=50)
    node = layout(slider.build())
    renderer = RecordingRenderer()
    node.paint_callback(renderer, node)
    assert len([call for call in renderer.calls if call[0] == "rect"]) == 3
    assert any(call[0] == "stroke" for call in renderer.calls)


def test_slider_validates_range_step_and_width():
    with pytest.raises(ValueError):
        Slider(minimum=5, maximum=5)
    with pytest.raises(ValueError):
        Slider(step=0)
    with pytest.raises(ValueError):
        Slider(width=20)
    with pytest.raises(ValueError):
        Slider(value=101)


def test_tabs_select_panel_and_keyboard_navigation():
    changes = []
    tabs = Tabs((TabItem("General", "general panel"), TabItem("Advanced", "advanced panel")),
                on_change=changes.append)
    root = tabs.build()
    assert root.children[1].accessibility_role == "tabpanel"
    assert root.children[1].children[0].text == "general panel"
    tablist = root.children[0]
    node = tablist.children[1]
    layout(root, 400, 160)
    dispatcher = InputDispatcher(root)
    click(dispatcher, root, node.bounds.x + 4, node.bounds.y + 4)
    assert tabs.value == "Advanced"
    assert root.children[1].accessibility_role == "tabpanel"
    assert root.children[1].children[0].text == "advanced panel"
    assert node.accessibility_selected is True
    assert changes == ["Advanced"]
    dispatcher.dispatch(key(KEY_LEFT))
    assert tabs.value == "General"


def test_tabs_use_one_roving_focus_stop_and_start_from_selected_tab():
    tabs = Tabs(
        (
            TabItem("One"),
            TabItem("Two"),
            TabItem("Unavailable", disabled=True),
            TabItem("Three"),
        ),
        value="Two",
    )
    root = layout(column(TextField("before"), tabs.build(), TextField("after")))
    dispatcher = InputDispatcher(root)
    before, tabs_root, after = root.children
    tablist = tabs_root.children[0]
    one, two, unavailable, three = tablist.children

    dispatcher.dispatch(key(9))
    assert dispatcher.focused is before
    dispatcher.dispatch(key(9))
    assert dispatcher.focused is tablist
    assert two.accessibility_focused is True
    assert two.focus_visible is True
    assert one.accessibility_focused is False

    dispatcher.dispatch(key(KEY_RIGHT))
    assert tabs.value == "Three"
    assert dispatcher.focused is tablist
    assert three.accessibility_focused is True
    assert three.focus_visible is True
    assert two.focus_visible is False
    assert unavailable.accessibility_disabled is True

    dispatcher.dispatch(key(9))
    assert dispatcher.focused is after
    assert all(not node.accessibility_focused for node in tablist.children)

    dispatcher.dispatch(key(9, MOD_SHIFT))
    assert dispatcher.focused is tablist
    assert three.focus_visible is True


def test_tabs_support_widget_content_and_disabled_tabs():
    tabs = Tabs((TabItem("One", TextField("text")), TabItem("Two", "two", disabled=True)))
    root = tabs.build()
    assert root.children[1].accessibility_role == "tabpanel"
    assert root.children[1].children[0].accessibility_role == "textbox"
    assert root.children[0].children[1].on_click is None
    with pytest.raises(ValueError):
        Tabs(("A", "A"))
    with pytest.raises(ValueError):
        Tabs(("A",), value="B")


@pytest.mark.parametrize(
    "theme",
    [
        NativeTheme.for_palette("teal", "light"),
        NativeTheme.for_palette("teal", "dark"),
        NativeTheme.for_palette("blue", "light"),
        NativeTheme.for_palette("blue", "dark"),
    ],
)
def test_dropdown_and_segmented_control_use_semantic_selection_surfaces(theme):
    dropdown = Dropdown(("One", "Two"), value="One", theme=theme)
    options = dropdown._option_nodes()
    assert options[0].background == theme.surface_container
    assert options[1].background == theme.surface

    segmented = SegmentedControl(("One", "Two"), theme=theme).build()
    assert segmented.background == theme.surface_container
    assert segmented.children[0].background == theme.surface
    assert segmented.children[1].background == theme.surface_container


def test_segmented_control_selects_mutually_exclusive_option():
    changes = []
    control = SegmentedControl(("Day", "Week", "Month"), value="Day", on_change=changes.append)
    root = layout(control.build(), 360, 60)
    dispatcher = InputDispatcher(root)
    target = root.children[1]
    click(dispatcher, root, target.bounds.x + 5, target.bounds.y + 5)
    assert control.value == "Week"
    assert target.accessibility_selected is True
    assert changes == ["Week"]
    dispatcher.dispatch(key(KEY_RIGHT))
    assert control.value == "Month"


def test_segmented_control_uses_one_roving_keyboard_tab_stop():
    control = SegmentedControl(("Day", "Week", "Month"), value="Day")
    root = layout(column(TextField("before"), control.build(), TextField("after")))
    dispatcher = InputDispatcher(root)
    before, segmented_root, after = root.children

    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, before.bounds.x + 4, before.bounds.y + 4))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, before.bounds.x + 4, before.bounds.y + 4))
    dispatcher.dispatch(key(9))
    assert dispatcher.focused is segmented_root

    dispatcher.dispatch(key(KEY_RIGHT))
    assert control.value == "Week"
    assert segmented_root.children[1].accessibility_focused is True
    assert segmented_root.children[0].accessibility_focused is False

    dispatcher.dispatch(key(9))
    assert dispatcher.focused is after
    dispatcher.dispatch(key(9, MOD_SHIFT))
    assert dispatcher.focused is segmented_root


def test_segmented_control_keyboard_focus_ring_tracks_active_option():
    control = SegmentedControl(("Day", "Week", "Month"), value="Day")
    root = layout(column(TextField("before"), control.build(), TextField("after")))
    dispatcher = InputDispatcher(root)
    before, segmented_root, after = root.children

    dispatcher.dispatch(key(9))
    assert dispatcher.focused is before
    dispatcher.dispatch(key(9))
    assert dispatcher.focused is segmented_root
    assert segmented_root.children[0].accessibility_focused is True
    assert segmented_root.children[0].focus_visible is True

    dispatcher.dispatch(key(KEY_RIGHT))
    assert segmented_root.children[0].focus_visible is False
    assert segmented_root.children[1].accessibility_focused is True
    assert segmented_root.children[1].focus_visible is True

    dispatcher.dispatch(key(9))
    assert dispatcher.focused is after
    assert all(not node.accessibility_focused for node in segmented_root.children)


def test_segmented_control_uses_shared_insets_and_centered_selection_surface():
    from yuktara_ui.native import NativeTheme

    theme = NativeTheme()
    root = SegmentedControl(("Day", "Week"), theme=theme).build()
    option = root.children[0]

    assert option.padding.top == option.padding.bottom == 12
    assert option.padding.left == option.padding.right == 16
    assert option.text_vertical_align == "center"
    assert option.fit_background_to_content is True


def test_segmented_control_validation_and_disabled_state():
    with pytest.raises(ValueError):
        SegmentedControl(())
    with pytest.raises(ValueError):
        SegmentedControl(("A", "A"))
    with pytest.raises(ValueError):
        SegmentedControl(("A", "B"), value="C")
    locked = SegmentedControl(("A", "B"), disabled=True).build()
    assert all(node.on_click is None for node in locked.children)


def test_accessibility_tree_includes_new_control_semantics():
    root = layout(column(
        TextField(placeholder="Email"),
        Slider(value=25, label="Zoom"),
        Dropdown(("A", "B")),
        SegmentedControl(("A", "B")),
    ))
    semantics = build_accessibility_tree(root)
    roles = [node.role for node in semantics.children]
    assert roles == ["textbox", "slider", "group", "radiogroup"]
    assert semantics.children[0].label == "Email"
    assert semantics.children[1].value == "25"


def test_native_runtime_repaints_while_dragging_slider():
    from yuktara_ui.native.runtime import NativeRuntime

    class Renderer:
        def __init__(self):
            self.frames = 0

        def clear(self, _color):
            self.frames += 1

        def draw_rect(self, *_args, **_kwargs):
            pass

        def draw_stroke_rect(self, *_args, **_kwargs):
            pass

        def draw_text(self, *_args, **_kwargs):
            pass

    slider = Slider(value=10, step=5, width=240)
    root = slider.build()
    renderer = Renderer()
    runtime = NativeRuntime(lambda: root, renderer, 240, 28)
    runtime.start()
    initial_frames = runtime.frame_count
    runtime.dispatch(pointer(EventType.POINTER_DOWN, 40, 14))
    runtime.dispatch(pointer(EventType.POINTER_MOTION, 190, 14))
    assert slider.value > 10
    assert runtime.frame_count > initial_frames
    runtime.dispatch(pointer(EventType.POINTER_UP, 190, 14))
    runtime.stop()


def test_dropdown_active_option_highlight_and_focus_returns_to_trigger():
    dropdown = Dropdown(("First", "Second", "Third"))
    root = layout(dropdown.build(), 280, 180)
    dispatcher = InputDispatcher(root)
    header = root.children[0]
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, 8, 8))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, 8, 8))
    dispatcher.dispatch(key(KEY_DOWN))
    active = root.children[2]
    assert active.accessibility_focused is True
    assert active.accessibility_selected is False
    dispatcher.dispatch(key(KEY_RETURN))
    assert dropdown.value == "Second"
    assert dropdown.is_open is False
    dispatcher.dispatch(key(KEY_DOWN))
    assert dispatcher.focused is header
    assert dropdown.is_open is True


def test_focused_state_is_exposed_in_accessibility_snapshot():
    field = TextField(placeholder="Account email")
    node = layout(field.build())
    dispatcher = InputDispatcher(node)
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, 20, 18))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, 20, 18))
    semantic = build_accessibility_tree(node)
    assert semantic.focused is True
    dispatcher.reset()
    assert build_accessibility_tree(node).focused is False


def test_mouse_focused_radio_keeps_semantics_without_keyboard_focus_ring():
    from yuktara_ui.native import RadioGroup

    group = RadioGroup(("Developer", "Admin"), value="Developer", direction="row")
    root = layout(group.build())
    dispatcher = InputDispatcher(root)
    admin = root.children[1]
    x = admin.bounds.x + admin.bounds.width / 2
    y = admin.bounds.y + admin.bounds.height / 2

    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, x, y))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, x, y))

    assert root.children[1].accessibility_selected is True
    assert root.children[0].accessibility_selected is False
    assert admin.accessibility_selected is True
    assert dispatcher.focused is root
    assert root.accessibility_focused is False
    assert admin.accessibility_focused is True
    assert admin.focus_visible is False

    dispatcher.dispatch(key(KEY_RIGHT))
    assert dispatcher.focused is root
    assert root.children[0].accessibility_selected is True
    assert root.children[0].accessibility_focused is True
    assert root.children[0].focus_visible is True
    assert admin.focus_visible is False


def test_mouse_focused_button_does_not_show_keyboard_focus_ring():
    from yuktara_ui.native import Button

    node = layout(Button("Save").build())
    dispatcher = InputDispatcher(node)
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, 20, 20))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, 20, 20))

    assert node.accessibility_focused is True
    assert node.focus_visible is False

    dispatcher.dispatch(key(KEY_RETURN))
    assert node.focus_visible is True


def test_focused_button_can_be_activated_with_enter_and_space():
    from yuktara_ui.native import Button

    calls = []
    node = layout(Button("Run", on_click=lambda _event: calls.append("run")).build())
    dispatcher = InputDispatcher(node)
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, 12, 12))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, 12, 12))
    dispatcher.dispatch(key(KEY_RETURN))
    dispatcher.dispatch(key(32))
    assert calls == ["run", "run", "run"]


def test_text_field_backspace_and_delete_remove_whole_grapheme_clusters():
    from yuktara_ui.native.text import previous_grapheme_boundary

    value = "A e\u0301👍🏽👨‍👩‍👧‍👦"
    field = TextField(value)
    node = layout(field.build())
    dispatcher = InputDispatcher(node)
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, 450, 20))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, 450, 20))
    dispatcher.dispatch(key(KEY_BACKSPACE))
    assert field.value == "A e\u0301👍🏽"
    dispatcher.dispatch(key(KEY_BACKSPACE))
    assert field.value == "A e\u0301"

    field = TextField("e\u0301x")
    node = layout(field.build())
    dispatcher = InputDispatcher(node)
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, 8, 20))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, 8, 20))
    dispatcher.dispatch(key(KEY_HOME))
    dispatcher.dispatch(key(KEY_RIGHT))
    dispatcher.dispatch(key(127))
    assert field.value == "e\u0301"


def test_text_field_drag_selection_tracks_pointer_capture():
    field = TextField("abcdef")
    node = layout(field.build())
    dispatcher = InputDispatcher(node)
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, 12, 20))
    dispatcher.dispatch(InputEvent(EventType.POINTER_MOTION,
                                   pointer=PointerEvent(x=45, y=20, buttons=1)))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, 45, 20))
    assert field.selection[0] == 0
    assert field.selection[1] > 0
    assert node.text_selection == field.selection


class MemoryClipboard:
    def __init__(self, text=""):
        self.text = text

    def get_text(self):
        return self.text

    def set_text(self, text):
        self.text = text


def test_text_field_copy_cut_and_paste_use_injected_clipboard():
    clipboard = MemoryClipboard()
    field = TextField("Yuktara UI", clipboard=clipboard)
    node = layout(field.build())
    dispatcher = InputDispatcher(node)
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, 10, 20))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, 10, 20))
    dispatcher.dispatch(key(KEY_HOME))
    dispatcher.dispatch(key(KEY_END, MOD_SHIFT))
    dispatcher.dispatch(key(ord("c"), MOD_CTRL))
    assert clipboard.text == "Yuktara UI"
    dispatcher.dispatch(key(ord("x"), MOD_CTRL))
    assert field.value == ""
    dispatcher.dispatch(key(ord("v"), MOD_CTRL))
    assert field.value == "Yuktara UI"


def test_ctrl_v_without_clipboard_does_not_delete_existing_selection():
    field = TextField("keep me")
    node = layout(field.build())
    dispatcher = InputDispatcher(node)
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, 10, 20))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, 10, 20))
    dispatcher.dispatch(key(KEY_HOME))
    dispatcher.dispatch(key(KEY_END, MOD_SHIFT))
    dispatcher.dispatch(key(ord("v"), MOD_CTRL))
    assert field.value == "keep me"


def test_text_field_uses_font_family_and_disables_drag_handlers_when_disabled():
    node = TextField("hello", font_family="Noto Sans", disabled=True).build()
    assert node.font_family == "Noto Sans"
    assert node.on_pointer_move is None
    assert node.on_pointer_down is None


def test_text_selection_and_caret_are_painted_from_cluster_geometry():
    from test_ui_components import RecordingRenderer
    from yuktara_ui.native.rendering import LayoutTreePainter
    from yuktara_ui.native.text import TextMeasurer
    from test_text_measurement import FakeSkia

    field = TextField("A😀B")
    node = field.build()
    LayoutEngine(TextMeasurer(FakeSkia)).layout(node, Rect(0, 0, 240, 40))
    field._focus()
    field.anchor, field.cursor = 1, 2
    field._sync_node()
    renderer = RecordingRenderer()
    LayoutTreePainter(renderer).paint(node)
    rects = [call for call in renderer.calls if call[0] == "rect"]
    text_calls = [i for i, call in enumerate(renderer.calls) if call[0] == "text"]
    assert len(rects) >= 3  # field background, selection fill, insertion caret
    assert text_calls
    assert renderer.calls.index(rects[-1]) > text_calls[-1]


def test_text_field_focus_activates_and_blur_deactivates_platform_text_input():
    class HostServices(MemoryClipboard):
        def __init__(self):
            super().__init__()
            self.calls = []

        def start_text_input(self):
            self.calls.append("start")

        def stop_text_input(self):
            self.calls.append("stop")

    services = HostServices()
    field = TextField(clipboard=services)
    node = field.build()
    field._focus()
    field._blur()
    assert services.calls == ["start", "stop"]


def test_dropdown_uses_runtime_overlay_manager_for_floating_menu():
    changes = []
    manager = OverlayManager()
    dropdown = Dropdown(
        ("Daily", "Weekly", "Monthly"),
        value="Daily",
        on_change=changes.append,
    ).attach_overlay_manager(manager)
    root = layout(dropdown.build(), 480, 360)
    dispatcher = InputDispatcher(root, overlays=manager)
    header = root.children[0]

    click(dispatcher, root, header.bounds.x + 8, header.bounds.y + 8)

    assert dropdown.is_open is True
    assert header.accessibility_expanded is True
    assert len(root.children) == 1
    assert len(manager.entries) == 1
    assert manager.top.kind == "popover"
    manager.layout(LayoutEngine(), 480, 360)

    option_list = manager.top.node.children[0].children[0]
    option = option_list.children[1]
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, option.bounds.x + 8, option.bounds.y + 8))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, option.bounds.x + 8, option.bounds.y + 8))

    assert dropdown.value == "Weekly"
    assert dropdown.is_open is False
    assert header.accessibility_expanded is False
    assert manager.entries == ()
    assert changes == ["Weekly"]


def test_dropdown_overlay_dismisses_on_outside_click_and_escape():
    manager = OverlayManager()
    dropdown = Dropdown(("A", "B", "C")).attach_overlay_manager(manager)
    root = layout(dropdown.build(), 480, 360)
    dispatcher = InputDispatcher(root, overlays=manager)
    header = root.children[0]

    click(dispatcher, root, header.bounds.x + 8, header.bounds.y + 8)
    assert dropdown.is_open is True
    dispatcher.dispatch(pointer(EventType.POINTER_DOWN, 450, 330))
    dispatcher.dispatch(pointer(EventType.POINTER_UP, 450, 330))
    assert dropdown.is_open is False
    assert manager.entries == ()

    click(dispatcher, root, header.bounds.x + 8, header.bounds.y + 8)
    assert dropdown.is_open is True
    dispatcher.dispatch(key(KEY_ESCAPE))
    assert dropdown.is_open is False
    assert manager.entries == ()


def test_dropdown_overlay_supports_keyboard_navigation_and_keeps_focus():
    manager = OverlayManager()
    dropdown = Dropdown(("A", "B", "C"), value="A").attach_overlay_manager(manager)
    root = layout(dropdown.build(), 480, 360)
    dispatcher = InputDispatcher(root, overlays=manager)
    header = root.children[0]

    click(dispatcher, root, header.bounds.x + 8, header.bounds.y + 8)
    assert dispatcher.focused is header
    dispatcher.dispatch(key(KEY_DOWN))
    dispatcher.dispatch(key(KEY_RETURN))

    assert dropdown.value == "B"
    assert dropdown.is_open is False
    assert manager.entries == ()
    dispatcher._normalize_focus()
    assert dispatcher.focused is header


def test_dropdown_can_attach_or_detach_overlay_manager_while_open():
    manager = OverlayManager()
    dropdown = Dropdown(("A", "B"))
    root = layout(dropdown.build(), 480, 360)
    dropdown._set_open(True)
    assert len(root.children) == 3

    dropdown.attach_overlay_manager(manager)
    assert dropdown.is_open is True
    assert len(root.children) == 1
    assert len(manager.entries) == 1

    dropdown.attach_overlay_manager(None)
    assert dropdown.is_open is True
    assert len(root.children) == 3
    assert manager.entries == ()


def test_dropdown_keyboard_navigation_scrolls_active_option_into_view():
    options = tuple(f"Option {index}" for index in range(12))
    manager = OverlayManager()
    dropdown = Dropdown(options).attach_overlay_manager(manager)
    root = layout(dropdown.build(), 480, 360)
    dispatcher = InputDispatcher(root, overlays=manager)
    header = root.children[0]
    engine = LayoutEngine()

    click(dispatcher, root, header.bounds.x + 8, header.bounds.y + 8)
    manager.layout(engine, 480, 360)
    scroll = dropdown._overlay_scroll_node
    assert scroll is not None
    assert scroll.max_scroll_y > 0
    assert scroll.scroll_y == 0

    for _ in range(9):
        dispatcher.dispatch(key(KEY_DOWN))
        manager.layout(engine, 480, 360)

    active = dropdown._overlay_option_nodes[dropdown._active_index]
    assert scroll.scroll_y > 0
    assert active.bounds.y >= scroll.content_bounds.y
    assert active.bounds.bottom <= scroll.content_bounds.bottom



def test_selection_controls_use_shared_focus_and_accessibility_state():
    theme = NativeTheme()
    checkbox = Checkbox("Accept terms", theme=theme).build()
    switch = Switch("Enable sync", theme=theme).build()
    segmented = SegmentedControl(("Day", "Week"), theme=theme)
    segmented_root = segmented.build()

    assert checkbox.focus_ring_color == theme.focus
    assert checkbox.focus_ring_width == 2
    switch_track = switch.children[0]
    assert switch_track.focus_ring_color == theme.focus
    assert switch_track.accessibility_hint == "Toggle setting"
    assert segmented_root.focus_ring_color == theme.focus
    assert segmented_root.accessibility_value == "Day"
    assert segmented_root.accessibility_disabled is False

    segmented._select("Week")
    assert segmented_root.accessibility_value == "Week"


def test_selection_controls_suppress_focus_rings_when_disabled():
    theme = NativeTheme()
    checkbox = Checkbox("Locked", checked=False, disabled=True, theme=theme)
    checkbox_node = checkbox.build()
    checkbox._toggle()
    assert checkbox.checked is False
    assert checkbox_node.accessibility_disabled is True
    assert checkbox_node.focus_ring_color is None

    switch = Switch("Locked", disabled=True, theme=theme)
    switch_root = switch.build()
    switch._toggle()
    assert switch.checked is False
    assert switch_root.children[0].accessibility_disabled is True
    assert switch_root.children[0].focus_ring_color is None

    segmented = SegmentedControl(("A", "B"), disabled=True, theme=theme)
    root = segmented.build()
    segmented._select("B")
    assert segmented.value == "A"
    assert root.accessibility_disabled is True


def test_slider_uses_shared_keyboard_focus_ring():
    theme = NativeTheme()
    slider = Slider(value=25, theme=theme).build()
    assert slider.focus_ring_color == theme.focus
    assert slider.focus_ring_width == 2


def test_disabled_date_picker_disables_entire_trigger_group():
    from datetime import date

    picker = DatePicker(value=date(2026, 12, 3), disabled=True)
    root = picker.build()
    trigger = root.children[0]
    field, icon = trigger.children

    assert trigger.accessibility_disabled is True
    assert trigger.on_click is None
    assert trigger.on_key_down is None
    assert trigger.focus_ring_color is None
    assert trigger.focus_ring_width == 0
    assert field.accessibility_disabled is True
    assert icon.accessibility_disabled is True
    assert icon.on_click is None


def test_date_picker_and_calendar_share_focus_and_validation_semantics():
    from datetime import date

    theme = NativeTheme()
    picker = DatePicker(
        value=date(2026, 12, 3),
        label="Start date",
        error_text="Choose an available date",
        theme=theme,
    )
    root = picker.build()
    trigger = root.children[1]
    assert trigger.focus_ring_color == theme.focus
    assert trigger.focus_ring_width == 2
    assert trigger.accessibility_invalid is True
    assert trigger.accessibility_hint == "Choose an available date"

    calendar = Calendar(value=date(2026, 12, 3), theme=theme).build()
    assert calendar.focus_ring_color == theme.focus
    assert calendar.focus_ring_width == 2
    days = calendar.children[2]
    assert all(
        child.children[0].focus_ring_color == theme.focus
        for child in days.children
    )
