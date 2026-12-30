"""ViewModel/store imports and composable model lookup."""
from __future__ import annotations

from collections.abc import Callable
from typing import TypeVar

from .composition_local import LocalSavedStateHandle, LocalViewModelStoreOwner
from .lifecycle import ViewModel, ViewModelProvider, ViewModelStore
from .saved_state import SavedStateHandle

VM = TypeVar("VM", bound=ViewModel)


def view_model(
    model_type: type[VM],
    *,
    key: str | None = None,
    factory: Callable[[], VM] | None = None,
    owner=None,
) -> VM:
    """Get a model from the current composition owner or an explicit owner."""
    resolved_owner = owner if owner is not None else LocalViewModelStoreOwner.current
    if resolved_owner is None:
        raise RuntimeError(
            "view_model() requires an Activity or NavBackStackEntry owner; "
            "pass owner= explicitly outside composition"
        )
    store = getattr(resolved_owner, "view_model_store", None)
    if not isinstance(store, ViewModelStore):
        raise TypeError("view model owner must expose a ViewModelStore")
    return ViewModelProvider(store).get(model_type, key=key, factory=factory)


def saved_state_view_model(
    model_type: type[VM],
    *,
    key: str | None = None,
    factory: Callable[[SavedStateHandle], VM] | None = None,
    owner=None,
) -> VM:
    """Create a model with the active Activity/entry ``SavedStateHandle``.

    ``factory`` receives the handle. By default ``model_type(handle)`` is
    called, making saved-state requirements explicit in the model constructor.
    """
    # Never bind a different owner's store to the ambient activity's handle.
    handle = getattr(owner, "saved_state_handle", None)
    if handle is None and (owner is None or owner is LocalViewModelStoreOwner.current):
        handle = LocalSavedStateHandle.current
    if handle is None:
        raise RuntimeError(
            "saved_state_view_model() requires an Activity or NavBackStackEntry"
        )
    resolved_factory = factory if factory is not None else model_type
    if not callable(resolved_factory):
        raise TypeError("saved-state view model factory must be callable")
    return view_model(
        model_type,
        key=key,
        factory=lambda: resolved_factory(handle),
        owner=owner,
    )


__all__ = [
    "ViewModel",
    "ViewModelProvider",
    "ViewModelStore",
    "saved_state_view_model",
    "view_model",
]