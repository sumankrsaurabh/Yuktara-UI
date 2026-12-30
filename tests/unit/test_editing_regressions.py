import ctypes

import pytest

from components.text_input import NumberField, SecureField, TextField
from components._keys import _KEY_HOME, _KEY_LEFT, _KEY_RIGHT, _MOD_SHIFT
from integrations.events import EventType, InputEvent, KeyEvent
from integrations.dispatcher import InputDispatcher
from integrations import sdl3_events as sdl


def commit(field, text):
    field._editor_node.on_text_input(InputEvent(EventType.TEXT_INPUT, text=text))


def shift(field, code):
    field._editor_node.on_key_down(InputEvent(EventType.KEY_DOWN, key=KeyEvent(code, code, _MOD_SHIFT)))


def test_number_selection_commits_one_value():
    changes = []
    field = NumberField(value="1.5", on_change=changes.append)
    field.build()
    field._editor_node.text_selection = (0, 3)
    commit(field, "2.75")
    assert changes == ["2.75"] and field.cursor == 4
    field._editor_node.text_selection = (1, 3)
    field._editing(InputEvent(EventType.TEXT_EDITING, text=".6"))
    field._editing(InputEvent(EventType.TEXT_EDITING, text=""))
    commit(field, ".6")
    assert changes == ["2.75", "2.65"] and field.cursor == 3


@pytest.mark.parametrize("text", ["--1", "1-2", "1.2.3", "1x2", "12345"])
def test_invalid_number_paste_is_atomic(text):
    changes = []
    field = NumberField(allow_negative=True, max_length=4, on_change=changes.append)
    field.build()
    commit(field, text)
    assert not changes and field.value == "" and field.cursor == 0
    for char in "-.5":
        commit(field, char)
    assert changes == ["-", "-.", "-.5"]


def test_selection_keeps_anchor_across_graphemes_and_reversal():
    field = TextField(value="a👩‍💻éb", cursor=1)
    field.build()
    shift(field, _KEY_RIGHT)
    shift(field, _KEY_RIGHT)
    assert field._selection_bounds() == (1, 6)
    shift(field, _KEY_LEFT)
    assert field._selection_bounds() == (1, 4)
    shift(field, _KEY_HOME)
    assert field._selection_bounds() == (0, 1)
    shift(field, _KEY_RIGHT)
    assert field._selection_bounds() == (1, 1)


def test_secret_is_not_exposed_in_accessibility_values():
    field = SecureField(value="secret")
    root = field.build()
    for node in (root, field._editor_node):
        assert "secret" not in (node.accessibility_value or "")
    commit(field, "x")
    assert "secret" not in field._editor_node.accessibility_value


def test_desktop_sdl_selection_and_composition_dispatch():
    field = NumberField(value="1.5")
    dispatcher = InputDispatcher(field.build())
    decoder = sdl.SDL3EventDecoder()

    def dispatch(raw):
        event = decoder.decode(bytes(raw).ljust(sdl.SDL_EVENT_SIZE, b"\0"))
        assert dispatcher.dispatch(event).handled

    dispatch(sdl._Keyboard(type=sdl.SDL_EVENT_KEY_DOWN, key=9, down=True))
    dispatch(sdl._Keyboard(type=sdl.SDL_EVENT_KEY_DOWN, key=ord("a"), mod=64, down=True))
    buffer = ctypes.create_string_buffer(b"2.75")
    address = ctypes.addressof(buffer)
    dispatch(sdl._TextEditing(type=sdl.SDL_EVENT_TEXT_EDITING, text=address, length=4))
    assert field.value == "1.5"
    dispatch(sdl._TextInput(type=sdl.SDL_EVENT_TEXT_INPUT, text=address))
    assert field.value == "2.75"


def test_read_only_allows_selection_without_mutating_text():
    field = TextField(value="AB", cursor=0, read_only=True)
    field.build()
    shift(field, _KEY_RIGHT)
    shift(field, _KEY_RIGHT)
    assert field._selection_bounds() == (0, 2)
    assert not field._editing(InputEvent(EventType.TEXT_EDITING, text="x"))
    commit(field, "C")
    assert field.value == field._editor_node.text == "AB"


def test_sdl_batch_keeps_text_when_the_next_poll_reuses_memory(monkeypatch):
    from integrations import SDL3Window

    window = SDL3Window("Input")
    monkeypatch.setattr(window, "_assert_open", lambda: None)
    data = ctypes.create_string_buffer(b"first")
    event = sdl._TextInput(type=sdl.SDL_EVENT_TEXT_INPUT, text=ctypes.addressof(data))
    values = iter([b"first", b"next", b""])

    def poll(pointer):
        data.value = next(values)
        ctypes.memmove(pointer, ctypes.byref(event), ctypes.sizeof(event))
        return bool(data.value)

    monkeypatch.setattr(window, "_bind", lambda *args: poll)
    assert [event.text for event in window.poll_input_events()] == ["first", "next"]
