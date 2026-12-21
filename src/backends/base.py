"""Shared host contract and operations on the framework's extended painter."""
from __future__ import annotations

from typing import Protocol, runtime_checkable
from core.events import UIEvent
from core.types import Color, Stroke, TextStyle, SafeArea
from core.state import DirtyFlags


@runtime_checkable
class Backend(Protocol):
    def get_window_size(self) -> tuple[float, float]: ...
    def get_scale_factor(self) -> float: ...
    def get_safe_area(self) -> SafeArea: ...
    def clear(self, color: Color) -> None: ...
    def draw_rect(self, x: float, y: float, w: float, h: float, radius: float,
                  fill: Color | None, stroke: Stroke | None) -> None: ...
    def draw_text(self, text: str, x: float, y: float, style: TextStyle) -> None: ...
    def push_clip(self, x: float, y: float, w: float, h: float, radius: float = 0) -> None: ...
    def pop_clip(self) -> None: ...
    def present(self) -> None: ...
    def measure_text(self, text: str, style: TextStyle,
                     max_width: float | None = None) -> tuple[float, float]: ...
    def request_frame(self) -> None: ...
    def poll_or_wait_events(self, timeout_ms: int) -> list[UIEvent]: ...


class DrawingBackend:
    def __init__(self, renderer):
        self.renderer = renderer
        self.dirty = DirtyFlags()
        self.metrics = renderer.create_text_measurer()

    def get_window_size(self):
        return self.renderer.size.width, self.renderer.size.height

    def get_scale_factor(self):
        return self.renderer.size.scale

    def clear(self, color):
        self.renderer.clear(color)

    def draw_rect(self, x, y, w, h, radius, fill, stroke):
        if fill is not None:
            self.renderer.draw_rect(x, y, w, h, fill, radius=radius)
        if stroke is not None:
            self.renderer.draw_stroke_rect(x, y, w, h, stroke.color, radius=radius, stroke_width=stroke.width)

    def draw_text(self, text, x, y, style):
        self.renderer.draw_text(text, x, y, color=style.color, font=style.font)

    def push_clip(self, x, y, w, h, radius=0):
        self.renderer.save()
        self.renderer.clip_rounded_rect(x, y, w, h, radius)

    def pop_clip(self):
        self.renderer.restore()

    def measure_text(self, text, style, max_width=None):
        result = self.metrics.measure(text, style.font, max_width=max_width)
        return result.width, result.height

    def request_frame(self):
        self.dirty.invalidate()
