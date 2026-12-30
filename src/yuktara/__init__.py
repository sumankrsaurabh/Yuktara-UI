"""Public application API for Yuktara UI (lazy-loaded via PEP 562)."""
from __future__ import annotations

from importlib import import_module
from typing import Any

_SUBMODULES = frozenset({"app", "architecture", "lifecycle", "navigation", "state", "theme", "ui"})

_LAZY_MODULES = {
    "components": "component",
    "DesktopApp": "compose.application",
    "TitleBar": "compose.application",
    "WebFrame": "compose.application",
    "WebStyle": "compose.application",
    "run_app": "compose.application",
    "Modifier": "compose.modifier",
    "composable": "compose.state",
    "derived_state_of": "compose.state",
    "disposable_effect": "compose.state",
    "flush_recompositions": "compose.state",
    "launched_effect": "compose.state",
    "mutable_state_of": "compose.state",
    "remember": "compose.state",
    "remember_updated_state": "compose.state",
    "side_effect": "compose.state",
    "snapshot_transaction": "compose.state",
    "NativeTheme": "core.theme",
    "SystemThemeObserver": "core.theme",
    "detect_system_dark": "core.theme",
    "DocumentParagraph": "core.document",
    "DocumentPaginator": "core.document",
    "PageBreak": "core.document",
    "PageMargins": "core.document",
    "PageSize": "core.document",
    "PageTemplate": "core.document",
    "FontConfig": "core.typography",
    "IconName": "components._lucide",
    "Duration": "core.units",
    "Dp": "core.units",
    "Percent": "core.units",
    "TextUnit": "core.units",
    "dp": "core.units",
    "duration_seconds": "core.units",
    "milliseconds": "core.units",
    "percent": "core.units",
    "seconds": "core.units",
    "sp": "core.units",
    "ParagraphStyle": "text.measure",
    "TextMeasurer": "text.measure",
    "TextStyleSpan": "text.measure",
}

__all__ = [
    *sorted(_SUBMODULES),
    *sorted(_LAZY_MODULES),
    "__version__",
]


def __getattr__(name: str) -> Any:
    if name in _SUBMODULES:
        mod = import_module(f"{__name__}.{name}")
        globals()[name] = mod
        return mod
    if name == "__version__":
        from importlib.metadata import version

        value = version("yuktara-ui")
        globals()["__version__"] = value
        return value
    module_name = _LAZY_MODULES.get(name)
    if module_name is not None:
        mod = import_module(module_name)
        resolved: Any = mod if name == "components" else getattr(mod, name)
        globals()[name] = resolved
        return resolved
    component_mod = import_module("component")
    if hasattr(component_mod, name):
        value = getattr(component_mod, name)
        globals()[name] = value
        return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    component_mod = import_module("component")
    return sorted({*__all__, *getattr(component_mod, "__all__", ())})
