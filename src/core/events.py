"""Device-independent events. Pointer positions and deltas are in dp."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Literal, Union

_POINTER_KINDS = frozenset({"down", "move", "up", "cancel", "wheel"})
_POINTER_TYPES = frozenset({"mouse", "touch", "pen"})
_KEY_KINDS = frozenset({"down", "up", "text"})
MAX_KEY_LENGTH = 256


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


@dataclass(frozen=True, slots=True)
class PointerEvent:
    kind: Literal["down", "move", "up", "cancel", "wheel"]
    pointer_id: int
    x: float
    y: float
    dx: float = 0.0
    dy: float = 0.0
    button: int = 0
    pointer_type: Literal["mouse", "touch", "pen"] = "mouse"

    def __post_init__(self) -> None:
        if self.kind not in _POINTER_KINDS:
            raise ValueError(f"PointerEvent.kind must be one of {sorted(_POINTER_KINDS)}")
        if self.pointer_type not in _POINTER_TYPES:
            raise ValueError(f"PointerEvent.pointer_type must be one of {sorted(_POINTER_TYPES)}")
        _strict_int(self.pointer_id, "PointerEvent.pointer_id")
        _strict_int(self.button, "PointerEvent.button")
        object.__setattr__(self, "x", _finite_float(self.x, "PointerEvent.x"))
        object.__setattr__(self, "y", _finite_float(self.y, "PointerEvent.y"))
        object.__setattr__(self, "dx", _finite_float(self.dx, "PointerEvent.dx"))
        object.__setattr__(self, "dy", _finite_float(self.dy, "PointerEvent.dy"))


@dataclass(frozen=True, slots=True)
class KeyEvent:
    kind: Literal["down", "up", "text"]
    key: str
    modifiers: int

    def __post_init__(self) -> None:
        if self.kind not in _KEY_KINDS:
            raise ValueError(f"KeyEvent.kind must be one of {sorted(_KEY_KINDS)}")
        if not isinstance(self.key, str):
            raise TypeError("KeyEvent.key must be a string")
        if "\x00" in self.key or len(self.key) > MAX_KEY_LENGTH:
            raise ValueError(
                f"KeyEvent.key must be at most {MAX_KEY_LENGTH} chars without null bytes"
            )
        _strict_int(self.modifiers, "KeyEvent.modifiers")


@dataclass(frozen=True, slots=True)
class ResizeEvent:
    width_dp: float
    height_dp: float
    scale: float

    def __post_init__(self) -> None:
        width = _finite_float(self.width_dp, "ResizeEvent.width_dp")
        height = _finite_float(self.height_dp, "ResizeEvent.height_dp")
        scale = _finite_float(self.scale, "ResizeEvent.scale")
        if width < 0.0 or height < 0.0:
            raise ValueError("ResizeEvent dimensions must be non-negative")
        if scale <= 0.0:
            raise ValueError("ResizeEvent.scale must be positive")
        object.__setattr__(self, "width_dp", width)
        object.__setattr__(self, "height_dp", height)
        object.__setattr__(self, "scale", scale)


UIEvent = Union[PointerEvent, KeyEvent, ResizeEvent]

__all__ = ["KeyEvent", "PointerEvent", "ResizeEvent", "UIEvent"]