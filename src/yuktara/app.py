"""Canonical application, window, and activity APIs for Yuktara-UI."""
from __future__ import annotations

from importlib import import_module
from typing import Any

_LAZY_IMPORTS: dict[str, tuple[str, str]] = {
    "Activity": ("compose.activity", "Activity"),
    "App": ("yuktara.ui.window", "AppWindow"),
    "AppWindow": ("yuktara.ui.window", "AppWindow"),
    "ComponentActivity": ("compose.activity", "ComponentActivity"),
    "DesktopApp": ("compose.application", "DesktopApp"),
    "LocalWindow": ("compose.composition_local", "LocalWindow"),
    "TitleBar": ("compose.application", "TitleBar"),
    "WebFrame": ("compose.application", "WebFrame"),
    "WebStyle": ("compose.application", "WebStyle"),
    "run_app": ("compose.application", "run_app"),
    "set_content": ("yuktara.ui.window", "set_content"),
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
