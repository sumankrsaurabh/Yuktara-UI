from core.accessibility import build_accessibility_tree
from integrations.dispatcher import InputDispatcher, SDLK_RETURN, SDLK_TAB
from integrations.events import EventType, InputEvent, KeyEvent, PointerEvent
from layout import LayoutEngine, LayoutNode, Rect
from components.text_input import TextField


def _key(keycode, modifiers=0):
    return InputEvent(EventType.KEY_DOWN, key=KeyEvent(keycode, keycode, modifiers))


def _pointer(event_type, x, y):
    return InputEvent(event_type, pointer=PointerEvent(x=x, y=y))


def test_pointer_capture_sends_drag_to_original_target_and_suppresses_moved_click():
    moves = []
    clicks = []
    button = LayoutNode.box(
        width=40,
        height=30,
        accessibility_role="button",
        accessibility_label="Save",
        on_pointer_move=lambda event: moves.append(event.pointer.x),
        on_click=lambda _event: clicks.append("clicked"),
    )
    root = LayoutNode.column(button)
    LayoutEngine().layout(root, Rect(0, 0, 100, 60))
    dispatcher = InputDispatcher(root)

    dispatcher.dispatch(_pointer(EventType.POINTER_DOWN, 10, 10))
    assert dispatcher.has_capture
    moved = dispatcher.dispatch(_pointer(EventType.POINTER_MOTION, 80, 50))
    dispatcher.dispatch(_pointer(EventType.POINTER_UP, 80, 50))

    assert moved.target is button
    assert moves == [80]
    assert clicks == []
    assert not dispatcher.has_capture


def test_keyboard_focus_traversal_activation_and_semantic_snapshot():
    activated = []
    first = LayoutNode.box(
        width=40, height=30,
        accessibility_role="button", accessibility_label="First",
        on_click=lambda _event: activated.append("first"),
    )
    second = LayoutNode.box(
        width=40, height=30,
        accessibility_role="button", accessibility_label="Second",
        on_click=lambda _event: activated.append("second"),
    )
    root = LayoutNode.column(first, second)
    LayoutEngine().layout(root, Rect(0, 0, 100, 80))
    dispatcher = InputDispatcher(root)

    dispatcher.dispatch(_key(SDLK_TAB))
    assert dispatcher.focused is first
    dispatcher.dispatch(_key(SDLK_TAB))
    assert dispatcher.focused is second
    result = dispatcher.dispatch(_key(SDLK_RETURN))

    assert result.handled
    assert activated == ["second"]
    semantics = build_accessibility_tree(root)
    assert semantics is not None
    assert [child.label for child in semantics.children] == ["First", "Second"]


def test_text_field_keyboard_ring_tracks_keyboard_modality_only():
    root = TextField(label="Email", placeholder="name@example.com").build()
    LayoutEngine().layout(root, Rect(0, 0, 360, 100))
    dispatcher = InputDispatcher(root)
    editor = root._editor_node
    field = root._input_node

    dispatcher.dispatch(_key(SDLK_TAB))
    assert dispatcher.focused is editor
    assert editor.focus_visible is True
    assert field._focus_visibility_node is editor

    dispatcher.dispatch(_pointer(
        EventType.POINTER_DOWN,
        editor.bounds.x + 2,
        editor.bounds.y + 2,
    ))
    assert editor.focus_visible is False


def test_long_press_uses_injected_clock_and_suppresses_click():
    now = [0]
    actions = []
    target = LayoutNode.box(
        width=40,
        height=30,
        on_click=lambda _event: actions.append("click"),
        on_long_press=lambda _event: actions.append("long"),
    )
    LayoutEngine().layout(target, Rect(0, 0, 40, 30))
    dispatcher = InputDispatcher(target, clock_ns=lambda: now[0])

    dispatcher.dispatch(_pointer(EventType.POINTER_DOWN, 10, 10))
    now[0] = 600_000_000
    dispatcher.dispatch(_pointer(EventType.POINTER_UP, 10, 10))

    assert actions == ["long"]


def test_double_click_uses_normalized_pointer_click_count():
    actions = []
    target = LayoutNode.box(
        width=40,
        height=30,
        on_click=lambda _event: actions.append("click"),
        on_double_click=lambda _event: actions.append("double"),
    )
    LayoutEngine().layout(target, Rect(0, 0, 40, 30))
    dispatcher = InputDispatcher(target)

    for clicks in (1, 2):
        dispatcher.dispatch(InputEvent(
            EventType.POINTER_DOWN,
            pointer=PointerEvent(x=10, y=10, clicks=clicks),
        ))
        dispatcher.dispatch(InputEvent(
            EventType.POINTER_UP,
            pointer=PointerEvent(x=10, y=10, clicks=clicks),
        ))

    assert actions == ["click", "click", "double"]


def test_pointer_motion_beyond_slop_cancels_long_press():
    now = [0]
    actions = []
    target = LayoutNode.box(
        width=80,
        height=40,
        on_click=lambda _event: actions.append("click"),
        on_long_press=lambda _event: actions.append("long"),
    )
    LayoutEngine().layout(target, Rect(0, 0, 80, 40))
    dispatcher = InputDispatcher(target, clock_ns=lambda: now[0])
    dispatcher.dispatch(_pointer(EventType.POINTER_DOWN, 10, 10))
    now[0] = 600_000_000
    dispatcher.dispatch(_pointer(EventType.POINTER_MOTION, 20, 10))
    dispatcher.dispatch(_pointer(EventType.POINTER_UP, 10, 10))

    assert actions == ["click"]
