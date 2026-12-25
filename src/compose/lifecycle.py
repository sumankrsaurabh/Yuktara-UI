"""Lifecycle and state-holder primitives for desktop activities."""
from __future__ import annotations

from collections.abc import Callable
from enum import Enum
from threading import RLock
from typing import Protocol, TypeVar

MAX_KEY_LENGTH = 256
MAX_OBSERVERS = 512
MAX_STORE_SIZE = 1024


class LifecycleState(str, Enum):
    INITIALIZED = "initialized"
    CREATED = "created"
    STARTED = "started"
    RESUMED = "resumed"
    DESTROYED = "destroyed"


class LifecycleEvent(str, Enum):
    CREATE = "create"
    START = "start"
    RESUME = "resume"
    PAUSE = "pause"
    STOP = "stop"
    DESTROY = "destroy"


_TARGET_STATE: dict[LifecycleEvent, LifecycleState] = {
    LifecycleEvent.CREATE: LifecycleState.CREATED,
    LifecycleEvent.START: LifecycleState.STARTED,
    LifecycleEvent.RESUME: LifecycleState.RESUMED,
    LifecycleEvent.PAUSE: LifecycleState.STARTED,
    LifecycleEvent.STOP: LifecycleState.CREATED,
    LifecycleEvent.DESTROY: LifecycleState.DESTROYED,
}

# Explicit allow-list of valid (current_state, event) transitions (fail-closed).
_VALID_TRANSITIONS: dict[tuple[LifecycleState, LifecycleEvent], LifecycleState] = {
    (LifecycleState.INITIALIZED, LifecycleEvent.CREATE): LifecycleState.CREATED,
    (LifecycleState.INITIALIZED, LifecycleEvent.DESTROY): LifecycleState.DESTROYED,
    (LifecycleState.CREATED, LifecycleEvent.START): LifecycleState.STARTED,
    (LifecycleState.CREATED, LifecycleEvent.STOP): LifecycleState.CREATED,
    (LifecycleState.CREATED, LifecycleEvent.DESTROY): LifecycleState.DESTROYED,
    (LifecycleState.STARTED, LifecycleEvent.START): LifecycleState.STARTED,
    (LifecycleState.STARTED, LifecycleEvent.RESUME): LifecycleState.RESUMED,
    (LifecycleState.STARTED, LifecycleEvent.PAUSE): LifecycleState.STARTED,
    (LifecycleState.STARTED, LifecycleEvent.STOP): LifecycleState.CREATED,
    (LifecycleState.STARTED, LifecycleEvent.DESTROY): LifecycleState.DESTROYED,
    (LifecycleState.RESUMED, LifecycleEvent.RESUME): LifecycleState.RESUMED,
    (LifecycleState.RESUMED, LifecycleEvent.PAUSE): LifecycleState.STARTED,
    (LifecycleState.RESUMED, LifecycleEvent.DESTROY): LifecycleState.DESTROYED,
    (LifecycleState.DESTROYED, LifecycleEvent.DESTROY): LifecycleState.DESTROYED,
}


def _validate_key(key: str) -> str:
    """Validate ViewModel store keys to prevent injection and unbounded memory use."""
    if not isinstance(key, str) or not key or not key.strip():
        raise ValueError("view model key must be a non-empty string")
    if len(key) > MAX_KEY_LENGTH:
        raise ValueError(f"view model key exceeds maximum length of {MAX_KEY_LENGTH}")
    if "\x00" in key:
        raise ValueError("view model key must not contain null bytes")
    return key


def _raise_if_errors(message: str, errors: list[Exception]) -> None:
    if not errors:
        return
    if len(errors) == 1:
        raise errors[0]
    raise ExceptionGroup(message, errors)


class LifecycleOwner(Protocol):
    """Object exposing a lifecycle registry to observers."""

    @property
    def lifecycle(self) -> LifecycleRegistry: ...


class ViewModelStoreOwner(Protocol):
    """Object whose lifetime bounds a ViewModel store."""

    @property
    def view_model_store(self) -> ViewModelStore: ...


class LifecycleRegistry:
    """Thread-safe observable lifecycle with fail-closed state transitions."""

    def __init__(self) -> None:
        self._state = LifecycleState.INITIALIZED
        self._observers: dict[object, Callable[[LifecycleEvent, LifecycleState], None]] = {}
        self._lock = RLock()

    @property
    def state(self) -> LifecycleState:
        with self._lock:
            return self._state

    def is_at_least(self, target: LifecycleState) -> bool:
        order = (
            LifecycleState.DESTROYED,
            LifecycleState.INITIALIZED,
            LifecycleState.CREATED,
            LifecycleState.STARTED,
            LifecycleState.RESUMED,
        )
        with self._lock:
            return order.index(self._state) >= order.index(target)

    def add_observer(
        self, observer: Callable[[LifecycleEvent, LifecycleState], None]
    ) -> Callable[[], None]:
        if not callable(observer):
            raise TypeError("lifecycle observer must be callable")
        token = object()
        with self._lock:
            if self._state is LifecycleState.DESTROYED:
                raise RuntimeError("cannot observe a destroyed lifecycle")
            if len(self._observers) >= MAX_OBSERVERS:
                raise RuntimeError(f"lifecycle observer limit ({MAX_OBSERVERS}) reached")
            self._observers[token] = observer

        def remove() -> None:
            with self._lock:
                self._observers.pop(token, None)

        return remove

    def handle_event(self, event: LifecycleEvent | str) -> LifecycleState:
        try:
            resolved = event if isinstance(event, LifecycleEvent) else LifecycleEvent(event)
        except ValueError as exc:
            raise ValueError(f"unknown lifecycle event: {event!r}") from exc

        with self._lock:
            current = self._state
            next_state = _VALID_TRANSITIONS.get((current, resolved))
            if next_state is None:
                raise RuntimeError(
                    f"invalid lifecycle transition: {current.value} --({resolved.value})--> ?"
                )
            # Idempotent no-op transitions (e.g. DESTROY on DESTROYED, PAUSE on STARTED).
            if current is next_state and resolved is not LifecycleEvent.CREATE:
                return current

            self._state = next_state
            observers = tuple(self._observers.values())
            if resolved is LifecycleEvent.DESTROY:
                self._observers.clear()

        errors: list[Exception] = []
        for observer in observers:
            try:
                observer(resolved, next_state)
            except Exception as exc:
                errors.append(exc)

        _raise_if_errors("errors occurred in lifecycle observers", errors)
        return next_state


class ViewModel:
    """State holder retained by a ``ViewModelStore`` until its owner ends."""

    def __init__(self) -> None:
        self._view_model_lock = RLock()
        self._cleared = False
        self._closeables: list[Callable[[], None]] = []

    @property
    def is_cleared(self) -> bool:
        with self._view_model_lock:
            return self._cleared

    def add_closeable(self, closeable: Callable[[], None]) -> None:
        """Register a cleanup callback run automatically when the ViewModel is cleared."""
        if not callable(closeable):
            raise TypeError("closeable must be callable")
        with self._view_model_lock:
            already_cleared = self._cleared
            if not already_cleared:
                self._closeables.append(closeable)
                return
        # Run outside the lock if already cleared to avoid deadlocks.
        closeable()

    def on_cleared(self) -> None:
        """Override to release resources when the owning store is cleared."""

    def _clear_once(self) -> None:
        with self._view_model_lock:
            if self._cleared:
                return
            self._cleared = True
            closeables = tuple(self._closeables)
            self._closeables.clear()

        errors: list[Exception] = []
        for closeable in closeables:
            try:
                closeable()
            except Exception as exc:
                errors.append(exc)
        try:
            self.on_cleared()
        except Exception as exc:
            errors.append(exc)

        _raise_if_errors("errors occurred while clearing ViewModel", errors)


VM = TypeVar("VM", bound=ViewModel)


class ViewModelStore:
    """Thread-safe, bounded keyed store that clears each model exactly once."""

    def __init__(self, *, max_models: int = MAX_STORE_SIZE) -> None:
        if max_models <= 0:
            raise ValueError("max_models must be positive")
        self._models: dict[str, ViewModel] = {}
        self._lock = RLock()
        self._cleared = False
        self._max_models = max_models

    def get(self, key: str) -> ViewModel | None:
        _validate_key(key)
        with self._lock:
            return self._models.get(key)

    def get_or_create(self, key: str, factory: Callable[[], VM]) -> VM:
        _validate_key(key)
        if not callable(factory):
            raise TypeError("view model factory must be callable")
        with self._lock:
            if self._cleared:
                raise RuntimeError("a cleared ViewModelStore cannot create models")
            existing = self._models.get(key)
            if existing is not None:
                return existing  # type: ignore[return-value]
            if len(self._models) >= self._max_models:
                raise RuntimeError(f"ViewModelStore limit ({self._max_models}) reached")
            model = factory()
            if not isinstance(model, ViewModel):
                raise TypeError("view model factory must return a ViewModel")
            self._models[key] = model
            return model

    def put(self, key: str, model: ViewModel) -> ViewModel | None:
        _validate_key(key)
        if not isinstance(model, ViewModel):
            raise TypeError("model must be a ViewModel instance")
        with self._lock:
            if self._cleared:
                raise RuntimeError("a cleared ViewModelStore cannot accept models")
            if key not in self._models and len(self._models) >= self._max_models:
                raise RuntimeError(f"ViewModelStore limit ({self._max_models}) reached")
            previous = self._models.get(key)
            if previous is model:
                return None
            self._models[key] = model
        if previous is not None:
            previous._clear_once()
        return previous

    def clear(self) -> None:
        with self._lock:
            if self._cleared:
                return
            self._cleared = True
            models = tuple(self._models.values())
            self._models.clear()

        errors: list[Exception] = []
        for model in models:
            try:
                model._clear_once()
            except Exception as exc:
                errors.append(exc)

        _raise_if_errors("errors occurred while clearing ViewModelStore", errors)

    def __len__(self) -> int:
        with self._lock:
            return len(self._models)


class ViewModelProvider:
    """Create or retrieve a typed model from an activity's store."""

    def __init__(self, store: ViewModelStore) -> None:
        if not isinstance(store, ViewModelStore):
            raise TypeError("store must be a ViewModelStore")
        self.store = store

    def get(
        self,
        model_type: type[VM],
        *,
        key: str | None = None,
        factory: Callable[[], VM] | None = None,
    ) -> VM:
        if not isinstance(model_type, type) or not issubclass(model_type, ViewModel):
            raise TypeError("model_type must be a ViewModel subclass")
        resolved_key = (
            _validate_key(key)
            if key is not None
            else _validate_key(f"{model_type.__module__}.{model_type.__qualname__}")
        )
        model = self.store.get_or_create(
            resolved_key, factory if factory is not None else model_type
        )
        if not isinstance(model, model_type):
            raise TypeError(
                f"view model key {resolved_key!r} is already used by "
                f"{type(model).__name__}"
            )
        return model