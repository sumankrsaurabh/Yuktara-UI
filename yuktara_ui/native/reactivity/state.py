"""Thread-safe Compose-style state, snapshot tracking, and recomposition scopes."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import Context, ContextVar, copy_context
from dataclasses import dataclass, field
from threading import RLock, get_ident
from typing import Callable, Generic, TypeVar

from ..layout import LayoutNode

T = TypeVar("T")

_ACTIVE_SCOPE: ContextVar[RecomposeScope | None] = ContextVar(
    "yuktara_active_recompose_scope", default=None
)
_DIRTY_SCOPES: list[RecomposeScope] = []
_DIRTY_SCOPES_LOCK = RLock()


class Subscription:
    """Cancelable callback registration for observable state changes."""

    def __init__(self, state: State, callback: Callable[[object, object], None]):
        self._state = state
        self._callback = callback
        self._active = True

    def notify(self, new_value: object, old_value: object) -> None:
        with self._state._lock:
            active = self._active
        if active:
            self._callback(new_value, old_value)

    def cancel(self) -> None:
        with self._state._lock:
            if self._active:
                self._active = False
                self._state._subscribers.discard(self)


class State(Generic[T]):
    """Thread-safe observable value; recomposition remains on its scope's owner thread."""

    def __init__(self, initial: T, *, policy: Callable[[T, T], bool] | None = None) -> None:
        self._value: T = initial
        self._equals = policy or (lambda a, b: a == b)
        self._subscribers: set[RecomposeScope | Subscription] = set()
        self._lock = RLock()

    @property
    def value(self) -> T:
        scope = _ACTIVE_SCOPE.get()
        with self._lock:
            if scope is not None:
                self._subscribers.add(scope)
                scope._subscriptions.add(self)
            return self._value

    @value.setter
    def value(self, new_value: T) -> None:
        with self._lock:
            old_value = self._value
            if self._equals(old_value, new_value):
                return
            self._value = new_value
            subscribers = tuple(self._subscribers)
        for subscriber in subscribers:
            if isinstance(subscriber, RecomposeScope):
                subscriber.invalidate()
            else:
                subscriber.notify(new_value, old_value)

    def subscribe(self, callback: Callable[[T, T], None]) -> Subscription:
        if not callable(callback):
            raise TypeError("state subscriber must be callable")
        subscription = Subscription(self, callback)
        with self._lock:
            self._subscribers.add(subscription)
        return subscription

    def update(self, transform: Callable[[T], T]) -> T:
        if not callable(transform):
            raise TypeError("state update transform must be callable")
        with self._lock:
            old_value = self._value
            new_value = transform(old_value)
            if self._equals(old_value, new_value):
                return old_value
            self._value = new_value
            subscribers = tuple(self._subscribers)
        for subscriber in subscribers:
            if isinstance(subscriber, RecomposeScope):
                subscriber.invalidate()
            else:
                subscriber.notify(new_value, old_value)
        return new_value


def mutable_state_of(initial: T, *, policy: Callable[[T, T], bool] | None = None) -> State[T]:
    return State(initial, policy=policy)


@dataclass(eq=False)
class RecomposeScope:
    """Isolated composable unit pinned to the thread that first composes it."""

    composer: Callable[[], LayoutNode]
    key: str | None = None
    _node: LayoutNode | None = field(default=None, repr=False)
    _parent: LayoutNode | None = field(default=None, repr=False)
    _dirty: bool = field(default=False, repr=False)
    _subscriptions: set[State] = field(default_factory=set, repr=False)
    _slots: dict[int, object] = field(default_factory=dict, repr=False)
    _slot_cursor: int = field(default=0, repr=False)
    _context: Context = field(default_factory=copy_context, repr=False)
    _on_invalidate: Callable[[RecomposeScope], None] | None = field(default=None, repr=False)
    _owner_thread_id: int | None = field(default=None, repr=False)

    def _clear_subscriptions(self) -> None:
        for state in tuple(self._subscriptions):
            with state._lock:
                state._subscribers.discard(self)
        self._subscriptions.clear()

    def invalidate(self) -> None:
        with _DIRTY_SCOPES_LOCK:
            if self._dirty:
                return
            self._dirty = True
            _DIRTY_SCOPES.append(self)
        if self._on_invalidate is not None:
            self._on_invalidate(self)

    def set_invalidation_callback(
        self, callback: Callable[[RecomposeScope], None] | None
    ) -> None:
        if callback is not None and not callable(callback):
            raise TypeError("invalidation callback must be callable or None")
        self._on_invalidate = callback
        if self._node is not None:
            for child in self._node.children:
                child_scope = getattr(child, "_recompose_scope", None)
                if child_scope is not None:
                    child_scope.set_invalidation_callback(callback)

    def compose(self) -> LayoutNode:
        owner = get_ident()
        if self._owner_thread_id is None:
            self._owner_thread_id = owner
        elif self._owner_thread_id != owner:
            raise RuntimeError("a composable scope must recompose on its original UI thread")

        self._clear_subscriptions()
        self._slot_cursor = 0
        with _DIRTY_SCOPES_LOCK:
            self._dirty = False

        def compose_in_context() -> LayoutNode:
            token = _ACTIVE_SCOPE.set(self)
            try:
                return self.composer()
            finally:
                _ACTIVE_SCOPE.reset(token)

        new_node = self._context.copy().run(compose_in_context)

        if self._node is not None:
            for child in self._node.children:
                child_scope = getattr(child, "_recompose_scope", None)
                if child_scope is not None and child_scope._parent is self._node:
                    child_scope._parent = None
        if self._node is not None and self._parent is not None:
            for idx, child in enumerate(self._parent.children):
                if child is self._node:
                    self._parent.children[idx] = new_node
                    break
        self._node = new_node
        new_node._recompose_scope = self
        for child in new_node.children:
            child_scope = getattr(child, "_recompose_scope", None)
            if child_scope is not None:
                child_scope._parent = new_node
                child_scope.set_invalidation_callback(self._on_invalidate)
        return new_node


def remember(factory: Callable[[], T], *keys: object) -> T:
    """Persist state or expensive objects across recompositions of the current scope."""
    scope = _ACTIVE_SCOPE.get()
    if scope is None:
        return factory()
    slot_id = scope._slot_cursor
    scope._slot_cursor += 1
    entry = scope._slots.get(slot_id)
    if entry is None or entry[0] != keys:
        value = factory()
        scope._slots[slot_id] = (keys, value)
        return value
    return entry[1]


def flush_recompositions() -> int:
    """Recompose only scopes owned by the calling thread."""
    owner = get_ident()
    count = 0
    while True:
        with _DIRTY_SCOPES_LOCK:
            index = next(
                (i for i, scope in enumerate(_DIRTY_SCOPES)
                 if scope._owner_thread_id == owner),
                None,
            )
            if index is None:
                break
            scope = _DIRTY_SCOPES.pop(index)
        if scope._dirty:
            scope.compose()
            count += 1
    return count


def composable(fn: Callable[..., LayoutNode]) -> Callable[..., LayoutNode]:
    """Decorator turning a function into a self-tracking reactive Composable."""
    def wrapper(*args, key: str | None = None, **kwargs) -> LayoutNode:
        scope = RecomposeScope(composer=lambda: fn(*args, **kwargs), key=key)
        node = scope.compose()
        for child in node.children:
            if hasattr(child, "_recompose_scope"):
                child._recompose_scope._parent = node
        node._recompose_scope = scope  # type: ignore[attr-defined]
        return node
    return wrapper
