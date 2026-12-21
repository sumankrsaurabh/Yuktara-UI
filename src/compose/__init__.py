"""Declarative composition, native activities, state, and lifecycle APIs."""

from .state import (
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

__all__ = [
    "Activity",
    "ComponentActivity",
    "LifecycleEvent",
    "LifecycleOwner",
    "LifecycleRegistry",
    "LifecycleState",
    "LocalSavedStateHandle",
    "LocalNavController",
    "LocalViewModelStoreOwner",
    "NavBackStackEntry",
    "NavController",
    "NavDestination",
    "NavHost",
    "current_nav_controller",
    "remember_nav_controller",
    "SavedStateHandle",
    "State",
    "DerivedState",
    "ViewModel",
    "ViewModelProvider",
    "ViewModelStore",
    "ViewModelStoreOwner",
    "composable",
    "flush_recompositions",
    "mutable_state_of",
    "derived_state_of",
    "remember",
    "side_effect",
    "disposable_effect",
    "launched_effect",
    "saved_state_view_model",
    "view_model",
]


def __getattr__(name: str):
    if name in {"Activity", "ComponentActivity"}:
        from .activity import Activity, ComponentActivity

        return {"Activity": Activity, "ComponentActivity": ComponentActivity}[name]
    if name in {
        "NavBackStackEntry", "NavController", "NavDestination", "NavHost",
        "current_nav_controller", "remember_nav_controller",
    }:
        from . import navigation

        return getattr(navigation, name)
    if name in {
        "LocalNavController", "LocalSavedStateHandle", "LocalViewModelStoreOwner",
    }:
        from . import composition_local

        return getattr(composition_local, name)
    if name == "SavedStateHandle":
        from .saved_state import SavedStateHandle

        return SavedStateHandle
    if name == "view_model":
        from .viewmodel import view_model

        return view_model
    if name == "saved_state_view_model":
        from .viewmodel import saved_state_view_model

        return saved_state_view_model
    if name in {
        "LifecycleEvent", "LifecycleRegistry", "LifecycleState", "ViewModel",
        "ViewModelProvider", "ViewModelStore", "LifecycleOwner",
        "ViewModelStoreOwner",
    }:
        from . import lifecycle

        return getattr(lifecycle, name)
    raise AttributeError(f"module 'compose' has no attribute {name!r}")
