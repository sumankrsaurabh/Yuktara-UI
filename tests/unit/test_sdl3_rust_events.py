import ctypes

import pytest

import integrations.events
from backends import sdl3_events
from backends.sdl3 import SDL3Window


pytestmark = pytest.mark.skipif(
    sdl3_events._native_decode_sdl3_event is None,
    reason="native SDL3 event decoder is unavailable",
)


def _compare_native_and_python_decoders(raw, monkeypatch):
    native_event = sdl3_events.SDL3EventDecoder().decode(raw)
    with monkeypatch.context() as context:
        context.setattr(sdl3_events, "_native_decode_sdl3_event", None)
        python_event = sdl3_events.SDL3EventDecoder().decode(raw)
    assert native_event == python_event


def _raw(event):
    return bytes(event).ljust(sdl3_events.SDL_EVENT_SIZE, b"\0")


def test_native_decoder_matches_window_resize_event(monkeypatch):
    raw = _raw(
        sdl3_events._Window(
            type=sdl3_events.SDL_EVENT_WINDOW_RESIZED,
            timestamp=1234,
            windowID=7,
            data1=800,
            data2=600,
        )
    )

    _compare_native_and_python_decoders(raw, monkeypatch)


def test_native_decoder_matches_mouse_motion_and_button_events(monkeypatch):
    motion = _raw(
        sdl3_events._MouseMotion(
            type=sdl3_events.SDL_EVENT_MOUSE_MOTION,
            timestamp=321,
            windowID=8,
            which=4,
            state=3,
            x=12.5,
            y=20.0,
            xrel=1.5,
            yrel=-2.0,
        )
    )
    button = _raw(
        sdl3_events._MouseButton(
            type=sdl3_events.SDL_EVENT_MOUSE_BUTTON_DOWN,
            timestamp=654,
            windowID=8,
            which=4,
            button=1,
            clicks=2,
            x=12.5,
            y=20.0,
        )
    )

    _compare_native_and_python_decoders(motion, monkeypatch)
    _compare_native_and_python_decoders(button, monkeypatch)


def test_native_decoder_matches_touch_and_flipped_wheel_events(monkeypatch):
    touch = _raw(
        sdl3_events._TouchFinger(
            type=sdl3_events.SDL_EVENT_FINGER_MOTION,
            timestamp=987,
            touchID=2,
            fingerID=9,
            x=0.25,
            y=0.75,
            dx=-0.1,
            dy=0.05,
            windowID=8,
        )
    )
    wheel = _raw(
        sdl3_events._MouseWheel(
            type=sdl3_events.SDL_EVENT_MOUSE_WHEEL,
            timestamp=111,
            windowID=8,
            which=4,
            x=2.0,
            y=-3.0,
            direction=1,
            mouse_x=12.5,
            mouse_y=20.0,
        )
    )

    _compare_native_and_python_decoders(touch, monkeypatch)
    _compare_native_and_python_decoders(wheel, monkeypatch)


def test_native_decoder_matches_keyboard_quit_and_unknown_events(monkeypatch):
    key = _raw(
        sdl3_events._Keyboard(
            type=sdl3_events.SDL_EVENT_KEY_DOWN,
            timestamp=456,
            windowID=3,
            scancode=42,
            key=ord("a"),
            mod=64,
            repeat=True,
        )
    )
    quit_event = _raw(sdl3_events._Common(type=sdl3_events.SDL_EVENT_QUIT))
    unknown = _raw(sdl3_events._Common(type=0x999))

    _compare_native_and_python_decoders(key, monkeypatch)
    _compare_native_and_python_decoders(quit_event, monkeypatch)
    _compare_native_and_python_decoders(unknown, monkeypatch)


def test_native_decoder_rejects_truncated_event_bytes():
    with pytest.raises(ValueError, match="128 bytes"):
        sdl3_events._native_decode_sdl3_event(b"\0" * 16)


def test_rust_event_pump_preserves_text_event_payload_lifetime(monkeypatch):
    pump_type = sdl3_events._NativeSDL3EventPump
    if pump_type is None:
        pytest.skip("native SDL3 event pump is unavailable")

    text_buffer = ctypes.create_string_buffer(b"typed text")
    text_raw = _raw(
        sdl3_events._TextInput(
            type=sdl3_events.SDL_EVENT_TEXT_INPUT,
            windowID=7,
            text=ctypes.addressof(text_buffer),
        )
    )
    events = [text_raw]

    def poll_event(pointer):
        if not events:
            return False
        ctypes.memmove(pointer, events.pop(0), sdl3_events.SDL_EVENT_SIZE)
        return True

    native_poll = ctypes.CFUNCTYPE(ctypes.c_bool, ctypes.c_void_p)(poll_event)
    window = SDL3Window()
    monkeypatch.setattr(window, "_assert_open", lambda: None)
    monkeypatch.setattr(window, "_bind", lambda *_args: native_poll)
    monkeypatch.setattr(window, "process_file_dialog_results", lambda: None)

    polled = window.poll_input_events()

    assert len(polled) == 1
    assert polled[0].text == "typed text"


def test_rust_event_pump_waits_without_consuming_an_event():
    pump_type = sdl3_events._NativeSDL3EventPump
    if pump_type is None:
        pytest.skip("native SDL3 event pump is unavailable")

    observed = []
    native_poll = ctypes.CFUNCTYPE(ctypes.c_bool, ctypes.c_void_p)(lambda _ptr: False)

    def wait_event(pointer, timeout_ms):
        observed.append((pointer, timeout_ms))
        return True

    native_wait = ctypes.CFUNCTYPE(
        ctypes.c_bool, ctypes.c_void_p, ctypes.c_int32
    )(wait_event)
    pump = pump_type(
        ctypes.cast(native_poll, ctypes.c_void_p).value,
    )
    window = SDL3Window()
    window._native_event_pump = pump
    window._bind = lambda *_args: native_wait

    assert window.wait_event_timeout(16) is True
    assert observed == [(None, 16)]


def test_rust_event_pump_uses_precise_delay_pointer():
    pump_type = sdl3_events._NativeSDL3EventPump
    if pump_type is None:
        pytest.skip("native SDL3 event pump is unavailable")

    delays = []
    native_poll = ctypes.CFUNCTYPE(ctypes.c_bool, ctypes.c_void_p)(lambda _ptr: False)
    native_delay = ctypes.CFUNCTYPE(None, ctypes.c_uint64)(
        lambda nanoseconds: delays.append(nanoseconds)
    )
    pump = pump_type(
        ctypes.cast(native_poll, ctypes.c_void_p).value,
        delay_precise_pointer=ctypes.cast(native_delay, ctypes.c_void_p).value,
    )

    assert pump.delay_precise(4_166_667) is True
    assert delays == [4_166_667]
