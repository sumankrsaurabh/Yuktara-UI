"""SDL3 event decoder.

SDL_Event is a C union with a 128-byte ABI size. The structs below intentionally
model only the stable common prefix and fields needed by Yuktara UI. SDL3's
event-specific numeric constants are declared here to avoid importing bindings.
"""

from __future__ import annotations

import ctypes
from dataclasses import dataclass

from integrations.events import (
    EventType, InputEvent, KeyEvent, PointerEvent, PointerSource, WindowEvent,
)

try:
    import layout._layout_accel as _layout_accel
except ModuleNotFoundError as exc:
    if exc.name != "layout._layout_accel":
        raise
    _native_decode_sdl3_event = None
    _NativeSDL3EventPump = None
    _NativeSDL3Presenter = None
    _NativeSDL3Window = None
else:
    _native_decode_sdl3_event = getattr(_layout_accel, "decode_sdl3_event", None)
    _NativeSDL3EventPump = getattr(_layout_accel, "NativeSDL3EventPump", None)
    _NativeSDL3Presenter = getattr(_layout_accel, "NativeSDL3Presenter", None)
    _NativeSDL3Window = getattr(_layout_accel, "NativeSDL3Window", None)

# SDL3 event type values from SDL_events.h.
SDL_EVENT_QUIT = 0x100
SDL_EVENT_WINDOW_CLOSE_REQUESTED = 0x210
SDL_EVENT_WINDOW_EXPOSED = 0x204
SDL_EVENT_WINDOW_RESIZED = 0x206
SDL_EVENT_WINDOW_PIXEL_SIZE_CHANGED = 0x207
SDL_EVENT_WINDOW_MINIMIZED = 0x209
SDL_EVENT_WINDOW_MAXIMIZED = 0x20A
SDL_EVENT_WINDOW_RESTORED = 0x20B
SDL_EVENT_WINDOW_FOCUS_GAINED = 0x20E
SDL_EVENT_WINDOW_FOCUS_LOST = 0x20F
SDL_EVENT_WINDOW_DISPLAY_CHANGED = 0x213
SDL_EVENT_WINDOW_DISPLAY_SCALE_CHANGED = 0x214
SDL_EVENT_WINDOW_SAFE_AREA_CHANGED = 0x215
SDL_EVENT_KEY_DOWN = 0x300
SDL_EVENT_KEY_UP = 0x301
SDL_EVENT_TEXT_EDITING = 0x302
SDL_EVENT_TEXT_INPUT = 0x303
SDL_EVENT_MOUSE_MOTION = 0x400
SDL_EVENT_MOUSE_BUTTON_DOWN = 0x401
SDL_EVENT_MOUSE_BUTTON_UP = 0x402
SDL_EVENT_MOUSE_WHEEL = 0x403
SDL_EVENT_FINGER_DOWN = 0x700
SDL_EVENT_FINGER_UP = 0x701
SDL_EVENT_FINGER_MOTION = 0x702
SDL_EVENT_FINGER_CANCELED = 0x703

SDL_EVENT_SIZE = 128

_NATIVE_WINDOW_TYPES = {
    1: EventType.WINDOW_CLOSE_REQUESTED,
    2: EventType.WINDOW_EXPOSED,
    3: EventType.WINDOW_RESIZED,
    4: EventType.WINDOW_PIXEL_SIZE_CHANGED,
    5: EventType.WINDOW_MINIMIZED,
    6: EventType.WINDOW_MAXIMIZED,
    7: EventType.WINDOW_RESTORED,
    8: EventType.WINDOW_DISPLAY_CHANGED,
    9: EventType.WINDOW_DISPLAY_SCALE_CHANGED,
    10: EventType.WINDOW_SAFE_AREA_CHANGED,
    11: EventType.WINDOW_FOCUS_GAINED,
    12: EventType.WINDOW_FOCUS_LOST,
}
_NATIVE_POINTER_TYPES = {
    13: EventType.POINTER_MOTION,
    14: EventType.POINTER_DOWN,
    15: EventType.POINTER_UP,
    16: EventType.POINTER_DOWN,
    17: EventType.POINTER_UP,
    18: EventType.POINTER_MOTION,
    19: EventType.POINTER_CANCEL,
    20: EventType.POINTER_WHEEL,
}


class _Common(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_uint32),
        ("reserved", ctypes.c_uint32),
        ("timestamp", ctypes.c_uint64),
    ]


class _Window(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_uint32),
        ("reserved", ctypes.c_uint32),
        ("timestamp", ctypes.c_uint64),
        ("windowID", ctypes.c_uint32),
        ("data1", ctypes.c_int32),
        ("data2", ctypes.c_int32),
    ]


class _Keyboard(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_uint32),
        ("reserved", ctypes.c_uint32),
        ("timestamp", ctypes.c_uint64),
        ("windowID", ctypes.c_uint32),
        ("which", ctypes.c_uint32),
        ("scancode", ctypes.c_int32),
        ("key", ctypes.c_uint32),
        ("mod", ctypes.c_uint16),
        ("raw", ctypes.c_uint16),
        ("down", ctypes.c_bool),
        ("repeat", ctypes.c_bool),
    ]


class _TextInput(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_uint32),
        ("reserved", ctypes.c_uint32),
        ("timestamp", ctypes.c_uint64),
        ("windowID", ctypes.c_uint32),
        ("text", ctypes.c_void_p),
    ]


class _TextEditing(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_uint32),
        ("reserved", ctypes.c_uint32),
        ("timestamp", ctypes.c_uint64),
        ("windowID", ctypes.c_uint32),
        ("text", ctypes.c_void_p),
        ("start", ctypes.c_int32),
        ("length", ctypes.c_int32),
    ]


class _MouseMotion(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_uint32),
        ("reserved", ctypes.c_uint32),
        ("timestamp", ctypes.c_uint64),
        ("windowID", ctypes.c_uint32),
        ("which", ctypes.c_uint32),
        ("state", ctypes.c_uint32),
        ("x", ctypes.c_float),
        ("y", ctypes.c_float),
        ("xrel", ctypes.c_float),
        ("yrel", ctypes.c_float),
    ]


class _MouseButton(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_uint32),
        ("reserved", ctypes.c_uint32),
        ("timestamp", ctypes.c_uint64),
        ("windowID", ctypes.c_uint32),
        ("which", ctypes.c_uint32),
        ("button", ctypes.c_uint8),
        ("down", ctypes.c_bool),
        ("clicks", ctypes.c_uint8),
        ("padding", ctypes.c_uint8),
        ("x", ctypes.c_float),
        ("y", ctypes.c_float),
    ]


class _TouchFinger(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_uint32),
        ("reserved", ctypes.c_uint32),
        ("timestamp", ctypes.c_uint64),
        ("touchID", ctypes.c_int64),
        ("fingerID", ctypes.c_int64),
        ("x", ctypes.c_float),
        ("y", ctypes.c_float),
        ("dx", ctypes.c_float),
        ("dy", ctypes.c_float),
        ("pressure", ctypes.c_float),
        ("windowID", ctypes.c_uint32),
    ]


class _MouseWheel(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_uint32),
        ("reserved", ctypes.c_uint32),
        ("timestamp", ctypes.c_uint64),
        ("windowID", ctypes.c_uint32),
        ("which", ctypes.c_uint32),
        ("x", ctypes.c_float),
        ("y", ctypes.c_float),
        ("direction", ctypes.c_uint32),
        ("mouse_x", ctypes.c_float),
        ("mouse_y", ctypes.c_float),
    ]


@dataclass(frozen=True, slots=True)
class SDL3EventDecoder:
    """Convert raw SDL_Event bytes into stable Yuktara UI InputEvent instances.

    Note: For ``SDL_EVENT_TEXT_INPUT`` and ``SDL_EVENT_TEXT_EDITING``, ``decode``
    must be called before the next ``SDL_PollEvent`` / ``SDL_PumpEvents`` call
    because SDL3 stores the ``text`` pointer in per-pump temporary memory.
    """

    @staticmethod
    def _from_native(decoded) -> InputEvent:
        tag, raw_type, timestamp, window_data, pointer_data, key_data = decoded
        window_id, data1, data2 = window_data
        if tag <= 12:
            event_type = _NATIVE_WINDOW_TYPES[tag]
            return InputEvent(
                event_type,
                timestamp,
                window=WindowEvent(
                    width=data1 if tag in (3, 4) else 0,
                    height=data2 if tag in (3, 4) else 0,
                    window_id=window_id,
                    display_id=data1 if tag == 8 else 0,
                ),
                raw_type=raw_type,
            )

        if tag == 21:
            return InputEvent(EventType.QUIT, timestamp, raw_type=raw_type)
        if tag in (22, 23):
            keycode, scancode, modifiers, repeat = key_data
            return InputEvent(
                EventType.KEY_DOWN if tag == 22 else EventType.KEY_UP,
                timestamp,
                key=KeyEvent(
                    keycode=keycode,
                    scancode=scancode,
                    modifiers=modifiers,
                    repeat=repeat,
                ),
                raw_type=raw_type,
            )
        if tag == 24:
            return InputEvent(EventType.UNKNOWN, timestamp, raw_type=raw_type)

        event_type = _NATIVE_POINTER_TYPES[tag]
        (
            x, y, delta_x, delta_y, wheel_x, wheel_y, pointer_id,
            button, buttons, clicks, source,
        ) = pointer_data
        return InputEvent(
            event_type,
            timestamp,
            pointer=PointerEvent(
                x=x,
                y=y,
                button=button,
                buttons=buttons,
                clicks=clicks,
                delta_x=delta_x,
                delta_y=delta_y,
                wheel_x=wheel_x,
                wheel_y=wheel_y,
                pointer_id=pointer_id,
                source=PointerSource.TOUCH if source else PointerSource.MOUSE,
            ),
            raw_type=raw_type,
        )

    def decode(self, raw: bytes) -> InputEvent:
        if len(raw) < SDL_EVENT_SIZE:
            raise ValueError(f"SDL event buffer must be {SDL_EVENT_SIZE} bytes.")
        if _native_decode_sdl3_event is not None:
            native_event = _native_decode_sdl3_event(raw)
            if native_event is not None:
                return self._from_native(native_event)
        common = _Common.from_buffer_copy(raw)
        kind = int(common.type)
        timestamp = int(common.timestamp)

        if kind == SDL_EVENT_QUIT:
            return InputEvent(EventType.QUIT, timestamp, raw_type=kind)

        if kind == SDL_EVENT_WINDOW_CLOSE_REQUESTED:
            ev = _Window.from_buffer_copy(raw)
            return InputEvent(
                EventType.WINDOW_CLOSE_REQUESTED,
                timestamp,
                window=WindowEvent(window_id=ev.windowID),
                raw_type=kind,
            )

        if kind == SDL_EVENT_WINDOW_EXPOSED:
            ev = _Window.from_buffer_copy(raw)
            return InputEvent(
                EventType.WINDOW_EXPOSED,
                timestamp,
                window=WindowEvent(window_id=ev.windowID),
                raw_type=kind,
            )

        if kind in (SDL_EVENT_WINDOW_RESIZED, SDL_EVENT_WINDOW_PIXEL_SIZE_CHANGED):
            ev = _Window.from_buffer_copy(raw)
            return InputEvent(
                EventType.WINDOW_RESIZED if kind == SDL_EVENT_WINDOW_RESIZED
                else EventType.WINDOW_PIXEL_SIZE_CHANGED,
                timestamp,
                window=WindowEvent(ev.data1, ev.data2, ev.windowID),
                raw_type=kind,
            )

        window_states = {
            SDL_EVENT_WINDOW_MINIMIZED: EventType.WINDOW_MINIMIZED,
            SDL_EVENT_WINDOW_MAXIMIZED: EventType.WINDOW_MAXIMIZED,
            SDL_EVENT_WINDOW_RESTORED: EventType.WINDOW_RESTORED,
        }
        if kind in window_states:
            ev = _Window.from_buffer_copy(raw)
            return InputEvent(
                window_states[kind],
                timestamp,
                window=WindowEvent(window_id=ev.windowID),
                raw_type=kind,
            )

        if kind == SDL_EVENT_WINDOW_DISPLAY_CHANGED:
            ev = _Window.from_buffer_copy(raw)
            return InputEvent(
                EventType.WINDOW_DISPLAY_CHANGED,
                timestamp,
                window=WindowEvent(window_id=ev.windowID, display_id=int(ev.data1)),
                raw_type=kind,
            )

        if kind in (SDL_EVENT_WINDOW_DISPLAY_SCALE_CHANGED, SDL_EVENT_WINDOW_SAFE_AREA_CHANGED):
            ev = _Window.from_buffer_copy(raw)
            return InputEvent(
                EventType.WINDOW_DISPLAY_SCALE_CHANGED if kind == SDL_EVENT_WINDOW_DISPLAY_SCALE_CHANGED
                else EventType.WINDOW_SAFE_AREA_CHANGED,
                timestamp,
                window=WindowEvent(window_id=ev.windowID),
                raw_type=kind,
            )

        if kind in (SDL_EVENT_WINDOW_FOCUS_GAINED, SDL_EVENT_WINDOW_FOCUS_LOST):
            ev = _Window.from_buffer_copy(raw)
            return InputEvent(
                EventType.WINDOW_FOCUS_GAINED if kind == SDL_EVENT_WINDOW_FOCUS_GAINED
                else EventType.WINDOW_FOCUS_LOST,
                timestamp,
                window=WindowEvent(window_id=ev.windowID),
                raw_type=kind,
            )

        if kind in (SDL_EVENT_KEY_DOWN, SDL_EVENT_KEY_UP):
            ev = _Keyboard.from_buffer_copy(raw)
            return InputEvent(
                EventType.KEY_DOWN if kind == SDL_EVENT_KEY_DOWN else EventType.KEY_UP,
                timestamp,
                key=KeyEvent(
                    keycode=int(ev.key),
                    scancode=int(ev.scancode),
                    modifiers=int(ev.mod),
                    repeat=bool(ev.repeat),
                ),
                raw_type=kind,
            )

        if kind == SDL_EVENT_TEXT_EDITING:
            ev = _TextEditing.from_buffer_copy(raw)
            value = ctypes.string_at(ev.text).decode("utf-8", "replace") if ev.text else ""
            return InputEvent(
                EventType.TEXT_EDITING, timestamp, text=value,
                raw_type=kind, text_start=int(ev.start), text_length=int(ev.length),
            )

        if kind == SDL_EVENT_TEXT_INPUT:
            ev = _TextInput.from_buffer_copy(raw)
            value = ctypes.string_at(ev.text).decode("utf-8", "replace") if ev.text else ""
            return InputEvent(EventType.TEXT_INPUT, timestamp, text=value, raw_type=kind)

        if kind == SDL_EVENT_MOUSE_MOTION:
            ev = _MouseMotion.from_buffer_copy(raw)
            return InputEvent(
                EventType.POINTER_MOTION,
                timestamp,
                pointer=PointerEvent(
                    x=ev.x, y=ev.y, buttons=ev.state,
                    delta_x=ev.xrel, delta_y=ev.yrel, pointer_id=ev.which,
                    source=PointerSource.MOUSE,
                ),
                raw_type=kind,
            )

        if kind in (SDL_EVENT_MOUSE_BUTTON_DOWN, SDL_EVENT_MOUSE_BUTTON_UP):
            ev = _MouseButton.from_buffer_copy(raw)
            return InputEvent(
                EventType.POINTER_DOWN if kind == SDL_EVENT_MOUSE_BUTTON_DOWN
                else EventType.POINTER_UP,
                timestamp,
                pointer=PointerEvent(
                    x=ev.x, y=ev.y, button=ev.button,
                    clicks=ev.clicks, pointer_id=ev.which,
                    source=PointerSource.MOUSE,
                ),
                raw_type=kind,
            )

        if kind in (
                SDL_EVENT_FINGER_DOWN,
                SDL_EVENT_FINGER_UP,
                SDL_EVENT_FINGER_MOTION,
                SDL_EVENT_FINGER_CANCELED,
        ):
            ev = _TouchFinger.from_buffer_copy(raw)
            event_type = {
                SDL_EVENT_FINGER_DOWN: EventType.POINTER_DOWN,
                SDL_EVENT_FINGER_UP: EventType.POINTER_UP,
                SDL_EVENT_FINGER_MOTION: EventType.POINTER_MOTION,
                SDL_EVENT_FINGER_CANCELED: EventType.POINTER_CANCEL,
            }[kind]
            # SDL touch coordinates are normalized to [0, 1], unlike mouse
            # coordinates. The adapter retains normalized values; layout/input
            # routing scales them using the current logical window size.
            return InputEvent(
                event_type,
                timestamp,
                pointer=PointerEvent(
                    x=ev.x, y=ev.y, button=1 if kind == SDL_EVENT_FINGER_DOWN else 0,
                    delta_x=ev.dx, delta_y=ev.dy,
                    pointer_id=ev.fingerID, source=PointerSource.TOUCH,
                ),
                raw_type=kind,
            )

        if kind == SDL_EVENT_MOUSE_WHEEL:
            ev = _MouseWheel.from_buffer_copy(raw)
            # SDL_MOUSEWHEEL_FLIPPED reverses the reported direction.
            sign = -1.0 if ev.direction == 1 else 1.0
            return InputEvent(
                EventType.POINTER_WHEEL,
                timestamp,
                pointer=PointerEvent(
                    x=ev.mouse_x, y=ev.mouse_y,
                    wheel_x=ev.x * sign, wheel_y=ev.y * sign,
                    pointer_id=ev.which,
                    source=PointerSource.MOUSE,
                ),
                raw_type=kind,
            )

        return InputEvent(EventType.UNKNOWN, timestamp, raw_type=kind)
