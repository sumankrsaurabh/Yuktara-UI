"""Geometry and constraint primitives for Yuktara UI's native layout engine."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math

from core.units import Dp, Duration, Percent, TextUnit


_isfinite = math.isfinite
_isnan = math.isnan


def _number(value: float, name: str, *, allow_infinity: bool = False) -> float:
    """Validate a geometry scalar without silently accepting bool or NaN."""
    if isinstance(value, Dp):
        value = value.value
    elif isinstance(value, (TextUnit, Percent, Duration)):
        raise TypeError(f"{name} requires a layout dimension, not {type(value).__name__}")
    value_type = type(value)
    if value_type is float:
        if allow_infinity:
            if _isnan(value):
                raise ValueError(f"{name} must be not NaN")
        elif not _isfinite(value):
            raise ValueError(f"{name} must be finite")
        return 0.0 if value == 0.0 else value
    if value_type is int:
        return float(value)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a number")
    result = float(value)
    if _isnan(result) or (not allow_infinity and not _isfinite(result)):
        qualifier = "not NaN" if allow_infinity else "finite"
        raise ValueError(f"{name} must be {qualifier}")
    return 0.0 if result == 0.0 else result


def _finite_nonnegative(value: float, name: str) -> float:
    result = _number(value, name)
    if result < 0.0:
        raise ValueError(f"{name} must be non-negative")
    return result


@dataclass(frozen=True, slots=True)
class Size:
    width: float = 0.0
    height: float = 0.0

    def __post_init__(self) -> None:
        object.__setattr__(self, "width", _finite_nonnegative(self.width, "width"))
        object.__setattr__(self, "height", _finite_nonnegative(self.height, "height"))

    @property
    def is_empty(self) -> bool:
        return self.width <= 0.0 or self.height <= 0.0


@dataclass(frozen=True, slots=True)
class Point:
    x: float = 0.0
    y: float = 0.0

    def __post_init__(self) -> None:
        object.__setattr__(self, "x", _number(self.x, "x"))
        object.__setattr__(self, "y", _number(self.y, "y"))


@dataclass(frozen=True, slots=True)
class Insets:
    top: float = 0.0
    right: float = 0.0
    bottom: float = 0.0
    left: float = 0.0

    def __post_init__(self) -> None:
        for name in ("top", "right", "bottom", "left"):
            object.__setattr__(self, name, _finite_nonnegative(getattr(self, name), name))

    @classmethod
    def all(cls, value: float) -> Insets:
        return cls(value, value, value, value)

    @classmethod
    def symmetric(cls, vertical: float = 0.0, horizontal: float = 0.0) -> Insets:
        return cls(vertical, horizontal, vertical, horizontal)

    @property
    def horizontal(self) -> float:
        return self.left + self.right

    @property
    def vertical(self) -> float:
        return self.top + self.bottom


@dataclass(frozen=True, slots=True)
class Rect:
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0

    def __post_init__(self) -> None:
        object.__setattr__(self, "x", _number(self.x, "x"))
        object.__setattr__(self, "y", _number(self.y, "y"))
        object.__setattr__(self, "width", _finite_nonnegative(self.width, "width"))
        object.__setattr__(self, "height", _finite_nonnegative(self.height, "height"))

    @property
    def right(self) -> float:
        return self.x + self.width

    @property
    def bottom(self) -> float:
        return self.y + self.height

    @property
    def size(self) -> Size:
        return Size(self.width, self.height)

    @property
    def is_empty(self) -> bool:
        return self.width <= 0.0 or self.height <= 0.0

    def contains(self, point: Point) -> bool:
        if not isinstance(point, Point):
            raise TypeError("point must be a Point")
        return self.x <= point.x < self.right and self.y <= point.y < self.bottom

    def inset(self, insets: Insets) -> Rect:
        if not isinstance(insets, Insets):
            raise TypeError("insets must be an Insets")
        w = max(0.0, self.width - insets.horizontal)
        h = max(0.0, self.height - insets.vertical)
        dx = min(insets.left, self.width)
        dy = min(insets.top, self.height)
        return Rect(self.x + dx, self.y + dy, w, h)

    def intersect(self, other: Rect) -> Rect:
        if not isinstance(other, Rect):
            raise TypeError("other must be a Rect")
        left = max(self.x, other.x)
        top = max(self.y, other.y)
        right = min(self.right, other.right)
        bottom = min(self.bottom, other.bottom)
        return Rect(left, top, max(0.0, right - left), max(0.0, bottom - top))


@dataclass(frozen=True, slots=True)
class Constraints:
    min_width: float = 0.0
    max_width: float = math.inf
    min_height: float = 0.0
    max_height: float = math.inf

    def __post_init__(self) -> None:
        for name in ("min_width", "min_height"):
            object.__setattr__(self, name, _finite_nonnegative(getattr(self, name), name))
        for name in ("max_width", "max_height"):
            value = _number(getattr(self, name), name, allow_infinity=True)
            if value < 0.0:
                raise ValueError(f"{name} must be non-negative")
            object.__setattr__(self, name, value)
        if self.min_width > self.max_width or self.min_height > self.max_height:
            raise ValueError("minimum constraints cannot exceed maximum constraints")

    @property
    def is_bounded(self) -> bool:
        return math.isfinite(self.max_width) and math.isfinite(self.max_height)

    @property
    def is_tight(self) -> bool:
        return self.min_width == self.max_width and self.min_height == self.max_height

    def constrain(self, size: Size) -> Size:
        if not isinstance(size, Size):
            raise TypeError("size must be a Size")
        return Size(
            min(max(size.width, self.min_width), self.max_width),
            min(max(size.height, self.min_height), self.max_height),
        )

    def loosen(self) -> Constraints:
        return Constraints(0.0, self.max_width, 0.0, self.max_height)

    def with_max(self, width: float, height: float) -> Constraints:
        new_max_w = min(self.max_width, _number(width, "width", allow_infinity=True))
        new_max_h = min(self.max_height, _number(height, "height", allow_infinity=True))
        if new_max_w < 0.0 or new_max_h < 0.0:
            raise ValueError("maximum constraints must be non-negative")
        return Constraints(
            min(self.min_width, new_max_w), new_max_w,
            min(self.min_height, new_max_h), new_max_h,
        )


class Alignment(str, Enum):
    START = "start"
    CENTER = "center"
    END = "end"
    STRETCH = "stretch"
    BASELINE = "baseline"
    TOP_CENTER = "top-center"
    TOP_END = "top-end"
    CENTER_START = "center-start"
    CENTER_END = "center-end"
    BOTTOM_START = "bottom-start"
    BOTTOM_CENTER = "bottom-center"

    def axes(self) -> tuple[Alignment, Alignment]:
        """Horizontal then vertical alignment for box positioning."""
        if "-" not in self.value:
            return self, self
        vertical, horizontal = self.value.split("-")
        return Alignment(horizontal), {"top": Alignment.START, "center": Alignment.CENTER, "bottom": Alignment.END}[vertical]


class MainAxisAlignment(str, Enum):
    START = "start"
    CENTER = "center"
    END = "end"
    SPACE_BETWEEN = "space-between"
    SPACE_AROUND = "space-around"
    SPACE_EVENLY = "space-evenly"


__all__ = [
    "Alignment",
    "Constraints",
    "Insets",
    "MainAxisAlignment",
    "Point",
    "Rect",
    "Size",
]