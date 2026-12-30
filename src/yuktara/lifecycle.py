"""Canonical lifecycle, ViewModel, and saved-state APIs."""
from __future__ import annotations

from importlib import import_module
from typing import Any

_LAZY_IMPORTS: dict[str, tuple[str, str]] = {
    "LifecycleEvent": ("compose.lifecycle", "LifecycleEvent"),
    "LifecycleOwner": ("compose.lifecycle", "LifecycleOwner"),
    "LifecycleRegistry": ("compose.lifecycle", "LifecycleRegistry"),
    "LifecycleState": ("compose.lifecycle", "LifecycleState"),
    "LocalSavedStateHandle": ("compose.composition_local", "LocalSavedStateHandle"),
    "LocalViewModelStoreOwner": ("compose.composition_local", "LocalViewModelStoreOwner"),
    "SavedStateHandle": ("compose.saved_state", "SavedStateHandle"),
    "ViewModel": ("compose.lifecycle", "ViewModel"),
    "ViewModelProvider": ("compose.lifecycle", "ViewModelProvider"),
    "ViewModelStore": ("compose.lifecycle", "ViewModelStore"),
    "ViewModelStoreOwner": ("compose.lifecycle", "ViewModelStoreOwner"),
    "saved_state_view_model": ("compose.viewmodel", "saved_state_view_model"),
    "view_model": ("compose.viewmodel", "view_model"),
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
