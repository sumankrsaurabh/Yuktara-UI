"""Backend-neutral drawing contract shared by renderers and the tree painter."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

from ..._generated_design_tokens import TOKEN_COLOR_LIGHT_FOREGROUND


@dataclass(frozen=True, slots=True)
class RendererCapabilities:
    """Features a rendering backend can provide without changing widget code."""

    name: str
    hardware_accelerated: bool = False
    images: bool = False
    svg: bool = False
    shaped_text: bool = False
    layers: bool = False
    backdrop_blur: bool = False


@runtime_checkable
class RenderBackend(Protocol):
    """Immediate drawing interface consumed by the retained-tree painter.

    Optional operations such as SVG, image drawing, glyph runs and blur are
    discovered independently, so a backend can implement a useful subset.
    Translation is required because retained CustomPaint nodes establish a
    component-local origin before invoking application drawing callbacks.
    """

    size: Any
    capabilities: RendererCapabilities

    def clear(self, color: int = 0xFFFFFFFF) -> None: ...

    def draw_rect(
        self, x: float, y: float, width: float, height: float, color: int,
        *, radius: float = 0.0,
    ) -> None: ...

    def draw_text(
        self, text: str, x: float, baseline_y: float, *,
        color: int = TOKEN_COLOR_LIGHT_FOREGROUND, font: Any = None,
    ) -> None: ...

    def save(self) -> int: ...

    def restore(self) -> None: ...

    def translate(self, x: float, y: float) -> None: ...

    def clip_rect(self, x: float, y: float, width: float, height: float) -> None: ...
