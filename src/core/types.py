"""Drawing values in logical units. Colors use packed ARGB."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from layout.geometry import Rect as Rect
from .typography import FontConfig

Color = int
_DEFAULT_FONT = FontConfig()


def _validate_argb(value: object, name: str) -> int:
    if type(value) is not int or not 0 <= value <= 0xFFFFFFFF:
        raise ValueError(f"{name} must be a packed 32-bit unsigned ARGB int, got {value!r}")
    return value


def _validate_non_negative(value: object, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite non-negative number")
    result = float(value)
    if not isfinite(result) or result < 0.0:
        raise ValueError(f"{name} must be a finite non-negative number")
    return result


@dataclass(frozen=True, slots=True)
class Stroke:
    color: Color
    width: float = 1.0

    def __post_init__(self) -> None:
        _validate_argb(self.color, "Stroke.color")
        object.__setattr__(self, "width", _validate_non_negative(self.width, "Stroke.width"))


@dataclass(frozen=True, slots=True)
class TextStyle:
    color: Color = 0xFF000000
    font: FontConfig = _DEFAULT_FONT

    def __post_init__(self) -> None:
        _validate_argb(self.color, "TextStyle.color")
        if not isinstance(self.font, FontConfig):
            raise TypeError("TextStyle.font must be a FontConfig")


@dataclass(frozen=True, slots=True)
class SafeArea:
    left: float = 0.0
    top: float = 0.0
    right: float = 0.0
    bottom: float = 0.0

    def __post_init__(self) -> None:
        for name in ("left", "top", "right", "bottom"):
            object.__setattr__(
                self, name, _validate_non_negative(getattr(self, name), f"SafeArea.{name}")
            )


__all__ = ["Color", "Rect", "SafeArea", "Stroke", "TextStyle"]