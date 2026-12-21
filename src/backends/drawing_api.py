"""Backend-neutral rendering contracts and Skia implementation."""

from rendering.backend import (
    RenderBackend,
    RendererCapabilities,
    ResizableRenderBackend,
    TextMeasurerProvider,
    inspect_backend_capabilities,
)
from .renderer import RenderSize, SkiaRenderer
from rendering.tree_painter import LayoutTreePainter, parse_color

__all__ = [
    "LayoutTreePainter",
    "RenderBackend",
    "RenderSize",
    "RendererCapabilities",
    "ResizableRenderBackend",
    "SkiaRenderer",
    "TextMeasurerProvider",
    "inspect_backend_capabilities",
    "parse_color",
]
