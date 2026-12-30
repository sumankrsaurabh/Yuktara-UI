from components.dropdown import Dropdown
from components.overlay_manager import OverlayManager
from compose.composition_local import LocalOverlayManager
from integrations.dispatcher import InputDispatcher, SDLK_DOWN, SDLK_ESCAPE, SDLK_RETURN, SDLK_TAB, SDLK_UP
from integrations.events import EventType, InputEvent, KeyEvent, PointerEvent
from layout import LayoutEngine, Rect


def press(dispatcher, code):
    dispatcher.dispatch(InputEvent(EventType.KEY_DOWN, key=KeyEvent(code, code, 0)))


def click(dispatcher, node):
    for event in (EventType.POINTER_DOWN, EventType.POINTER_UP):
        dispatcher.dispatch(InputEvent(event, pointer=PointerEvent(node.bounds.x + 10, node.bounds.y + 10)))


def setup_dropdown(searchable=True):
    changes = []
    overlays = OverlayManager()
    dropdown = Dropdown(
        options=("Apple", "Apricot", "Blueberry", "Blackberry") + tuple(map(str, range(1000))),
        searchable=searchable, on_change=changes.append,
    )
    with LocalOverlayManager.provides(overlays):
        trigger = dropdown.build()
    engine = LayoutEngine()
    engine.layout(trigger, Rect(0, 0, 240, 48))
    dispatcher = InputDispatcher(trigger, overlays)
    return dispatcher, trigger, overlays, engine, changes


def test_keyboard_search_filter_and_select():
    dispatcher, trigger, overlays, engine, changes = setup_dropdown()
    press(dispatcher, SDLK_TAB)
    press(dispatcher, SDLK_RETURN)
    overlays.layout(engine, 640, 480)
    menu = overlays.top.node
    assert dispatcher.focused is menu.children[0]._editor_node
    assert 0 < len(menu.children[1].children) < 10
    dispatcher.dispatch(InputEvent(EventType.TEXT_INPUT, text="BL"))
    overlays.layout(engine, 640, 480)
    assert [row.accessibility_label for row in menu.children[1].children] == ["Blueberry", "Blackberry"]
    press(dispatcher, SDLK_DOWN)
    press(dispatcher, SDLK_DOWN)
    press(dispatcher, SDLK_RETURN)
    assert changes == ["Blackberry"]
    assert dispatcher.focused is trigger
    assert not trigger.accessibility_expanded
    assert overlays.top is None


def test_pointer_open_submit_and_escape_with_no_matches():
    dispatcher, trigger, overlays, engine, changes = setup_dropdown()
    click(dispatcher, trigger)
    overlays.layout(engine, 640, 480)
    click(dispatcher, overlays.top.node.children[0]._editor_node)
    dispatcher.dispatch(InputEvent(EventType.TEXT_INPUT, text="xyz"))
    overlays.layout(engine, 640, 480)
    assert overlays.top.node.children[-1].text == "No matching options"
    press(dispatcher, SDLK_RETURN)
    assert not changes
    press(dispatcher, SDLK_ESCAPE)
    assert dispatcher.focused is trigger
    assert overlays.top is None
    click(dispatcher, trigger)
    dispatcher.dispatch(InputEvent(EventType.TEXT_INPUT, text="apr"))
    press(dispatcher, SDLK_RETURN)
    assert changes == ["Apricot"]
    assert dispatcher.focused is trigger


def test_standard_dropdown_pointer_selection():
    dispatcher, trigger, overlays, engine, changes = setup_dropdown(False)
    click(dispatcher, trigger)
    overlays.layout(engine, 640, 480)
    click(dispatcher, overlays.top.node.children[0].children[1])
    assert changes == ["Apricot"]
    assert dispatcher.focused is trigger


def test_arrow_navigation_reaches_rows_beyond_the_viewport_and_wraps():
    dispatcher, trigger, overlays, engine, changes = setup_dropdown()
    click(dispatcher, trigger)
    overlays.layout(engine, 640, 480)
    viewport = overlays.top.node.children[-1]
    press(dispatcher, SDLK_UP)
    assert dispatcher.focused.accessibility_label == "999"
    assert viewport.scroll_y == viewport.max_scroll_y
    for _ in range(14):
        press(dispatcher, SDLK_DOWN)
        assert viewport.bounds.y <= dispatcher.focused.bounds.y
        assert dispatcher.focused.bounds.bottom <= viewport.bounds.bottom
    assert len(viewport.children) < 10
    press(dispatcher, SDLK_RETURN)
    assert changes == ["9"]
