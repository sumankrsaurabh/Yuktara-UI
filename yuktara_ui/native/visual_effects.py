"""Validated, backend-neutral visual effect specifications."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite


def _finite(value: float, name: str, *, minimum: float = 0.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite number")
    result = float(value)
    if not isfinite(result) or result < minimum:
        raise ValueError(f"{name} must be finite and >= {minimum}")
    return result


def _color(value: object, name: str) -> int:
    """Normalize supported color inputs to the renderer's unsigned ARGB format."""
    if isinstance(value, bool):
        raise TypeError(f"{name} must be an ARGB integer or hex string")
    if isinstance(value, int):
        if not 0 <= value <= 0xFFFFFFFF:
            raise ValueError(f"{name} must fit in an unsigned 32-bit ARGB value")
        return value if value > 0xFFFFFF else (0xFF000000 | value)
    if not isinstance(value, str):
        raise TypeError(f"{name} must be an ARGB integer or hex string")
    raw = value.removeprefix("#")
    if len(raw) == 3:
        raw = "".join(char * 2 for char in raw)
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
    """Ambient + key shadow style. Elevation maps to the shared physical model."""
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
    """Frosted glass recipe with graceful non-blur fallback."""
    blur: float = 18.0
    tint: object = 0xBFFFFFFF
    border_color: object = 0x66FFFFFF
    border_width: float = 1.0
    radius: float = 20.0

    def __post_init__(self) -> None:
        _finite(self.blur, "blur")
        _finite(self.border_width, "border_width")
        _finite(self.radius, "radius")
        object.__setattr__(self, "tint", _color(self.tint, "glass tint"))
        object.__setattr__(self, "border_color", _color(self.border_color, "glass border"))


__all__ = ["ShadowStyle", "GlassStyle"]
