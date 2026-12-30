from yuktara.theme import dp
import pytest

from components.gestures import (
    Dismissible, Draggable, Focusable, HorizontalPager, Hoverable, PullToRefresh,
    Reorderable, ScrollContainer, SwipeToDismiss, SwipeToReveal, TouchTarget, VerticalPager,
    Zoomable,
)
from components.lists import ReorderableList, SwipeableListItem
from compose.modifier import Modifier
from integrations.dispatcher import InputDispatcher, SDLK_RETURN, SDLK_RIGHT, SDLK_TAB, SDLK_UP
from integrations.events import EventType, InputEvent, KeyEvent, PointerEvent
from layout import LayoutEngine, LayoutNode, Rect


def mount(widget):
    root = widget.build()
    LayoutEngine().layout(root, Rect(0, 0, 200, 100))
    return InputDispatcher(root)


def press(dispatcher, code):
    dispatcher.dispatch(InputEvent(EventType.KEY_DOWN, key=KeyEvent(code, code, 0)))


def pointer(dispatcher, kind, x, y, source="touch"):
    return dispatcher.dispatch(InputEvent(kind, pointer=PointerEvent(x, y, source=source)))


def drag(dispatcher, dx, dy, *, cancel=False, source="touch"):
    pointer(dispatcher, EventType.POINTER_DOWN, 100, 40, source)
    pointer(dispatcher, EventType.POINTER_MOTION, 100 + dx, 40 + dy, source)
    end = EventType.POINTER_CANCEL if cancel else EventType.POINTER_UP
    pointer(dispatcher, end, 100 + dx, 40 + dy, source)
    assert not dispatcher.has_capture


def test_swipe_cancels_nested_press_and_preserves_taps():
    log = []
    child = Modifier().pointer_input(on_cancel=lambda e: log.append(e.type)).apply(
        LayoutNode.box(width=200, height=100, on_click=lambda _: log.append("tap"))
    )
    dispatcher = mount(SwipeToDismiss(child, lambda: log.append("dismiss")))
    drag(dispatcher, 2, 1)
    drag(dispatcher, 90, 1, cancel=True)
    drag(dispatcher, -40, 0)
    drag(dispatcher, -120, 0)
    assert log == ["tap", *([EventType.POINTER_CANCEL] * 3), "dismiss"]


def test_vertical_scroll_wins_over_horizontal_swipe():
    row = SwipeToDismiss(LayoutNode.box(width=200, height=300), lambda: pytest.fail("dismissed"))
    dispatcher = mount(ScrollContainer(row, modifier=Modifier().height(dp(100))))
    drag(dispatcher, 1, -64)
    assert dispatcher.root.scroll_y == 64


def test_pull_refresh_requires_top_threshold_and_release():
    calls = []
    scroll = ScrollContainer(LayoutNode.box(width=200, height=400), modifier=Modifier().height(dp(100))).build()
    dispatcher = mount(PullToRefresh(scroll, lambda: calls.append(True)))
    scroll.scroll_y = 100
    drag(dispatcher, 0, 80)
    assert scroll.scroll_y == 20
    scroll.scroll_y = 0
    drag(dispatcher, 0, 40)
    drag(dispatcher, 0, 80, cancel=True)
    assert calls == []
    drag(dispatcher, 0, 80)
    assert calls == [True]


def test_drag_accumulates_and_reset_rolls_back_preview():
    calls = []
    child = LayoutNode.box(width=100, height=100)
    dispatcher = mount(Draggable(child, axis="horizontal", on_drop=lambda *xy: calls.append(xy)))
    drag(dispatcher, 50, 20, source="mouse")
    pointer(dispatcher, EventType.POINTER_DOWN, 100, 40)
    pointer(dispatcher, EventType.POINTER_MOTION, 130, 40)
    engine = LayoutEngine()
    engine.layout(dispatcher.root, Rect(0, 0, 200, 100))
    assert child.bounds.x == 80
    dispatcher.reset()
    engine.layout(dispatcher.root, Rect(0, 0, 200, 100))
    assert child.bounds.x == 50
    assert calls == [(50, 0)]


def test_reveal_action_can_be_clicked_and_closed():
    calls = []
    action = LayoutNode.box(on_click=lambda _: calls.append("action"))
    dispatcher = mount(SwipeToReveal(LayoutNode.box(), action, on_change=calls.append))
    assert len(dispatcher.root.children) == 1
    drag(dispatcher, -70, 0)
    LayoutEngine().layout(dispatcher.root, Rect(0, 0, 200, 100))
    assert action.bounds.x == 112
    pointer(dispatcher, EventType.POINTER_DOWN, 160, 40)
    pointer(dispatcher, EventType.POINTER_UP, 160, 40)
    drag(dispatcher, 75, 0)
    assert calls == [True, "action", False]
    assert len(dispatcher.root.children) == 1


@pytest.mark.parametrize("pager,delta", [(HorizontalPager, (-75, 0)), (VerticalPager, (0, -75))])
def test_pager_moves_one_page_per_swipe_and_stops_at_edges(pager, delta):
    calls = []
    dispatcher = mount(pager(["One", "Two"], on_change=calls.append))
    drag(dispatcher, *delta, cancel=True)
    drag(dispatcher, *delta)
    drag(dispatcher, *delta)
    assert calls == [1]
    assert dispatcher.root.children[0].text == "Two"
    assert dispatcher.root.accessibility_value == "2 of 2"


def test_keyboard_paging_and_invalid_configuration():
    dispatcher = mount(HorizontalPager(["One", "Two"]))
    for code in (SDLK_TAB, SDLK_RIGHT):
        press(dispatcher, code)
    assert dispatcher.root.children[0].text == "Two"
    with pytest.raises(ValueError):
        HorizontalPager([]).build()
    with pytest.raises(ValueError):
        SwipeToDismiss("Item", lambda: None, threshold=float("nan")).build()


def test_drag_handle_moves_item_and_retains_keyboard_focus():
    moves = []
    dispatcher = mount(Reorderable(["Alpha", "Beta"], on_move=lambda *pair: moves.append(pair)))
    first, second = dispatcher.root.children
    handle = first.children[-1]
    x, y = handle.bounds.x + 10, handle.bounds.y + 10
    pointer(dispatcher, EventType.POINTER_DOWN, x, y)
    pointer(dispatcher, EventType.POINTER_MOTION, x, y + 50)
    pointer(dispatcher, EventType.POINTER_UP, x, y + 50)
    assert dispatcher.root.children[0] is second
    assert dispatcher.focused is handle
    press(dispatcher, SDLK_UP)
    assert dispatcher.root.children[0] is first
    assert moves == [(0, 1), (1, 0)]


def test_zoom_resizes_content_clamps_pan_and_resets():
    child = LayoutNode.box()
    changes = []
    dispatcher = mount(Zoomable(child, max_zoom=2, on_change=changes.append))
    pointer(dispatcher, EventType.POINTER_DOWN, 100, 40, "mouse")
    dispatcher.dispatch(InputEvent(EventType.POINTER_UP, pointer=PointerEvent(100, 40, clicks=2)))
    drag(dispatcher, 300, -200)
    engine = LayoutEngine()
    engine.layout(dispatcher.root, Rect(0, 0, 200, 100))
    assert child.bounds == Rect(0, -100, 400, 200)
    press(dispatcher, ord("0"))
    engine.layout(dispatcher.root, Rect(0, 0, 200, 100))
    assert child.bounds == dispatcher.root.bounds
    assert changes == [2, 1]


def test_hover_focus_and_touch_target_preserve_activation():
    log = []
    target = TouchTarget("OK", lambda _: log.append("clicked"), "Accept")
    dispatcher = mount(Focusable(Hoverable(target, lambda v: log.append(("hover", v))),
                                  lambda v: log.append(("focus", v))))
    pointer(dispatcher, EventType.POINTER_MOTION, 100, 40, "mouse")
    pointer(dispatcher, EventType.POINTER_MOTION, 300, 40, "mouse")
    press(dispatcher, SDLK_TAB)
    press(dispatcher, SDLK_RETURN)
    dispatcher.reset()
    assert log == [("hover", True), ("hover", False), ("focus", True), "clicked", ("focus", False)]
    assert dispatcher.root.min_width == dispatcher.root.min_height == 44


def test_dismissible_has_keyboard_accessible_close_button():
    log = []
    dispatcher = mount(Dismissible("Notice", lambda: log.append("dismiss")))
    press(dispatcher, SDLK_TAB)
    press(dispatcher, SDLK_RETURN)
    assert log == ["dismiss"]


def test_every_gesture_has_a_concrete_gallery_preview():
    from components import gestures
    from components._catalog import CatalogComponent
    gallery = pytest.importorskip("examples.component_gallery")
    _component_preview = gallery._component_preview

    for name in gestures.__all__:
        assert not issubclass(getattr(gestures, name), CatalogComponent)
        root = _component_preview(name)
        LayoutEngine().layout(root, Rect(0, 0, 208, 112))


def test_detached_drag_is_canceled_without_a_drop():
    drops = []
    child = LayoutNode.box(width=200, height=100)
    dispatcher = mount(Draggable(child, on_drop=lambda *xy: drops.append(xy)))
    old = dispatcher.root
    pointer(dispatcher, EventType.POINTER_DOWN, 30, 40)
    pointer(dispatcher, EventType.POINTER_MOTION, 80, 40)
    dispatcher.update_root(LayoutNode.box())
    assert not dispatcher.has_capture
    pointer(dispatcher, EventType.POINTER_UP, 80, 40)
    LayoutEngine().layout(old, Rect(0, 0, 200, 100))
    assert child.bounds.x == 0
    assert drops == []


def test_list_items_preserve_tap_and_scroll_outside_the_handle():
    calls = []
    item = SwipeableListItem("Inbox", "Archive", on_click=lambda _: calls.append("tap"),
                             on_change=calls.append)
    dispatcher = mount(item)
    drag(dispatcher, 0, 0)
    drag(dispatcher, -65, 0)
    assert calls == ["tap", True]
    dispatcher = mount(ReorderableList(["One", "Two", "Three", "Four"], modifier=Modifier().height(dp(100))))
    drag(dispatcher, 0, -36)
    assert dispatcher.root.scroll_y == 36
