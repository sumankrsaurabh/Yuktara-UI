"""Public, backend-neutral custom drawing primitives for Yuktara UI.

Application painters receive CanvasContext rather than a raw Skia canvas.
The context deliberately exposes a small portable vocabulary; backend-specific
objects remain private to the renderer adapter.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite
from typing import Callable, Iterable

from .layout import LayoutNode, Size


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
        return self.__renderer.save()

    def restore(self):
        return self.__renderer.restore()

    def clip_rect(self, x, y, width, height):
        self.__renderer.clip_rect(x, y, width, height)

    def translate(self, x: float, y: float):
        self.__renderer._canvas.translate(_number(x, "x"), _number(y, "y"))

    def scale(self, x: float, y: float | None = None):
        sx = _number(x, "x scale")
        sy = sx if y is None else _number(y, "y scale")
        if sx == 0 or sy == 0:
            raise ValueError("Canvas scale cannot be zero")
        self.__renderer._canvas.scale(sx, sy)

    def rotate(self, degrees: float, *, pivot_x: float = 0, pivot_y: float = 0):
        angle = _number(degrees, "degrees")
        px = _number(pivot_x, "pivot_x")
        py = _number(pivot_y, "pivot_y")
        self.__renderer._canvas.rotate(angle, px, py)

    def draw_rect(self, x, y, width, height, paint: Paint, *, radius: float = 0):
        self._check_paint(paint)
        if paint.style == "fill":
            self.__renderer.draw_rect(x, y, width, height, paint.color, radius=radius)
        else:
            self.__renderer.draw_stroke_rect(x, y, width, height, paint.color,
                                             stroke_width=paint.stroke_width, radius=radius)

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
        skia = self.__renderer._module()
        native = skia.Path()
        has_current = False
        for command in path.commands:
            op, *values = command
            if op == "move":
                native.moveTo(*values)
                has_current = True
            elif op == "line":
                if not has_current:
                    raise ValueError("A path must begin with move_to before line_to")
                native.lineTo(*values)
            elif op == "quad":
                if not has_current:
                    raise ValueError("A path must begin with move_to before quad_to")
                native.quadTo(*values)
            elif op == "cubic":
                if not has_current:
                    raise ValueError("A path must begin with move_to before cubic_to")
                native.cubicTo(*values)
            elif op == "close":
                native.close()
            else:
                raise ValueError(f"Unknown path command: {op}")
        native_paint = skia.Paint(AntiAlias=paint.anti_alias, Color=paint.color)
        native_paint.setStyle(
            skia.Paint.kFill_Style if paint.style == "fill" else skia.Paint.kStroke_Style
        )
        if paint.style == "stroke":
            native_paint.setStrokeWidth(paint.stroke_width)
        self.__renderer._canvas.drawPath(native, native_paint)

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
    Always use save()/restore() around local transforms and clips.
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
        node.paint_callback = lambda renderer, arranged: self.painter(
            CanvasContext(renderer, arranged.bounds)
        )
        node.accessibility_role = "image"
        node.accessibility_label = self.accessibility_label or "Custom graphic"
        return node


__all__ = ["CanvasContext", "CustomPaint", "Paint", "Path"]
