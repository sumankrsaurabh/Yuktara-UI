"""Normalized input events shared by Yuktara UI platform backends."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto


class EventType(Enum):
    """Names of platform events after SDL or another host has normalized them."""
    QUIT = auto()
    WINDOW_RESIZED = auto()
    WINDOW_EXPOSED = auto()
    WINDOW_PIXEL_SIZE_CHANGED = auto()
    WINDOW_DISPLAY_CHANGED = auto()
    WINDOW_DISPLAY_SCALE_CHANGED = auto()
    WINDOW_FOCUS_GAINED = auto()
    WINDOW_FOCUS_LOST = auto()
    KEY_DOWN = auto()
    KEY_UP = auto()
    TEXT_INPUT = auto()
    TEXT_EDITING = auto()
    POINTER_MOTION = auto()
    POINTER_DOWN = auto()
    POINTER_UP = auto()
    POINTER_CANCEL = auto()
    POINTER_WHEEL = auto()
    UNKNOWN = auto()


class PointerSource(str, Enum):
    """Physical input device that produced a pointer event."""
    MOUSE = "mouse"
    TOUCH = "touch"
    PEN = "pen"


@dataclass(frozen=True, slots=True)
class KeyEvent:
    """Keyboard data such as key codes, modifiers and repeat state."""
    keycode: int
    scancode: int
    modifiers: int
    repeat: bool = False


@dataclass(frozen=True, slots=True)
class PointerEvent:
    """Pointer position, button state, movement and wheel information.

    Coordinates are expressed in the logical coordinate space used by the UI.
    """
    x: float
    y: float
    button: int = 0
    buttons: int = 0
    clicks: int = 0
    delta_x: float = 0.0
    delta_y: float = 0.0
    wheel_x: float = 0.0
    wheel_y: float = 0.0
    pointer_id: int = 0
    source: str = PointerSource.MOUSE
    modifiers: int = 0


@dataclass(frozen=True, slots=True)
class WindowEvent:
    """Window size, display identity and scale information."""
    width: int = 0
    height: int = 0
    window_id: int = 0
    scale: float = 1.0
    display_id: int = 0


@dataclass(frozen=True, slots=True)
class InputEvent:
    """One normalized event with the data relevant to its event type.

    Only the matching payload is normally populated: ``key`` for keyboard
    events, ``pointer`` for pointer events and ``window`` for window events.
    """
    type: EventType
    timestamp_ns: int = 0
    key: KeyEvent | None = None
    pointer: PointerEvent | None = None
    window: WindowEvent | None = None
    text: str | None = None
    raw_type: int = 0
    text_start: int = -1
    text_length: int = -1

    @property
    def is_pointer_event(self) -> bool:
        """Return whether this event has a valid pointer payload and type."""
        return self.pointer is not None and self.type in {
            EventType.POINTER_MOTION,
            EventType.POINTER_DOWN,
            EventType.POINTER_UP,
            EventType.POINTER_CANCEL,
            EventType.POINTER_WHEEL,
        }

    @property
    def is_key_event(self) -> bool:
        """Return whether this event has a valid keyboard payload and type."""
        return self.key is not None and self.type in {
            EventType.KEY_DOWN,
            EventType.KEY_UP,
        }