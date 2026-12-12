"""Validated, backend-neutral visual effect style models."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite


def _number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite number")
    result = float(value)
    if not isfinite(result) or result < 0:
        raise ValueError(f"{name} must be finite and non-negative")
    return result


def _color(value: object, name: str) -> int:
    if isinstance(value, bool):
        raise TypeError(f"{name} must be an ARGB integer or hex string")
    if isinstance(value, int):
        if not 0 <= value <= 0xFFFFFFFF:
            raise ValueError(f"{name} must fit in unsigned 32-bit ARGB")
        return value if value > 0xFFFFFF else 0xFF000000 | value
    if not isinstance(value, str):
        raise TypeError(f"{name} must be an ARGB integer or hex string")
    raw = value.strip().removeprefix("#")
    if len(raw) == 3:
        raw = "".join(ch * 2 for ch in raw)
    if len(raw) == 6:
        raw = "FF" + raw
    if len(raw) != 8:
        raise ValueError(f"{name} must use #RGB, #RRGGBB or #AARRGGBB")
    try:
        return int(raw, 16)
    except ValueError as exc:
        raise ValueError(f"{name} must be a valid hexadecimal color") from exc


@dataclass(frozen=True, slots=True)
class ShadowStyle:
    elevation: int = 1
    color: object = 0xFF000000

    def __post_init__(self) -> None:
        if isinstance(self.elevation, bool) or not isinstance(self.elevation, int):
            raise TypeError("elevation must be an integer")
        if not 0 <= self.elevation <= 5:
            raise ValueError("elevation must be in 0..5")
        object.__setattr__(self, "color", _color(self.color, "shadow color"))


@dataclass(frozen=True, slots=True)
class GlassStyle:
    blur: float = 18.0
    tint: object = 0xBFFFFFFF
    border_color: object = 0x66FFFFFF
    border_width: float = 1.0
    radius: float = 20.0

    def __post_init__(self) -> None:
        object.__setattr__(self, "blur", _number(self.blur, "blur"))
        object.__setattr__(self, "border_width", _number(self.border_width, "border_width"))
        object.__setattr__(self, "radius", _number(self.radius, "radius"))
        object.__setattr__(self, "tint", _color(self.tint, "glass tint"))
        object.__setattr__(self, "border_color", _color(self.border_color, "glass border"))


__all__ = ["GlassStyle", "ShadowStyle"]
