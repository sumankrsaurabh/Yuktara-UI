"""Jetpack Compose-style reactive state, snapshot tracking, and recomposition scopes."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import Context, copy_context
from dataclasses import dataclass, field
from threading import RLock
from typing import Callable, Generic, TypeVar

from ..layout import LayoutNode

T = TypeVar("T")

_ACTIVE_SCOPE: RecomposeScope | None = None
_DIRTY_SCOPES: list[RecomposeScope] = []
_DIRTY_SCOPES_LOCK = RLock()


class Subscription:
    """Cancelable callback registration for observable state changes."""

    def __init__(self, state: State, callback: Callable[[object, object], None]):
        self._state = state
        self._callback = callback
        self._active = True

    def notify(self, new_value: object, old_value: object) -> None:
        if self._active:
            self._callback(new_value, old_value)

    def cancel(self) -> None:
        if self._active:
            self._active = False
            self._state._subscribers.discard(self)


class State(Generic[T]):
    """Observable value holder that records reads during composition and invalidates on write."""

    def __init__(self, initial: T, *, policy: Callable[[T, T], bool] | None = None) -> None:
        self._value: T = initial
        self._equals = policy or (lambda a, b: a == b)
        self._subscribers: set[RecomposeScope | Subscription] = set()

    @property
    def value(self) -> T:
        if _ACTIVE_SCOPE is not None:
            self._subscribers.add(_ACTIVE_SCOPE)
            _ACTIVE_SCOPE._subscriptions.add(self)
        return self._value

    @value.setter
    def value(self, new_value: T) -> None:
        if self._equals(self._value, new_value):
            return
        old_value = self._value
        self._value = new_value
        for subscriber in tuple(self._subscribers):
            if isinstance(subscriber, RecomposeScope):
                subscriber.invalidate()
            else:
                subscriber.notify(new_value, old_value)

    def subscribe(self, callback: Callable[[T, T], None]) -> Subscription:
        if not callable(callback):
            raise TypeError("state subscriber must be callable")
        subscription = Subscription(self, callback)
        self._subscribers.add(subscription)
        return subscription

    def update(self, transform: Callable[[T], T]) -> T:
        if not callable(transform):
            raise TypeError("state update transform must be callable")
        self.value = transform(self.value)
        return self._value


def mutable_state_of(initial: T, *, policy: Callable[[T, T], bool] | None = None) -> State[T]:
    return State(initial, policy=policy)


@dataclass(eq=False)
class RecomposeScope:
    """Isolated composable unit that re-executes only when its observed State changes."""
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

    def _clear_subscriptions(self) -> None:
        for state in self._subscriptions:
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
        global _ACTIVE_SCOPE
        self._clear_subscriptions()
        self._slot_cursor = 0
        with _DIRTY_SCOPES_LOCK:
            self._dirty = False
        prev_scope = _ACTIVE_SCOPE
        _ACTIVE_SCOPE = self
        try:
            new_node = self._context.copy().run(self.composer)
        finally:
            _ACTIVE_SCOPE = prev_scope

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
    scope = _ACTIVE_SCOPE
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
    """Recompose all invalidated scopes before the next layout/paint pass."""
    count = 0
    while True:
        with _DIRTY_SCOPES_LOCK:
            if not _DIRTY_SCOPES:
                break
            scope = _DIRTY_SCOPES.pop(0)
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