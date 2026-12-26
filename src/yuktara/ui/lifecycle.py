"""Lifecycle, state, transaction, and effect APIs for UI screens."""
from __future__ import annotations

from compose.lifecycle import LifecycleOwner, ViewModel
from compose.state import (
    DerivedState,
    State,
    composable,
    derived_state_of,
    disposable_effect,
    flush_recompositions,
    launched_effect,
    mutable_state_of,
    remember,
    remember_updated_state,
    side_effect,
    snapshot_transaction,
)


def remember_state(initial_value, *keys):
    """Return a remembered mutable state value scoped to the current composition."""
    return remember(lambda: mutable_state_of(initial_value), *keys)


__all__ = [
    "DerivedState",
    "LifecycleOwner",
    "State",
    "ViewModel",
    "composable",
    "derived_state_of",
    "disposable_effect",
    "flush_recompositions",
    "launched_effect",
    "mutable_state_of",
    "remember",
    "remember_state",
    "remember_updated_state",
    "side_effect",
    "snapshot_transaction",
]
