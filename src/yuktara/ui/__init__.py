"""Core app-facing UI components, modifiers, and themes (lazy-loaded)."""
from __future__ import annotations

from importlib import import_module
from typing import Any

_WIDGET_EXPORTS = (
    "Box",
    "Button",
    "Canvas",
    "Column",
    "Icon",
    "Image",
    "Row",
    "Spacer",
    "Surface",
    "Text",
)

_EXTRA_EXPORTS = {
    "Modifier": ("compose.modifier", "Modifier"),
    "NativeTheme": ("core.theme", "NativeTheme"),
    "SystemThemeObserver": ("core.theme", "SystemThemeObserver"),
    "UI": ("compose.dsl", "UI"),
    "detect_system_dark": ("core.theme", "detect_system_dark"),
}

__all__ = [*_WIDGET_EXPORTS, *sorted(_EXTRA_EXPORTS)]


def __getattr__(name: str) -> Any:
    if name in _WIDGET_EXPORTS:
        mod = import_module("components.material3")
        value = getattr(mod, name)
        globals()[name] = value
        return value
    target = _EXTRA_EXPORTS.get(name)
    if target is not None:
        mod = import_module(target[0])
        value = getattr(mod, target[1])
        globals()[name] = value
        return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    return sorted(__all__)
