"""Compose-style Clean Architecture & Unidirectional Data Flow (UDF) primitives.

Recommended app layering (all imports come from ``yuktara.*``):

- **State / Domain**: frozen dataclasses subclassing :class:`UiState`
- **ViewModel / Logic**: subclasses of :class:`UiViewModel` owning mutable state
  and exposing explicit intent/event methods (no widget imports)
- **UI**: stateless ``@composable`` functions accepting ``(state, on_event)``
- **App Entry**: ``AppWindow`` / ``Activity`` hosting the root composable
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from threading import RLock
from typing import Any, Generic, TypeVar

from compose.lifecycle import ViewModel
from compose.saved_state import SavedStateHandle
from compose.state import State, mutable_state_of
from reactivity.state import Subscription

T = TypeVar("T")
S = TypeVar("S", bound="UiState")
_SelfT = TypeVar("_SelfT", bound="UiState")


@dataclass(frozen=True, slots=True)
class UiState:
    """Base class for immutable UI state snapshots (Unidirectional Data Flow)."""

    def copy(self: _SelfT, **changes: Any) -> _SelfT:
        """Return a new state snapshot with selected fields replaced."""
        return replace(self, **changes)


class ReadOnlyState(Generic[T]):
    """Observable view that tracks composition reads without exposing writes."""

    __slots__ = ("__source",)

    def __init__(self, source: State[T]) -> None:
        self.__source = source

    @property
    def value(self) -> T:
        return self.__source.value

    def subscribe(self, callback: Callable[[T, T], None]) -> Subscription:
        return self.__source.subscribe(callback)


class UiViewModel(ViewModel, Generic[S]):
    """ViewModel holding an immutable :class:`UiState` inside a reactive ``State``."""

    def __init__(self, initial_state: S) -> None:
        super().__init__()
        self._state: State[S] = mutable_state_of(initial_state)
        self._observable = ReadOnlyState(self._state)

    def bind_saved_state(
        self,
        handle: SavedStateHandle,
        key: str,
        *,
        save: Callable[[S], Any],
        restore: Callable[[Any], S],
    ) -> None:
        """Bind once during construction using an owner-unique key and explicit codecs.

        Only save small serializable values. The owner controls snapshot persistence.
        """
        if key in handle:
            self.set_state(restore(handle[key]))
        else:
            handle[key] = save(self.state)
        lock = RLock()

        def persist(_new: S, _old: S) -> None:
            # Subscriber notifications can arrive out of order across threads.
            with lock:
                if not self.is_cleared:
                    handle[key] = save(self.state)

        subscription = self._state.subscribe(persist)
        self.add_closeable(subscription.cancel)

    @property
    def ui_state(self) -> ReadOnlyState[S]:
        """Reactive state container observed by ``@composable`` screens."""
        return self._observable

    @property
    def state(self) -> S:
        """Current immutable UI state snapshot."""
        return self._state.value

    def set_state(self, new_state: S) -> None:
        """Replace the current UI state snapshot."""
        self._state.value = new_state

    def update_state(self, reducer: Callable[[S], S]) -> S:
        """Atomically derive and publish the next immutable state snapshot."""
        return self._state.update(reducer)


__all__ = [
    "ReadOnlyState",
    "UiState",
    "UiViewModel",
]
