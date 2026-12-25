"""Backend-neutral drawing contract shared by renderers and the tree painter."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

from themes._generated_design_tokens import TOKEN_COLOR_LIGHT_FOREGROUND

MAX_BACKEND_NAME_LENGTH = 128

_CAPABILITY_FLAGS = (
    "hardware_accelerated",
    "images",
    "svg",
    "shaped_text",
    "layers",
    "backdrop_blur",
)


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

    def __post_init__(self) -> None:
        if not isinstance(self.name, str):
            raise TypeError("RendererCapabilities.name must be a string")
        if (
            not self.name
            or not self.name.strip()
            or "\x00" in self.name
            or len(self.name) > MAX_BACKEND_NAME_LENGTH
        ):
            raise ValueError(
                f"RendererCapabilities.name must be a non-empty string up to "
                f"{MAX_BACKEND_NAME_LENGTH} chars without null bytes"
            )
        for flag in _CAPABILITY_FLAGS:
            if not isinstance(getattr(self, flag), bool):
                raise TypeError(f"RendererCapabilities.{flag} must be a bool")


_OPTIONAL_CAPABILITY_METHODS: dict[str, str] = {
    "images": "draw_image",
    "svg": "draw_svg",
    "shaped_text": "draw_glyph_run",
    "layers": "save_layer",
    "backdrop_blur": "draw_backdrop_blur",
}


def inspect_backend_capabilities(
    backend: object,
) -> tuple[RendererCapabilities, tuple[str, ...]]:
    """Intersect advertised features with callable methods and report gaps.

    Backend declarations are mandatory. Optional features are enabled only
    when both declared and implemented.
    """
    if backend is None:
        raise TypeError("backend must not be None")
    advertised = getattr(backend, "capabilities", None)
    if not isinstance(advertised, RendererCapabilities):
        raise TypeError("backend.capabilities must be a RendererCapabilities instance")

    supported: dict[str, bool] = {}
    fallbacks: list[str] = []
    for feature, method_name in _OPTIONAL_CAPABILITY_METHODS.items():
        declared = getattr(advertised, feature)
        callable_method = callable(getattr(backend, method_name, None))
        supported[feature] = declared and callable_method
        if declared and not callable_method:
            fallbacks.append(f"{feature}: advertised but {method_name} is unavailable")

    capabilities = RendererCapabilities(
        name=advertised.name,
        hardware_accelerated=advertised.hardware_accelerated,
        **supported,
    )
    return capabilities, tuple(fallbacks)


@runtime_checkable
class RenderBackend(Protocol):
    """Immediate drawing interface consumed by the retained-tree painter.

    Optional operations such as SVG, image drawing, glyph runs and blur are
    discovered independently, so a backend can implement a useful subset.
    """

    size: Any
    capabilities: RendererCapabilities

    def clear(self, color: int = 0xFFFFFFFF) -> None: ...

    def draw_rect(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        color: int,
        *,
        radius: float = 0.0,
    ) -> None: ...

    def draw_text(
        self,
        text: str,
        x: float,
        baseline_y: float,
        *,
        color: int = TOKEN_COLOR_LIGHT_FOREGROUND,
        font: Any = None,
    ) -> None: ...

    def save(self) -> int: ...

    def restore(self) -> None: ...

    def clip_rect(self, x: float, y: float, width: float, height: float) -> None: ...


@runtime_checkable
class TextMeasurerProvider(Protocol):
    """Optional renderer capability for metrics matching its painted fonts."""

    def create_text_measurer(self) -> Any: ...


@runtime_checkable
class ResizableRenderBackend(Protocol):
    """Optional renderer capability for logical size and pixel-scale updates."""

    def resize(self, size: Any) -> None: ...


__all__ = [
    "MAX_BACKEND_NAME_LENGTH",
    "RenderBackend",
    "RendererCapabilities",
    "ResizableRenderBackend",
    "TextMeasurerProvider",
    "inspect_backend_capabilities",
]