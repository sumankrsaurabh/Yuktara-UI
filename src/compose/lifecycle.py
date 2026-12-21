"""Lifecycle and state-holder primitives for desktop activities."""
from __future__ import annotations

from enum import Enum
from threading import RLock
from typing import Callable, Protocol, TypeVar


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


_TARGET_STATE = {
    LifecycleEvent.CREATE: LifecycleState.CREATED,
    LifecycleEvent.START: LifecycleState.STARTED,
    LifecycleEvent.RESUME: LifecycleState.RESUMED,
    LifecycleEvent.PAUSE: LifecycleState.STARTED,
    LifecycleEvent.STOP: LifecycleState.CREATED,
    LifecycleEvent.DESTROY: LifecycleState.DESTROYED,
}


class LifecycleOwner(Protocol):
    """Object exposing a lifecycle registry to observers."""

    @property
    def lifecycle(self) -> LifecycleRegistry: ...


class ViewModelStoreOwner(Protocol):
    """Object whose lifetime bounds a ViewModel store."""

    @property
    def view_model_store(self) -> ViewModelStore: ...


class LifecycleRegistry:
    """Small observable lifecycle with explicit desktop host transitions."""

    def __init__(self) -> None:
        self._state = LifecycleState.INITIALIZED
        self._observers: list[Callable[[LifecycleEvent, LifecycleState], None]] = []
        self._lock = RLock()

    @property
    def state(self) -> LifecycleState:
        with self._lock:
            return self._state

    def add_observer(
        self, observer: Callable[[LifecycleEvent, LifecycleState], None]
    ) -> Callable[[], None]:
        if not callable(observer):
            raise TypeError("lifecycle observer must be callable")
        with self._lock:
            if self._state is LifecycleState.DESTROYED:
                raise RuntimeError("cannot observe a destroyed lifecycle")
            self._observers.append(observer)
        active = True

        def remove() -> None:
            nonlocal active
            with self._lock:
                if active:
                    active = False
                    try:
                        self._observers.remove(observer)
                    except ValueError:
                        pass

        return remove

    def handle_event(self, event: LifecycleEvent | str) -> LifecycleState:
        try:
            event = event if isinstance(event, LifecycleEvent) else LifecycleEvent(event)
        except ValueError as exc:
            raise ValueError(f"unknown lifecycle event: {event!r}") from exc

        with self._lock:
            current = self._state
            if current is LifecycleState.DESTROYED:
                if event is LifecycleEvent.DESTROY:
                    return current
                raise RuntimeError("a destroyed lifecycle cannot change state")
            if event is LifecycleEvent.CREATE and current is not LifecycleState.INITIALIZED:
                raise RuntimeError("create is only valid from the initialized state")
            if event is LifecycleEvent.START and current not in {
                LifecycleState.CREATED, LifecycleState.STARTED,
            }:
                raise RuntimeError("start requires a created or stopped lifecycle")
            if event is LifecycleEvent.RESUME and current not in {
                LifecycleState.STARTED, LifecycleState.RESUMED,
            }:
                raise RuntimeError("resume requires a started lifecycle")
            if event is LifecycleEvent.PAUSE and current is not LifecycleState.RESUMED:
                if current is LifecycleState.STARTED:
                    return current
                raise RuntimeError("pause requires a resumed lifecycle")
            if event is LifecycleEvent.STOP and current not in {
                LifecycleState.STARTED, LifecycleState.CREATED,
            }:
                raise RuntimeError("stop requires a paused or started lifecycle")
            self._state = _TARGET_STATE[event]
            state = self._state
            observers = tuple(self._observers)

        first_error: Exception | None = None
        for observer in observers:
            try:
                observer(event, state)
            except Exception as exc:
                if first_error is None:
                    first_error = exc
        if event is LifecycleEvent.DESTROY:
            with self._lock:
                self._observers.clear()
        if first_error is not None:
            raise first_error
        return state


class ViewModel:
    """State holder retained by a ``ViewModelStore`` until its owner ends."""

    def __init__(self) -> None:
        self._view_model_lock = RLock()
        self._cleared = False

    @property
    def is_cleared(self) -> bool:
        with self._view_model_lock:
            return self._cleared

    def on_cleared(self) -> None:
        """Override to release resources when the owning store is cleared."""

    def _clear_once(self) -> None:
        with self._view_model_lock:
            if self._cleared:
                return
            self._cleared = True
        self.on_cleared()


VM = TypeVar("VM", bound=ViewModel)


class ViewModelStore:
    """Thread-safe keyed store that clears each model exactly once."""

    def __init__(self) -> None:
        self._models: dict[str, ViewModel] = {}
        self._lock = RLock()
        self._cleared = False

    def get(self, key: str) -> ViewModel | None:
        if not isinstance(key, str) or not key:
            raise ValueError("view model key must be a non-empty string")
        with self._lock:
            return self._models.get(key)

    def get_or_create(self, key: str, factory: Callable[[], VM]) -> VM:
        if not isinstance(key, str) or not key:
            raise ValueError("view model key must be a non-empty string")
        if not callable(factory):
            raise TypeError("view model factory must be callable")
        with self._lock:
            if self._cleared:
                raise RuntimeError("a cleared ViewModelStore cannot create models")
            existing = self._models.get(key)
            if existing is not None:
                return existing  # type: ignore[return-value]
            model = factory()
            if not isinstance(model, ViewModel):
                raise TypeError("view model factory must return a ViewModel")
            self._models[key] = model
            return model

    def put(self, key: str, model: ViewModel) -> ViewModel | None:
        if not isinstance(key, str) or not key:
            raise ValueError("view model key must be a non-empty string")
        if not isinstance(model, ViewModel):
            raise TypeError("model must be a ViewModel instance")
        with self._lock:
            if self._cleared:
                raise RuntimeError("a cleared ViewModelStore cannot accept models")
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
        first_error: Exception | None = None
        for model in models:
            try:
                model._clear_once()
            except Exception as exc:
                if first_error is None:
                    first_error = exc
        if first_error is not None:
            raise first_error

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
            key if key is not None
            else f"{model_type.__module__}.{model_type.__qualname__}"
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
