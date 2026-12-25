"""Small, validated saved-state mapping for activities and destinations."""
from __future__ import annotations

from collections.abc import Iterator, Mapping, MutableMapping
from math import isfinite
from threading import RLock
from typing import Any

from .state import State, mutable_state_of

MAX_KEY_LENGTH = 256
MAX_DEPTH = 32


def _validate_key(key: str) -> str:
    if not isinstance(key, str) or not key or not key.strip():
        raise ValueError("saved-state keys must be non-empty strings")
    if len(key) > MAX_KEY_LENGTH:
        raise ValueError(f"saved-state key exceeds maximum length of {MAX_KEY_LENGTH}")
    if "\x00" in key:
        raise ValueError("saved-state keys must not contain null bytes")
    return key


def _copy_saved_value(value: Any, path: str = "value", _depth: int = 0) -> Any:
    if _depth > MAX_DEPTH:
        raise ValueError(f"{path} exceeds maximum nesting depth of {MAX_DEPTH}")
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not isfinite(value):
            raise ValueError(f"{path} must not contain NaN or infinity")
        return value
    if isinstance(value, (list, tuple)):
        return [_copy_saved_value(item, f"{path}[]", _depth + 1) for item in value]
    if isinstance(value, Mapping):
        result = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError(f"{path} mapping keys must be strings")
            _validate_key(key)
            result[key] = _copy_saved_value(item, f"{path}.{key}", _depth + 1)
        return result
    raise TypeError(
        f"{path} contains unsupported saved-state type {type(value).__name__}"
    )


class SavedStateHandle(MutableMapping[str, Any]):
    """Thread-safe mapping limited to recursively serializable Python values."""

    def __init__(self, initial_state: Mapping[str, Any] | None = None) -> None:
        if initial_state is not None and not isinstance(initial_state, Mapping):
            raise TypeError("initial_state must be a mapping or None")
        self._lock = RLock()
        self._values: dict[str, Any] = {}
        self._states: dict[str, State] = {}
        self._subscriptions: dict[str, Any] = {}
        self.revision = mutable_state_of(0)
        if initial_state is not None:
            for key, value in initial_state.items():
                self[key] = value

    def __getitem__(self, key: str) -> Any:
        _validate_key(key)
        with self._lock:
            return _copy_saved_value(self._values[key], key)

    def __setitem__(self, key: str, value: Any) -> None:
        _validate_key(key)
        copy = _copy_saved_value(value, key)
        with self._lock:
            if key in self._values:
                existing = self._values[key]
                if type(existing) is type(copy) and existing == copy:
                    return
            self._values[key] = copy
            state = self._states.get(key)
        if state is not None:
            state.value = copy
        self.revision.update(lambda value: value + 1)

    def __delitem__(self, key: str) -> None:
        _validate_key(key)
        with self._lock:
            del self._values[key]
            subscription = self._subscriptions.pop(key, None)
            self._states.pop(key, None)
        if subscription is not None:
            subscription.cancel()
        self.revision.update(lambda value: value + 1)

    def __iter__(self) -> Iterator[str]:
        with self._lock:
            return iter(tuple(self._values))

    def __len__(self) -> int:
        with self._lock:
            return len(self._values)

    def snapshot(self) -> dict[str, Any]:
        """Return a detached recursive copy of the currently saved values."""
        with self._lock:
            return _copy_saved_value(self._values, "saved state")

    def get_state(self, key: str, default: Any = None) -> State:
        """Return observable state synchronized with this saved-state key."""
        _validate_key(key)
        with self._lock:
            state = self._states.get(key)
            if state is not None:
                return state
            initial = _copy_saved_value(self._values.get(key, default), key)
            state = mutable_state_of(initial)
            self._states[key] = state

            def persist(new_value: Any, _old_value: Any) -> None:
                self[key] = new_value

            self._subscriptions[key] = state.subscribe(persist)
            if key not in self._values:
                self._values[key] = _copy_saved_value(initial, key)
            return state

    def mutable_state(self, key: str, default: Any = None) -> State:
        """Return mutable state synchronized with this saved-state key."""
        return self.get_state(key, default)

    def close(self) -> None:
        """Cancel all state subscriptions held by this handle."""
        with self._lock:
            subscriptions = tuple(self._subscriptions.values())
            self._subscriptions.clear()
            self._states.clear()
        for subscription in subscriptions:
            subscription.cancel()

    @classmethod
    def from_snapshot(cls, snapshot: Mapping[str, Any]) -> SavedStateHandle:
        return cls(snapshot)