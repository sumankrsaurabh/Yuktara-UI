"""Single-window browser host. JavaScript owns the event loop."""
from __future__ import annotations

from collections.abc import Callable
from math import isfinite
from time import monotonic_ns

from .events import EventType, InputEvent, KeyEvent, PointerEvent

MAX_KEY_LENGTH = 256
MAX_TEXT_LENGTH = 4096


def _raise_if_errors(message: str, errors: list[Exception]) -> None:
    if not errors:
        return
    if len(errors) == 1:
        raise errors[0]
    raise ExceptionGroup(message, errors)


def _finite_float(value: object, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite number")
    result = float(value)
    if not isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def _strict_int(value: object, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an int")
    return value


def _strict_bool(value: object, name: str) -> bool:
    if not isinstance(value, bool):
        raise TypeError(f"{name} must be a bool")
    return value


class BrowserHost:
    def __init__(self, runtime, lifecycle: Callable[[str], object] | None = None) -> None:
        if runtime is None:
            raise ValueError("runtime must not be None")
        if lifecycle is not None and not callable(lifecycle):
            raise TypeError("lifecycle must be callable or None")
        self.runtime = runtime
        self.lifecycle: Callable[[str], object] = lifecycle or (lambda _: None)
        self.active = True
        self._closed = False

    def resize(self, width: float, height: float, ratio: float) -> None:
        if self._closed:
            return
        w = _finite_float(width, "width")
        h = _finite_float(height, "height")
        r = _finite_float(ratio, "ratio")
        if w < 0.0 or h < 0.0:
            raise ValueError("resize dimensions must be non-negative")
        if r <= 0.0:
            raise ValueError("device pixel ratio must be positive")
        self.runtime.resize(
            w,
            h,
            pixel_width=round(w * r),
            pixel_height=round(h * r),
        )

    def pointer(
        self,
        kind: str,
        source: str,
        pointer_id: int,
        x: float,
        y: float,
        buttons: int,
        button: int,
        clicks: int,
        wx: float,
        wy: float,
        modifiers: int,
    ) -> None:
        if self._closed:
            return
        if not isinstance(kind, str) or kind not in EventType.__members__:
            raise ValueError(f"unknown pointer event type: {kind!r}")
        if not isinstance(source, str) or not source:
            raise ValueError("pointer source must be a non-empty string")
        px = _finite_float(x, "x")
        py = _finite_float(y, "y")
        wheel_x = _finite_float(wx, "wx")
        wheel_y = _finite_float(wy, "wy")
        pid = _strict_int(pointer_id, "pointer_id")
        btns = _strict_int(buttons, "buttons")
        btn = _strict_int(button, "button")
        clk = _strict_int(clicks, "clicks")
        mods = _strict_int(modifiers, "modifiers")

        if source == "touch":
            rw = self.runtime.width
            rh = self.runtime.height
            if not rw or not rh or rw <= 0 or rh <= 0:
                return
            px /= rw
            py /= rh

        p = PointerEvent(
            px,
            py,
            btn,
            btns,
            clk,
            pointer_id=pid,
            source=source,
            wheel_x=wheel_x,
            wheel_y=wheel_y,
            modifiers=mods,
        )
        self.runtime.dispatch(
            InputEvent(EventType[kind], timestamp_ns=monotonic_ns(), pointer=p)
        )

    def key(self, down: bool, code: str, modifiers: int, repeat: bool) -> bool:
        if self._closed:
            return False
        is_down = _strict_bool(down, "down")
        is_repeat = _strict_bool(repeat, "repeat")
        mods = _strict_int(modifiers, "modifiers")
        if not isinstance(code, str) or "\x00" in code or len(code) > MAX_KEY_LENGTH:
            raise ValueError(
                f"key code must be a string up to {MAX_KEY_LENGTH} chars without null bytes"
            )
        event = InputEvent(
            EventType.KEY_DOWN if is_down else EventType.KEY_UP,
            key=KeyEvent(code, code, mods, is_repeat),
        )
        return bool(self.runtime.dispatch(event).handled)

    def editing(self) -> bool:
        if self._closed:
            return False
        dispatcher = getattr(self.runtime, "dispatcher", None)
        focused = getattr(dispatcher, "focused", None) if dispatcher is not None else None
        return bool(focused and getattr(focused, "on_text_input", None))

    def text(self, value: str, composing: bool) -> None:
        if self._closed:
            return
        is_composing = _strict_bool(composing, "composing")
        if not isinstance(value, str) or "\x00" in value:
            raise ValueError("text input must be a string without null bytes")
        if len(value) > MAX_TEXT_LENGTH:
            raise ValueError(f"text input exceeds maximum length of {MAX_TEXT_LENGTH}")
        self.runtime.dispatch(
            InputEvent(
                EventType.TEXT_EDITING if is_composing else EventType.TEXT_INPUT,
                text=value,
                text_start=0,
                text_length=len(value),
            )
        )

    def frame(self, elapsed: float) -> None:
        if self._closed:
            return
        dt = _finite_float(elapsed, "elapsed")
        if dt < 0.0:
            raise ValueError("elapsed must be non-negative")
        self.runtime.process_pending()
        self.runtime.advance_time(dt)

    def activate(self, active: bool) -> None:
        is_active = _strict_bool(active, "active")
        if self._closed and is_active:
            return
        if self.active != is_active:
            self.active = is_active
            kind = EventType.WINDOW_FOCUS_GAINED if is_active else EventType.WINDOW_FOCUS_LOST
            self.runtime.handle_event(InputEvent(kind))
            self.lifecycle("resume" if is_active else "pause")

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        errors: list[Exception] = []
        for step in (
            lambda: self.activate(False),
            self.runtime.stop,
            lambda: self.lifecycle("stop"),
            lambda: self.lifecycle("destroy"),
        ):
            try:
                step()
            except Exception as exc:
                errors.append(exc)
        _raise_if_errors("errors occurred while closing BrowserHost", errors)


__all__ = ["BrowserHost"]