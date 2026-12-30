"""Regression checks for shared control metrics, depth and animation state."""

from components._base import _animate_node_bg, _animate_node_border, _animate_spring
from compose.animations import AnimationClock, LocalAnimationClock
from layout import LayoutNode
from yuktara.theme import NativeTheme
from yuktara.ui import Button, Card, Dropdown, ElevatedCard, OutlinedCard, Text, TextField


def test_shared_label_and_control_metrics():
    theme = NativeTheme.light()
    label = Text("Title", role="label", theme=theme)
    assert label.text_line_height == theme.type_body_small_line_height
    assert Text("Title", role="headline", size="24sp").text_line_height < theme.type_h1_line_height
    assert Text("Title", role="headline", size="24sp", line_height="40sp").text_line_height == 40
    button = Button(lambda: None, "Save", theme=theme)
    selector = Dropdown(options=("One", "Two"), theme=theme)
    field = TextField(theme=theme)._input_node
    assert button.padding.left >= button.min_height - label.text_line_height
    assert selector.padding.left == field.padding.left == theme.space_4
    assert button.min_height == selector.min_height == field.min_height == theme.minimum_touch_target
    assert selector.shadow_elevation == 0


def test_button_padding_preserves_wider_sides_and_doubles_the_larger_vertical_inset():
    from yuktara.ui import ExtendedFloatingActionButton, PaddingValues, SegmentedButton

    custom = PaddingValues(top="6dp", bottom="10dp", left="4dp", right="28dp")
    button = Button(lambda: None, "Save", content_padding=custom)
    assert (button.padding.left, button.padding.right) == (20, 28)
    assert (button.padding.top, button.padding.bottom) == (6, 10)
    extended = ExtendedFloatingActionButton(lambda: None, "Create")
    segmented = SegmentedButton(options=("One", "Two"), value="One")
    for node in (extended, *segmented.children):
        assert min(node.padding.left, node.padding.right) >= 2 * max(node.padding.top, node.padding.bottom)


def test_only_outlined_and_selected_cards_need_a_stroke():
    raised = ElevatedCard(Text("Raised"))
    outlined = OutlinedCard(Text("Outlined"))
    selected = Card(Text("Selected"), selected=True)
    assert raised.shadow_elevation > 0 and raised.border_width == 0
    assert outlined.shadow_elevation == 0 and outlined.border_width == 1
    assert selected.border_width == 2


def test_fast_hover_exit_cancels_pending_feedback_before_first_frame():
    clock = AnimationClock()
    with LocalAnimationClock.provides(clock):
        button = Button(lambda: None, "Save")
        resting = button.background
        button.on_pointer_enter()
        button.on_pointer_leave()
        clock.tick(1)
        assert button.background == resting


def test_color_frames_skip_layout_and_reduced_motion_finishes_current_targets():
    clock = AnimationClock()
    node = LayoutNode.box(background=0xFF000000)
    positions = []
    with LocalAnimationClock.provides(clock):
        _animate_node_bg(node, 0xFFFFFFFF)
        _animate_node_border(node, 0xFF334455)
        clock.tick(0.04)
        assert not clock.last_tick_requires_layout
        assert node.background not in (0xFF000000, 0xFFFFFFFF)
        _animate_spring(node, "thumb", 0, 1, positions.append)
        clock.tick(0.01)
        clock.set_reduced_motion(True)
        assert node.background == 0xFFFFFFFF
        assert node.border_color == 0xFF334455
        assert positions[-1] == 1
        assert clock.tick(1) == 0
