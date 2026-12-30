"""Canonical screen navigation APIs for Yuktara-UI apps."""
from __future__ import annotations

from importlib import import_module
from typing import Any

_LAZY_IMPORTS: dict[str, tuple[str, str]] = {
    "LocalNavController": ("compose.composition_local", "LocalNavController"),
    "NavBackStackEntry": ("compose.navigation", "NavBackStackEntry"),
    "NavController": ("compose.navigation", "NavController"),
    "NavDestination": ("compose.navigation", "NavDestination"),
    "NavHost": ("compose.navigation", "NavHost"),
    "current_nav_controller": ("compose.navigation", "current_nav_controller"),
    "remember_nav_controller": ("compose.navigation", "remember_nav_controller"),
}

__all__ = sorted(_LAZY_IMPORTS)


def __getattr__(name: str) -> Any:
    target = _LAZY_IMPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attr_name = target
    value = getattr(import_module(module_name), attr_name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return list(__all__)
