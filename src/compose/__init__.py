"""Declarative composition, native activities, state, and lifecycle APIs."""
from __future__ import annotations

from importlib import import_module
from threading import Lock
from typing import TYPE_CHECKING, Any

from reactivity.state import (
    DerivedState,
    State,
    composable,
    derived_state_of,
    disposable_effect,
    flush_recompositions,
    launched_effect,
    mutable_state_of,
    remember,
    side_effect,
)

if TYPE_CHECKING:
    from .activity import Activity, ComponentActivity
    from .composition_local import (
        LocalNavController,
        LocalSavedStateHandle,
        LocalViewModelStoreOwner,
    )
    from .lifecycle import (
        LifecycleEvent,
        LifecycleOwner,
        LifecycleRegistry,
        LifecycleState,
        ViewModel,
        ViewModelProvider,
        ViewModelStore,
        ViewModelStoreOwner,
    )
    from .navigation import (
        NavBackStackEntry,
        NavController,
        NavDestination,
        NavHost,
        current_nav_controller,
        remember_nav_controller,
    )
    from .saved_state import SavedStateHandle
    from .viewmodel import saved_state_view_model, view_model

_LAZY_LOCK = Lock()

_LAZY_IMPORTS: dict[str, str] = {
    # Activity
    "Activity": ".activity",
    "ComponentActivity": ".activity",
    # Composition locals
    "LocalNavController": ".composition_local",
    "LocalSavedStateHandle": ".composition_local",
    "LocalViewModelStoreOwner": ".composition_local",
    # Lifecycle & ViewModel
    "LifecycleEvent": ".lifecycle",
    "LifecycleOwner": ".lifecycle",
    "LifecycleRegistry": ".lifecycle",
    "LifecycleState": ".lifecycle",
    "ViewModel": ".lifecycle",
    "ViewModelProvider": ".lifecycle",
    "ViewModelStore": ".lifecycle",
    "ViewModelStoreOwner": ".lifecycle",
    # Navigation
    "NavBackStackEntry": ".navigation",
    "NavController": ".navigation",
    "NavDestination": ".navigation",
    "NavHost": ".navigation",
    "current_nav_controller": ".navigation",
    "remember_nav_controller": ".navigation",
    # Saved state & ViewModel helpers
    "SavedStateHandle": ".saved_state",
    "saved_state_view_model": ".viewmodel",
    "view_model": ".viewmodel",
}

__all__ = [
    # State & effects (re-exported from reactivity.state)
    "DerivedState",
    "State",
    "composable",
    "derived_state_of",
    "disposable_effect",
    "flush_recompositions",
    "launched_effect",
    "mutable_state_of",
    "remember",
    "side_effect",
    # Lazy exports
    *_LAZY_IMPORTS.keys(),
]


def __getattr__(name: str) -> Any:
    module_path = _LAZY_IMPORTS.get(name)
    if module_path is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    with _LAZY_LOCK:
        if name in globals():
            return globals()[name]
        module = import_module(module_path, __name__)
        value = getattr(module, name)
        globals()[name] = value
        return value


def __dir__() -> list[str]:
    return sorted(__all__)