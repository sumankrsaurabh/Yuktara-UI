"""ViewModel/store imports and composable model lookup."""

from .lifecycle import ViewModel, ViewModelProvider, ViewModelStore
from .composition_local import LocalSavedStateHandle, LocalViewModelStoreOwner


def view_model(model_type, *, key: str | None = None, factory=None, owner=None):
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


def saved_state_view_model(model_type, *, key: str | None = None, factory=None):
    """Create a model with the active Activity/entry ``SavedStateHandle``.

    ``factory`` receives the handle. By default ``model_type(handle)`` is
    called, making saved-state requirements explicit in the model constructor.
    """
    handle = LocalSavedStateHandle.current
    if handle is None:
        raise RuntimeError(
            "saved_state_view_model() requires an Activity or NavBackStackEntry"
        )
    resolved_factory = factory if factory is not None else model_type
    return view_model(
        model_type,
        key=key,
        factory=lambda: resolved_factory(handle),
    )


__all__ = [
    "ViewModel", "ViewModelProvider", "ViewModelStore", "saved_state_view_model",
    "view_model",
]
