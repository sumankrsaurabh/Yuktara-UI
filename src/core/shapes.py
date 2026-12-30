"""Immutable corner geometry shared by composables, retained widgets and modifiers."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from math import copysign, cos, isfinite, pi, sin
from typing import Iterable

from core.units import DpValue, dp, require_dp

from core.design_rules import DEFAULT_LAYOUT_RULES

Points = tuple[tuple[float, float], ...]
Corners = tuple[float, float, float, float]


def _validate(value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError("shape radius must be a number")
    if not isfinite(value) or value < 0:
        raise ValueError("shape radius must be finite and non-negative")


@dataclass(frozen=True, slots=True, init=False)
class Shape:
    """A radius or four radii in clockwise order from the top left."""

    radius: float
    corner_radii: Corners | None = None
    kind: str = "rounded"
    vertices: Points = ()
    exponent: float = 4.0

    def __init__(self, radius: DpValue, corner_radii: tuple[DpValue, DpValue, DpValue, DpValue] | None = None,
                 kind: str = "rounded", vertices: Points = (), exponent: float = 4.0) -> None:
        object.__setattr__(self, "radius", require_dp(radius, "shape radius"))
        corners = None if corner_radii is None else tuple(require_dp(v, "corner radius") for v in corner_radii)
        object.__setattr__(self, "corner_radii", corners)
        object.__setattr__(self, "kind", kind)
        object.__setattr__(self, "vertices", vertices)
        object.__setattr__(self, "exponent", exponent)
        if self.kind not in ("rounded", "cut", "polygon", "superellipse"):
            raise ValueError("unknown shape kind")
        if self.kind == "polygon":
            if not 3 <= len(self.vertices) <= 4096:
                raise ValueError("expected 3 to 4096 points")
            for x, y in self.vertices:
                if not (0 <= x <= 1 and 0 <= y <= 1):
                    raise ValueError("polygon coordinates must be in [0, 1]")
            if len(set(self.vertices)) < 3:
                raise ValueError("expected at least three different points")
        if self.kind == "superellipse":
            _validate(self.exponent)
            if not 2 <= self.exponent <= 32:
                raise ValueError("exponent must be between 2 and 32")
        if self.corner_radii is not None:
            if not isinstance(self.corner_radii, tuple) or len(self.corner_radii) != 4:
                raise ValueError("expected a tuple of four radii")
            for value in self.corner_radii:
                _validate(value)
            if self.radius != max(self.corner_radii):
                raise ValueError("use Shape.corners() for mixed radii")

    @property
    def outline(self) -> Shape | None:
        return None if self.kind == "rounded" else self

    @lru_cache(maxsize=256)
    def points(self, width: float, height: float) -> Points:
        """Local coordinates for a closed outline. Rounded rectangles use native radii."""
        if self.kind == "cut":
            a, b, c, d = self.corner_radii or (self.radius,) * 4
            scale = min(
                1.0, width / max(a + b, c + d, 1e-12), height / max(a + d, b + c, 1e-12)
            )
            a, b, c, d = a * scale, b * scale, c * scale, d * scale
            return (
                (a, 0),
                (width - b, 0),
                (width, b),
                (width, height - c),
                (width - c, height),
                (d, height),
                (0, height - d),
                (0, a),
            )
        if self.kind == "superellipse":

            def axis(t: float) -> float:
                return (1 + copysign(abs(t) ** (2 / self.exponent), t)) / 2

            steps = max(64, min(512, int(max(width, height) ** 0.5) * 8))
            return tuple(
                (
                    width * axis(cos(i * 2 * pi / steps)),
                    height * axis(sin(i * 2 * pi / steps)),
                )
                for i in range(steps)
            )
        return tuple((x * width, y * height) for x, y in self.vertices)

    def contains(self, x: float, y: float, width: float, height: float) -> bool:
        if width <= 0 or height <= 0 or not (0 <= x <= width and 0 <= y <= height):
            return False
        if self.kind == "rounded":
            a, b, c, d = self.corner_radii or (self.radius,) * 4
            for dx, dy, radius in (
                (x, y, a),
                (width - x, y, b),
                (width - x, height - y, c),
                (x, height - y, d),
            ):
                r = min(radius, width / 2, height / 2)
                if dx < r and dy < r:
                    return (dx - r) ** 2 + (dy - r) ** 2 <= r * r
            return True
        points = self.points(width, height)
        ax, ay = points[-1]
        inside = False
        for bx, by in points:
            if (by > y) != (ay > y) and x < (ax - bx) * (y - by) / (ay - by) + bx:
                inside = not inside
            ax, ay = bx, by
        return inside

    @classmethod
    def corners(
        cls, top_left: DpValue, top_right: DpValue, bottom_right: DpValue, bottom_left: DpValue
    ) -> Shape:
        values = (top_left, top_right, bottom_right, bottom_left)
        return cls(max(values, key=lambda v: require_dp(v, "corner radius")), values)

    @classmethod
    def pill(cls) -> Shape:
        return cls(dp(DEFAULT_LAYOUT_RULES.radius_full))


def resolve_shape(shape: Shape | None, radius: float | None, default: float) -> Shape:
    if shape is not None:
        if radius is not None:
            raise ValueError("specify either shape or radius")
        return shape
    return Shape(dp(default if radius is None else radius))


def AbsoluteRoundedCornerShape(
    top_left: DpValue,
    top_right: DpValue | None = None,
    bottom_right: DpValue | None = None,
    bottom_left: DpValue | None = None,
) -> Shape:
    if top_right is None and bottom_right is None and bottom_left is None:
        return Shape(top_left)
    return Shape.corners(
        top_left,
        dp(0) if top_right is None else top_right,
        dp(0) if bottom_right is None else bottom_right,
        dp(0) if bottom_left is None else bottom_left,
    )


def RoundedCornerShape(
    top_start: DpValue = dp(0),
    top_end: DpValue | None = None,
    bottom_end: DpValue | None = None,
    bottom_start: DpValue | None = None,
    *,
    rtl: bool = False,
) -> Shape:
    shape = AbsoluteRoundedCornerShape(top_start, top_end, bottom_end, bottom_start)
    if rtl and shape.corner_radii:
        a, b, c, d = shape.corner_radii
        return Shape.corners(dp(b), dp(a), dp(d), dp(c))
    return shape


def _cut(shape: Shape) -> Shape:
    if shape.corner_radii is None:
        return Shape(dp(shape.radius), kind="cut")
    a, b, c, d = shape.corner_radii
    return Shape(dp(shape.radius), (dp(a), dp(b), dp(c), dp(d)), "cut")


def AbsoluteCutCornerShape(
    top_left: DpValue,
    top_right: DpValue | None = None,
    bottom_right: DpValue | None = None,
    bottom_left: DpValue | None = None,
) -> Shape:
    shape = AbsoluteRoundedCornerShape(top_left, top_right, bottom_right, bottom_left)
    return _cut(shape)


def CutCornerShape(
    top_start: DpValue = dp(0),
    top_end: DpValue | None = None,
    bottom_end: DpValue | None = None,
    bottom_start: DpValue | None = None,
    *,
    rtl: bool = False,
) -> Shape:
    shape = RoundedCornerShape(top_start, top_end, bottom_end, bottom_start, rtl=rtl)
    return _cut(shape)


def GenericShape(points: Iterable[tuple[float, float]]) -> Shape:
    """A closed polygon in normalized, clockwise or counterclockwise coordinates."""
    return Shape(dp(0), kind="polygon", vertices=tuple((x, y) for x, y in points))


def SquircleShape(exponent: float = 4) -> Shape:
    return Shape(dp(0), kind="superellipse", exponent=exponent)


def PolygonShape(sides: int, *, rotation: float = -90) -> Shape:
    """Regular vertices stretched to fill the bounds. Rotation is in degrees."""
    if type(sides) is not int or not 3 <= sides <= 4096:
        raise ValueError("expected 3 to 4096 sides")
    angles = [(rotation / 180 + 2 * i / sides) * pi for i in range(sides)]
    xs, ys = [cos(a) for a in angles], [sin(a) for a in angles]
    left, top = min(xs), min(ys)
    w, h = max(xs) - left, max(ys) - top
    return GenericShape(((x - left) / w, (y - top) / h) for x, y in zip(xs, ys))


def StarShape(points: int = 5, inner_radius: float = 0.48) -> Shape:
    if type(points) is not int or not 3 <= points <= 2048 or not 0 < inner_radius < 1:
        raise ValueError("expected 3 to 2048 tips and an inner radius between 0 and 1")
    vertices = []
    for i in range(2 * points):
        r = 0.5 if i % 2 == 0 else inner_radius / 2
        vertices.append(
            (0.5 + r * sin(pi * i / points), 0.5 - r * cos(pi * i / points))
        )
    return GenericShape(vertices)


RectangleShape = Shape(dp(0))
CircleShape = PillShape = Shape.pill()
OvalShape = SquircleShape(2)


class Shapes:
    """Reusable shapes. A fully rounded square is a circle."""

    rectangle = RectangleShape
    extra_small = Shape(dp(DEFAULT_LAYOUT_RULES.radius_xs))
    small = Shape(dp(DEFAULT_LAYOUT_RULES.radius_sm))
    medium = Shape(dp(DEFAULT_LAYOUT_RULES.radius_md))
    large = Shape(dp(DEFAULT_LAYOUT_RULES.radius_lg))
    extra_large = Shape(dp(DEFAULT_LAYOUT_RULES.radius_xl))
    pill = PillShape
    circle = CircleShape
    oval = OvalShape
    squircle = SquircleShape()
    cut = CutCornerShape(dp(medium.radius))
    diamond = PolygonShape(4)
    triangle = PolygonShape(3)
    pentagon = PolygonShape(5)
    hexagon = PolygonShape(6, rotation=0)
    octagon = PolygonShape(8, rotation=22.5)
    star = StarShape()
    leaf = Shape.corners(dp(pill.radius), dp(0), dp(pill.radius), dp(0))
    arch = Shape.corners(dp(pill.radius), dp(pill.radius), dp(0), dp(0))
    ticket = CutCornerShape(dp(12), dp(0), dp(12), dp(0))
    top = Shape.corners(dp(large.radius), dp(large.radius), dp(0), dp(0))
    bottom = Shape.corners(dp(0), dp(0), dp(large.radius), dp(large.radius))
    left = Shape.corners(dp(pill.radius), dp(0), dp(0), dp(pill.radius))
    right = Shape.corners(dp(0), dp(pill.radius), dp(pill.radius), dp(0))


__all__ = [
    "Shape",
    "Shapes",
    "RectangleShape",
    "CircleShape",
    "PillShape",
    "OvalShape",
    "SquircleShape",
    "RoundedCornerShape",
    "AbsoluteRoundedCornerShape",
    "CutCornerShape",
    "AbsoluteCutCornerShape",
    "GenericShape",
    "PolygonShape",
    "StarShape",
]
