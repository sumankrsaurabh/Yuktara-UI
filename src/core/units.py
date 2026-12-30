"""Dimension-safe scalar units for layout, text, and animation APIs."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
import re
from typing import Callable, Generic, TypeVar


def _finite_value(value: object, name: str, *, positive: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a number")
    result = float(value)
    if not isfinite(result):
        raise ValueError(f"{name} must be finite")
    if positive and result <= 0:
        raise ValueError(f"{name} must be positive")
    return result


@dataclass(frozen=True, slots=True)
class Dp:
    """A logical layout dimension, independent of text scaling."""

    value: float

    def __neg__(self) -> Dp:
        return Dp(-self.value)

    def __post_init__(self) -> None:
        object.__setattr__(self, "value", _finite_value(self.value, "Dp value"))


@dataclass(frozen=True, slots=True)
class TextUnit:
    """A font-size-only unit; layout dimensions reject this type."""

    value: float

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "value", _finite_value(self.value, "TextUnit value", positive=True)
        )


@dataclass(frozen=True, slots=True)
class Percent:
    """A relative dimension resolved against a finite parent extent."""

    value: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "value", _finite_value(self.value, "Percent value"))


@dataclass(frozen=True, slots=True)
class Duration:
    """An animation duration stored in seconds."""

    value: float

    def __post_init__(self) -> None:
        result = _finite_value(self.value, "Duration value")
        if result < 0:
            raise ValueError("Duration value must be non-negative")
        object.__setattr__(self, "value", result)


_T = TypeVar("_T")


@dataclass(frozen=True, slots=True)
class _Unit(Generic[_T]):
    """Accept either unit(value) or value * unit through the same constructor."""

    factory: Callable[[int | float], _T]

    def __call__(self, value: int | float) -> _T:
        return self.factory(value)

    def __rmul__(self, value: int | float) -> _T:
        return self.factory(value)


dp = _Unit(Dp)
sp = _Unit(TextUnit)
percent = _Unit(Percent)


DpValue = Dp | str
SpValue = TextUnit | str
_LITERAL = re.compile(r"([+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+))(dp|sp)")


def _literal(value: str, unit: str, name: str) -> float:
    match = _LITERAL.fullmatch(value)
    if match is None or match[2] != unit:
        raise TypeError(f"{name} requires a {unit} size such as '16{unit}'")
    return float(match[1])


def require_dp(value: DpValue, name: str, *, signed: bool = False) -> float:
    if isinstance(value, str):
        value = dp(_literal(value, "dp", name))
    if not isinstance(value, Dp):
        raise TypeError(f"{name} requires a dp size")
    if not signed and value.value < 0:
        raise ValueError(f"{name} must be non-negative")
    return value.value


def require_sp(value: SpValue, name: str) -> float:
    if isinstance(value, str):
        value = sp(_literal(value, "sp", name))
    if not isinstance(value, TextUnit):
        raise TypeError(f"{name} requires TextUnit created with sp()")
    return value.value


def seconds(value: int | float) -> Duration:
    return Duration(value)


def milliseconds(value: int | float) -> Duration:
    return Duration(_finite_value(value, "milliseconds") / 1000)


def duration_seconds(value: Duration | int | float) -> float:
    if isinstance(value, Duration):
        return value.value
    return _finite_value(value, "duration")


__all__ = [
    "Dp", "TextUnit", "Percent", "Duration",
    "dp", "sp", "percent", "seconds", "milliseconds", "duration_seconds",
]
