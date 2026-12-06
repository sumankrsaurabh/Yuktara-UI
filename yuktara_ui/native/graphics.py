"""Public, backend-neutral custom drawing primitives for Yuktara UI.

Application painters receive CanvasContext rather than a raw Skia canvas.
The context deliberately exposes a small portable vocabulary; backend-specific
objects remain private to the renderer adapter.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from math import isfinite
from typing import Callable, Iterator

from .layout import LayoutNode, Rect, Size


def _number(value, name: str, *, nonnegative: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite number")
    result = float(value)
    if not isfinite(result) or (nonnegative and result < 0):
        raise ValueError(f"{name} is outside its valid range")
    return result


@dataclass(frozen=True, slots=True)
class Path:
    """Immutable vector path assembled from move/line/cubic/quad/close commands."""
    commands: tuple[tuple, ...] = ()

    def _append(self, command: tuple) -> "Path":
        return Path((*self.commands, command))

    def move_to(self, x: float, y: float) -> "Path":
        return self._append(("move", _number(x, "x"), _number(y, "y")))

    def line_to(self, x: float, y: float) -> "Path":
        return self._append(("line", _number(x, "x"), _number(y, "y")))

    def quad_to(self, cx: float, cy: float, x: float, y: float) -> "Path":
        return self._append(("quad", _number(cx, "cx"), _number(cy, "cy"), _number(x, "x"), _number(y, "y")))

    def cubic_to(self, c1x: float, c1y: float, c2x: float, c2y: float, x: float, y: float) -> "Path":
        return self._append(("cubic", *(_number(v, n) for v, n in zip(
            (c1x, c1y, c2x, c2y, x, y),
            ("c1x", "c1y", "c2x", "c2y", "x", "y"),
        ))))

    def close(self) -> "Path":
        return self._append(("close",))

    def __post_init__(self):
        if not isinstance(self.commands, tuple):
            raise TypeError("Path commands must be a tuple")



@dataclass(frozen=True, slots=True)
class LinearGradient:
    """Portable multi-stop linear gradient for rectangular surfaces."""
    colors: tuple[int, ...]
    vertical: bool = False
    start: tuple[float, float] | None = None
    end: tuple[float, float] | None = None

    def __post_init__(self):
        if not isinstance(self.colors, tuple) or len(self.colors) < 2:
            raise ValueError("LinearGradient requires at least two ARGB colors")
        if any(isinstance(color, bool) or not isinstance(color, int) or not 0 <= color <= 0xFFFFFFFF for color in self.colors):
            raise ValueError("Gradient colors must be 32-bit ARGB integers")
        if not isinstance(self.vertical, bool):
            raise TypeError("vertical must be a boolean")
        for name in ("start", "end"):
            point = getattr(self, name)
            if point is not None:
                if not isinstance(point, tuple) or len(point) != 2:
                    raise ValueError(f"{name} must be a pair of coordinates")
                _number(point[0], f"{name}.x")
                _number(point[1], f"{name}.y")
        if (self.start is None) != (self.end is None):
            raise ValueError("start and end must be supplied together")
        if self.start == self.end and self.start is not None:
            raise ValueError("LinearGradient start and end must differ")


@dataclass(frozen=True, slots=True)
class RadialGradient:
    """Portable radial gradient centered in logical canvas coordinates."""
    colors: tuple[int, ...]
    center_x: float
    center_y: float
    radius: float

    def __post_init__(self):
        if not isinstance(self.colors, tuple) or len(self.colors) < 2:
            raise ValueError("RadialGradient requires at least two ARGB colors")
        if any(isinstance(color, bool) or not isinstance(color, int) or not 0 <= color <= 0xFFFFFFFF for color in self.colors):
            raise ValueError("Gradient colors must be 32-bit ARGB integers")
        _number(self.center_x, "center_x")
        _number(self.center_y, "center_y")
        _number(self.radius, "radius", nonnegative=True)
        if self.radius == 0:
            raise ValueError("RadialGradient radius must be positive")

@dataclass(frozen=True, slots=True)
class Paint:
    """Portable fill/stroke style for custom vector drawing."""
    color: int = 0xFF202124
    style: str = "fill"
    stroke_width: float = 1.0
    anti_alias: bool = True

    def __post_init__(self):
        if isinstance(self.color, bool) or not isinstance(self.color, int) or not 0 <= self.color <= 0xFFFFFFFF:
            raise ValueError("Paint color must be a 32-bit ARGB integer")
        if self.style not in {"fill", "stroke"}:
            raise ValueError("Paint style must be 'fill' or 'stroke'")
        _number(self.stroke_width, "stroke_width", nonnegative=True)
        if self.style == "stroke" and self.stroke_width <= 0:
            raise ValueError("Stroke paint requires a positive stroke_width")
        if not isinstance(self.anti_alias, bool):
            raise TypeError("anti_alias must be a boolean")


class CanvasContext:
    """Safe drawing facade passed to a CustomPaint painter callback."""

    def __init__(self, renderer, bounds):
        self.__renderer = renderer
        self.bounds = bounds

    def save(self):
        """Save the renderer state. Pair with restore(), or prefer saved()."""
        return self.__renderer.save()

    def restore(self):
        """Restore the most recently saved renderer state."""
        return self.__renderer.restore()

    @contextmanager
    def saved(self) -> Iterator["CanvasContext"]:
        """Restore drawing state even when the drawing block raises.

        Use this around transforms, clipping and temporary compositing state.
        """
        self.save()
        try:
            yield self
        finally:
            self.restore()

    @contextmanager
    def transformed(
        self, *, x: float = 0, y: float = 0,
        scale: float | tuple[float, float] = 1,
        rotation: float = 0,
        pivot_x: float = 0, pivot_y: float = 0,
    ) -> Iterator["CanvasContext"]:
        """Apply a local transform for one block, then restore the prior state.

        Transform order is translate, rotate, then scale. A scalar scale applies
        uniformly; a pair supplies independent x/y scales.
        """
        tx, ty = _number(x, "x"), _number(y, "y")
        if isinstance(scale, tuple):
            if len(scale) != 2:
                raise ValueError("scale tuple must contain exactly two values")
            sx, sy = (_number(scale[0], "x scale"), _number(scale[1], "y scale"))
        else:
            sx = sy = _number(scale, "scale")
        if sx == 0 or sy == 0:
            raise ValueError("Canvas scale cannot be zero")
        angle = _number(rotation, "rotation")
        px, py = _number(pivot_x, "pivot_x"), _number(pivot_y, "pivot_y")
        with self.saved():
            if tx or ty:
                self.translate(tx, ty)
            if angle:
                self.rotate(angle, pivot_x=px, pivot_y=py)
            if sx != 1 or sy != 1:
                self.scale(sx, sy)
            yield self

    @contextmanager
    def clipped_rect(self, x, y, width, height) -> Iterator["CanvasContext"]:
        """Clip drawing to a rectangle for one block without leaking the clip."""
        with self.saved():
            self.clip_rect(x, y, width, height)
            yield self

    def clip_rect(self, x, y, width, height):
        self.__renderer.clip_rect(x, y, width, height)

    def translate(self, x: float, y: float):
        self.__renderer.translate(_number(x, "x"), _number(y, "y"))

    def scale(self, x: float, y: float | None = None):
        sx = _number(x, "x scale")
        sy = sx if y is None else _number(y, "y scale")
        if sx == 0 or sy == 0:
            raise ValueError("Canvas scale cannot be zero")
        self.__renderer.scale(sx, sy)

    def rotate(self, degrees: float, *, pivot_x: float = 0, pivot_y: float = 0):
        angle = _number(degrees, "degrees")
        px = _number(pivot_x, "pivot_x")
        py = _number(pivot_y, "pivot_y")
        self.__renderer.rotate(angle, pivot_x=px, pivot_y=py)

    def draw_rect(self, x, y, width, height, paint: Paint, *, radius: float = 0):
        self._check_paint(paint)
        if paint.style == "fill":
            self.__renderer.draw_rect(x, y, width, height, paint.color, radius=radius)
        else:
            self.__renderer.draw_stroke_rect(x, y, width, height, paint.color,
                                             stroke_width=paint.stroke_width, radius=radius)

    def draw_linear_gradient_rect(self, x, y, width, height, gradient: LinearGradient, *, radius=0):
        if not isinstance(gradient, LinearGradient):
            raise TypeError("gradient must be a LinearGradient")
        self.__renderer.draw_linear_gradient_rect(
            x, y, width, height, gradient.colors,
            vertical=gradient.vertical, start=gradient.start, end=gradient.end, radius=radius,
        )

    def draw_gradient_path(self, path: Path, gradient: LinearGradient):
        if not isinstance(path, Path) or not isinstance(gradient, LinearGradient):
            raise TypeError("draw_gradient_path requires a Path and LinearGradient")
        self.__renderer.draw_gradient_path(
            path.commands, gradient.colors, start=gradient.start, end=gradient.end,
            vertical=gradient.vertical,
        )

    def clip_path(self, path: Path):
        if not isinstance(path, Path):
            raise TypeError("path must be a Path")
        if path.commands:
            self.__renderer.clip_path(path.commands)

    @contextmanager
    def clipped_path(self, path: Path) -> Iterator["CanvasContext"]:
        """Clip drawing to a vector path for one exception-safe block."""
        with self.saved():
            self.clip_path(path)
            yield self

    def draw_radial_gradient_rect(self, x, y, width, height, gradient: RadialGradient, *, radius=0):
        if not isinstance(gradient, RadialGradient):
            raise TypeError("gradient must be a RadialGradient")
        self.__renderer.draw_radial_gradient_rect(
            x, y, width, height, gradient.center_x, gradient.center_y,
            gradient.radius, gradient.colors, radius=radius,
        )

    def draw_line(self, x1, y1, x2, y2, paint: Paint):
        self._check_paint(paint)
        self.__renderer.draw_line(x1, y1, x2, y2, paint.color,
                                  stroke_width=paint.stroke_width if paint.style == "stroke" else 1.0)

    def draw_circle(self, cx, cy, radius, paint: Paint):
        self._check_paint(paint)
        self.__renderer.draw_circle(cx, cy, radius, paint.color,
                                    stroke_width=paint.stroke_width if paint.style == "stroke" else None)

    def draw_path(self, path: Path, paint: Paint):
        self._check_paint(paint)
        if not isinstance(path, Path):
            raise TypeError("path must be a Path")
        if not path.commands:
            return
        draw_path = getattr(self.__renderer, "draw_path", None)
        if not callable(draw_path):
            raise NotImplementedError("The active renderer does not support custom vector paths")
        draw_path(path.commands, color=paint.color, style=paint.style,
                  stroke_width=paint.stroke_width, anti_alias=paint.anti_alias)

    def draw_text(self, text: str, x: float, baseline_y: float, *, color=0xFF202124, font=None):
        self.__renderer.draw_text(text, x, baseline_y, color=color, font=font)

    def draw_image(self, source, x, y, width, height, *, fit="contain", radius=0, opacity=1.0):
        self.__renderer.draw_image(source, x, y, width, height, fit=fit, radius=radius, opacity=opacity)

    @staticmethod
    def _check_paint(paint):
        if not isinstance(paint, Paint):
            raise TypeError("paint must be a Paint instance")


@dataclass
class CustomPaint:
    """Layout component for application-owned vector drawing.

    The painter is called after the node background and before its children.
    Its coordinate origin is the top-left of this component; the renderer
    translates and clips the painter to the component bounds automatically.
    Use save()/restore() or the scoped CanvasContext helpers for local effects.
    """
    painter: Callable[[CanvasContext], None]
    width: float | str | None = None
    height: float | str | None = None
    background: int | None = None
    key: str | None = None
    accessibility_label: str | None = None

    def __post_init__(self):
        if not callable(self.painter):
            raise TypeError("CustomPaint painter must be callable")
        for name in ("width", "height"):
            value = getattr(self, name)
            if value is not None and not isinstance(value, str):
                _number(value, name, nonnegative=True)
        if self.background is not None and (
            isinstance(self.background, bool) or not isinstance(self.background, int)
        ):
            raise TypeError("background must be an ARGB integer or None")
        if self.accessibility_label is not None and not self.accessibility_label.strip():
            raise ValueError("accessibility_label cannot be empty")

    def build(self) -> LayoutNode:
        node = LayoutNode.box(
            width=self.width,
            height=self.height,
            background=self.background,
            key=self.key,
        )
        def paint_local(renderer, arranged):
            bounds = arranged.bounds
            renderer.save()
            try:
                renderer.translate(bounds.x, bounds.y)
                renderer.clip_rect(0, 0, bounds.width, bounds.height)
                self.painter(
                    CanvasContext(
                        renderer,
                        Rect(0, 0, bounds.width, bounds.height),
                    )
                )
            finally:
                renderer.restore()

        node.paint_callback = paint_local
        node.accessibility_role = "image"
        node.accessibility_label = self.accessibility_label or "Custom graphic"
        return node


__all__ = ["CanvasContext", "CustomPaint", "LinearGradient", "Paint", "Path", "RadialGradient"]
