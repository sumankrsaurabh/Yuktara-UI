"""Thread-safe Compose-style state, snapshot tracking, and recomposition scopes."""
from __future__ import annotations

import asyncio
from collections.abc import Callable
from contextlib import contextmanager
from contextvars import Context, ContextVar, copy_context
from dataclasses import dataclass, field
from functools import wraps
from inspect import currentframe
from math import isfinite
from threading import Event, RLock, Thread, get_ident
from types import FunctionType
from typing import Any, Generic, TypeVar

from layout import LayoutNode
from ._composition import (
    _ACTIVE_LAYOUT_NODE_IDS,
    _ACTIVE_LAYOUT_NODES,
    capture_layout_content,
    emit_layout_node,
)

T = TypeVar("T")

_ACTIVE_SCOPE: ContextVar[RecomposeScope | None] = ContextVar(
    "yuktara_active_recompose_scope", default=None
)
_ACTIVE_DERIVED_DEPENDENCIES: ContextVar[set[State] | None] = ContextVar(
    "yuktara_active_derived_dependencies", default=None
)
_DERIVED_COMPUTATION_STACK: ContextVar[tuple[int, ...]] = ContextVar(
    "yuktara_derived_computation_stack", default=()
)
_ACTIVE_EFFECT_TASK_RUNNER: ContextVar[EffectTaskRunner | None] = ContextVar(
    "yuktara_effect_task_runner", default=None
)
_DIRTY_SCOPES: list[RecomposeScope] = []
_DIRTY_SCOPES_LOCK = RLock()


class _SnapshotTransaction:
    """Coalesce state writes and roll back on exception."""

    __slots__ = (
        "_initial_values",
        "_pending_scopes",
        "_pending_scope_ids",
        "_pending_notifications",
    )

    def __init__(self) -> None:
        self._initial_values: dict[State, object] = {}
        self._pending_scopes: list[RecomposeScope] = []
        self._pending_scope_ids: set[int] = set()
        self._pending_notifications: list[tuple[Subscription, object, object]] = []

    def record_write(
        self,
        state: State,
        old_value: object,
        new_value: object,
        subscribers: tuple,
        exclude: RecomposeScope | None = None,
    ) -> None:
        if state not in self._initial_values:
            self._initial_values[state] = old_value
        for subscriber in subscribers:
            if subscriber is exclude:
                continue
            if isinstance(subscriber, RecomposeScope):
                sid = id(subscriber)
                if sid not in self._pending_scope_ids:
                    self._pending_scope_ids.add(sid)
                    self._pending_scopes.append(subscriber)
            else:
                self._pending_notifications.append((subscriber, new_value, old_value))

    def rollback(self) -> None:
        for state, old_value in self._initial_values.items():
            with state._lock:
                state._value = old_value

    def commit(self) -> None:
        for sub, new_value, old_value in self._pending_notifications:
            sub.notify(new_value, old_value)
        for scope in self._pending_scopes:
            scope.invalidate()


_ACTIVE_SNAPSHOT_TRANSACTION: ContextVar[_SnapshotTransaction | None] = ContextVar(
    "yuktara_active_snapshot_transaction", default=None
)


@contextmanager
def snapshot_transaction():
    """Apply multiple State mutations atomically with coalesced invalidations.

    If the block raises, modified states are rolled back to their values at
    transaction entry and no subscribers are notified.
    """
    if _ACTIVE_SNAPSHOT_TRANSACTION.get() is not None:
        yield
        return
    tx = _SnapshotTransaction()
    token = _ACTIVE_SNAPSHOT_TRANSACTION.set(tx)
    try:
        yield
    except BaseException:
        _ACTIVE_SNAPSHOT_TRANSACTION.reset(token)
        tx.rollback()
        raise
    else:
        _ACTIVE_SNAPSHOT_TRANSACTION.reset(token)
        tx.commit()


def _raise_if_errors(message: str, errors: list[Exception]) -> None:
    if not errors:
        return
    if len(errors) == 1:
        raise errors[0]
    raise ExceptionGroup(message, errors)


@dataclass(eq=False)
class _EffectRecord:
    keys: tuple[object, ...]
    setup: Callable[[], Callable[[], object] | None]
    cleanup: Callable[[], object] | None = None
    started: bool = False


class EffectTaskRunner:
    """Own one asyncio loop thread and the tasks launched through it."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: Thread | None = None
        self._ready: Event | None = None
        self._tasks: dict[asyncio.Task, Event] = {}
        self._closed = False

    @property
    def thread(self) -> Thread | None:
        return self._thread

    def _ensure_loop(self) -> asyncio.AbstractEventLoop:
        with self._lock:
            if self._closed:
                raise RuntimeError("effect task runner is shut down")
            if self._thread is not None and self._thread.is_alive():
                loop = self._loop
                if loop is not None and loop.is_running():
                    return loop
                raise RuntimeError("effect task runner is stopping")
            ready = Event()
            self._ready = ready

            def run_loop() -> None:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                self._loop = loop
                loop.call_soon(ready.set)
                try:
                    loop.run_forever()
                finally:
                    pending = asyncio.all_tasks(loop)
                    for task in pending:
                        task.cancel()
                    if pending:
                        loop.run_until_complete(
                            asyncio.gather(*pending, return_exceptions=True)
                        )
                    loop.run_until_complete(loop.shutdown_asyncgens())
                    loop.close()
                    asyncio.set_event_loop(None)

            thread = Thread(
                target=run_loop, name="yuktara-effect-tasks", daemon=True
            )
            self._thread = thread
            thread.start()
        ready.wait()
        loop = self._loop
        if loop is None or not loop.is_running():
            raise RuntimeError("effect task runner failed to start")
        return loop

    def launch(
        self,
        effect: Callable[[], object],
        on_error: Callable[[BaseException], object] | None,
        report_error: Callable[[BaseException], None],
    ) -> Callable[[], None]:
        loop = self._ensure_loop()
        state: dict[str, asyncio.Task] = {}
        completed = Event()
        created = Event()

        async def run_effect() -> None:
            try:
                awaitable = effect()
                if not hasattr(awaitable, "__await__"):
                    raise TypeError("launched_effect callback must return an awaitable")
                await awaitable
            except asyncio.CancelledError:
                raise
            except BaseException as error:
                try:
                    report_error(error)
                except BaseException as report_error_exception:
                    loop.call_exception_handler({
                        "message": "launched_effect error reporting failed",
                        "exception": report_error_exception,
                        "effect_exception": error,
                    })
            finally:
                completed.set()

        def remove_task(task: asyncio.Task) -> None:
            with self._lock:
                self._tasks.pop(task, None)
            if not task.cancelled():
                task.exception()
            completed.set()

        def create_task() -> None:
            task = loop.create_task(run_effect())
            state["task"] = task
            with self._lock:
                self._tasks[task] = completed
            task.add_done_callback(remove_task)
            created.set()

        try:
            loop.call_soon_threadsafe(create_task)
        except RuntimeError:
            return lambda: None
        created.wait(timeout=2.0)

        def cancel() -> None:
            task = state.get("task")
            if task is not None and not task.done() and loop.is_running():
                try:
                    loop.call_soon_threadsafe(task.cancel)
                except RuntimeError:
                    pass
            completed.wait(timeout=1.0)

        return cancel

    def shutdown(self, *, timeout: float = 1.0) -> None:
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
            raise TypeError("timeout must be a finite non-negative number")
        timeout_val = float(timeout)
        if not isfinite(timeout_val) or timeout_val < 0.0:
            raise ValueError("timeout must be a finite non-negative number")

        with self._lock:
            if self._closed:
                return
            self._closed = True
            tasks = tuple(self._tasks.items())
            loop = self._loop
            thread = self._thread
        for task, _completed in tasks:
            if not task.done() and loop is not None and loop.is_running():
                try:
                    loop.call_soon_threadsafe(task.cancel)
                except RuntimeError:
                    pass
        for _task, completed in tasks:
            completed.wait(timeout=timeout_val)
        if loop is not None and loop.is_running():
            try:
                loop.call_soon_threadsafe(loop.stop)
            except RuntimeError:
                pass
        if thread is not None and thread.is_alive():
            thread.join(timeout=timeout_val)


@contextmanager
def provide_effect_task_runner(runner: EffectTaskRunner):
    """Bind a task runner to a composition tree for its entire first build."""
    if not isinstance(runner, EffectTaskRunner):
        raise TypeError("runner must be an EffectTaskRunner")
    token = _ACTIVE_EFFECT_TASK_RUNNER.set(runner)
    try:
        yield runner
    finally:
        _ACTIVE_EFFECT_TASK_RUNNER.reset(token)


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
        if policy is not None and not callable(policy):
            raise TypeError("state policy must be callable or None")
        self._value: T = initial
        self._equals = policy or (lambda a, b: a == b)
        self._subscribers: set[RecomposeScope | Subscription] = set()
        self._lock = RLock()

    @property
    def value(self) -> T:
        scope = _ACTIVE_SCOPE.get()
        dependencies = _ACTIVE_DERIVED_DEPENDENCIES.get()
        with self._lock:
            if dependencies is not None:
                dependencies.add(self)
            if scope is not None:
                self._subscribers.add(scope)
                if scope._next_subscriptions is not None:
                    scope._next_subscriptions.add(self)
                else:
                    scope._subscriptions.add(self)
            return self._value

    @value.setter
    def value(self, new_value: T) -> None:
        self._assign(new_value)

    def _assign(
        self, new_value: T, *, exclude: RecomposeScope | None = None
    ) -> None:
        with self._lock:
            old_value = self._value
            if self._equals(old_value, new_value):
                return
            self._value = new_value
            subscribers = tuple(self._subscribers)
        tx = _ACTIVE_SNAPSHOT_TRANSACTION.get()
        if tx is not None:
            tx.record_write(self, old_value, new_value, subscribers, exclude=exclude)
            return
        for subscriber in subscribers:
            if subscriber is exclude:
                continue
            if isinstance(subscriber, RecomposeScope):
                subscriber.invalidate()
            else:
                subscriber.notify(new_value, old_value)

    def subscribe(self, callback: Callable[[T, T], None]) -> Subscription:
        if not callable(callback):
            raise TypeError("state subscriber must be callable")
        subscription = Subscription(self, callback)  # type: ignore[arg-type]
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
        tx = _ACTIVE_SNAPSHOT_TRANSACTION.get()
        if tx is not None:
            tx.record_write(self, old_value, new_value, subscribers)
            return new_value
        for subscriber in subscribers:
            if isinstance(subscriber, RecomposeScope):
                subscriber.invalidate()
            else:
                subscriber.notify(new_value, old_value)
        return new_value


class DerivedState(State[T]):
    """Read-only state recomputed from the observable states it reads."""

    def __init__(self, calculation: Callable[[], T]) -> None:
        if not callable(calculation):
            raise TypeError("derived state calculation must be callable")
        self._calculation = calculation
        self._derived_lock = RLock()
        self._derived_subscriptions: dict[State, Subscription] = {}
        self._owner_scope = _ACTIVE_SCOPE.get()
        self._dirty = False
        self._closed = False
        initial, dependencies = self._calculate()
        super().__init__(initial)
        self._replace_dependencies(dependencies)

    def _calculate(self) -> tuple[T, set[State]]:
        stack = _DERIVED_COMPUTATION_STACK.get()
        if id(self) in stack:
            raise RuntimeError("cycle detected while calculating derived state")
        dependency_set: set[State] = set()
        dependency_token = _ACTIVE_DERIVED_DEPENDENCIES.set(dependency_set)
        scope_token = _ACTIVE_SCOPE.set(None)
        stack_token = _DERIVED_COMPUTATION_STACK.set((*stack, id(self)))
        try:
            value = self._calculation()
        finally:
            _DERIVED_COMPUTATION_STACK.reset(stack_token)
            _ACTIVE_SCOPE.reset(scope_token)
            _ACTIVE_DERIVED_DEPENDENCIES.reset(dependency_token)
        return value, dependency_set

    def _replace_dependencies(self, dependencies: set[State]) -> None:
        for dependency in tuple(self._derived_subscriptions):
            if dependency not in dependencies:
                self._derived_subscriptions.pop(dependency).cancel()
        for dependency in dependencies:
            if dependency not in self._derived_subscriptions:
                self._derived_subscriptions[dependency] = dependency.subscribe(
                    self._dependency_changed
                )

    def _dependency_changed(self, _new_value: object, _old_value: object) -> None:
        scope = self._owner_scope
        pending_assign: tuple[T, RecomposeScope | None] | None = None
        with self._derived_lock:
            if self._closed:
                return
            self._dirty = True
            if (
                scope is not None
                and scope._owner_thread_id is not None
                and scope._owner_thread_id != get_ident()
            ):
                should_invalidate = not scope._disposed
            else:
                should_invalidate = False
                pending_assign = self._refresh_locked(defer_assign=True)
        if pending_assign is not None:
            value, exclude = pending_assign
            self._assign(value, exclude=exclude)
        if should_invalidate and scope is not None:
            scope.invalidate()

    def _refresh_locked(
        self, *, defer_assign: bool = False
    ) -> tuple[T, RecomposeScope | None] | None:
        if not self._dirty or self._closed:
            return None
        value, dependencies = self._calculate()
        self._replace_dependencies(dependencies)
        self._dirty = False
        current_scope = _ACTIVE_SCOPE.get()
        exclude = self._owner_scope if current_scope is self._owner_scope else None
        if defer_assign:
            return value, exclude
        self._assign(value, exclude=exclude)
        return None

    def _refresh_if_needed(self) -> None:
        with self._derived_lock:
            pending_assign = self._refresh_locked(defer_assign=True)
        if pending_assign is not None:
            value, exclude = pending_assign
            self._assign(value, exclude=exclude)

    @property
    def value(self) -> T:
        self._refresh_if_needed()
        return State.value.__get__(self, type(self))

    @value.setter
    def value(self, _new_value: T) -> None:
        raise TypeError("DerivedState is read-only")

    def update(self, _transform: Callable[[T], T]) -> T:
        raise TypeError("DerivedState is read-only")

    def update_calculation(self, calculation: Callable[[], T]) -> None:
        if not callable(calculation):
            raise TypeError("derived state calculation must be callable")
        with self._derived_lock:
            if self._closed:
                raise RuntimeError("a closed DerivedState cannot be updated")
            self._calculation = calculation
            value, dependencies = self._calculate()
            self._replace_dependencies(dependencies)
            self._dirty = False
            current_scope = _ACTIVE_SCOPE.get()
            exclude = self._owner_scope if current_scope is self._owner_scope else None
            self._assign(value, exclude=exclude)

    def close(self) -> None:
        with self._derived_lock:
            if self._closed:
                return
            self._closed = True
            subscriptions = tuple(self._derived_subscriptions.values())
            self._derived_subscriptions.clear()
        for subscription in subscriptions:
            subscription.cancel()


def derived_state_of(calculation: Callable[[], T]) -> DerivedState[T]:
    """Remember a dependency-tracked derived value in the current scope."""
    if not callable(calculation):
        raise TypeError("derived state calculation must be callable")
    scope = _ACTIVE_SCOPE.get()
    if scope is None:
        return DerivedState(calculation)
    derived = remember(lambda: DerivedState(calculation))
    if not isinstance(derived, DerivedState):
        raise TypeError("derived_state_of slot is already used by another value")
    if derived._calculation is not calculation:
        derived.update_calculation(calculation)
    disposable_effect(derived, effect=lambda: derived.close)
    return derived


def mutable_state_of(initial: T, *, policy: Callable[[T, T], bool] | None = None) -> State[T]:
    return State(initial, policy=policy)


def _same_composable_value(previous: object, current: object) -> bool:
    if previous is None or type(previous) in (str, bytes, int, float, bool, complex):
        return type(previous) is type(current) and previous == current
    if isinstance(previous, State):
        return previous is current
    if isinstance(previous, FunctionType):
        return previous is current
    if isinstance(previous, tuple) and isinstance(current, tuple):
        return len(previous) == len(current) and all(
            _same_composable_value(left, right)
            for left, right in zip(previous, current)
        )
    return False


def _same_composable_context(previous: Context, current: Context) -> bool:
    transient = {_ACTIVE_SCOPE, _ACTIVE_LAYOUT_NODES, _ACTIVE_LAYOUT_NODE_IDS}
    previous_values = {
        variable: value
        for variable, value in previous.items()
        if variable not in transient
    }
    current_values = {
        variable: value
        for variable, value in current.items()
        if variable not in transient
    }
    return previous_values.keys() == current_values.keys() and all(
        previous_values[variable] is current_values[variable]
        for variable in previous_values
    )


@dataclass(eq=False)
class RecomposeScope:
    """Isolated composable unit pinned to the thread that first composes it."""

    composer: Callable[[], LayoutNode]
    key: object | None = None
    _node: LayoutNode | None = field(default=None, repr=False)
    _parent: LayoutNode | None = field(default=None, repr=False)
    _dirty: bool = field(default=False, repr=False)
    _subscriptions: set[State] = field(default_factory=set, repr=False)
    _next_subscriptions: set[State] | None = field(default=None, repr=False)
    _slots: dict[int, object] = field(default_factory=dict, repr=False)
    _next_slots: dict[int, object] | None = field(default=None, repr=False)
    _slot_kinds: dict[int, str] = field(default_factory=dict, repr=False)
    _next_slot_kinds: dict[int, str] | None = field(default=None, repr=False)
    _slot_cursor: int = field(default=0, repr=False)
    _effects: dict[int, _EffectRecord] = field(default_factory=dict, repr=False)
    _next_effects: dict[int, _EffectRecord] | None = field(default=None, repr=False)
    _pending_side_effects: list[Callable[[], object]] | None = field(default=None, repr=False)
    _children: dict[object, RecomposeScope] = field(default_factory=dict, repr=False)
    _next_children: dict[object, RecomposeScope] | None = field(default=None, repr=False)
    _child_call_counts: dict[object, int] = field(default_factory=dict, repr=False)
    _child_keys: dict[object, set[object]] = field(default_factory=dict, repr=False)
    _context: Context = field(default_factory=copy_context, repr=False)
    _inputs: object = field(default=None, repr=False)
    _on_invalidate: Callable[[RecomposeScope], None] | None = field(default=None, repr=False)
    _on_effect_error: Callable[
        [BaseException, Callable[[BaseException], object] | None], None
    ] | None = field(default=None, repr=False)
    _task_runner: EffectTaskRunner | None = field(default=None, repr=False)
    _owns_task_runner: bool = field(default=False, repr=False)
    _owner_thread_id: int | None = field(default=None, repr=False)
    _disposed: bool = field(default=False, repr=False)
    _parent_scope: RecomposeScope | None = field(default=None, repr=False)

    def _clear_subscriptions(self) -> None:
        for state in tuple(self._subscriptions):
            with state._lock:
                state._subscribers.discard(self)
        self._subscriptions.clear()

    def invalidate(self) -> None:
        if self._disposed:
            return
        with _DIRTY_SCOPES_LOCK:
            if self._dirty:
                return
            self._dirty = True
            _DIRTY_SCOPES.append(self)
        if self._on_invalidate is not None:
            self._on_invalidate(self)

    def set_invalidation_callback(
        self,
        callback: Callable[[RecomposeScope], None] | None,
        *,
        on_effect_error: Callable[
            [BaseException, Callable[[BaseException], object] | None], None
        ] | None = None,
    ) -> None:
        if callback is not None and not callable(callback):
            raise TypeError("invalidation callback must be callable or None")
        self._on_invalidate = callback
        self._on_effect_error = on_effect_error
        for child_scope in self._children.values():
            child_scope.set_invalidation_callback(
                callback, on_effect_error=on_effect_error
            )

    def _child_scope(
        self,
        call_site: object,
        key: object | None,
        composer: Callable[[], LayoutNode],
        inputs: object,
    ) -> tuple[RecomposeScope, bool]:
        """Return the child scope for one call site and composition key."""
        if self._next_children is None:
            raise RuntimeError("nested composables must be called during composition")
        if key is not None:
            try:
                hash(key)
            except TypeError as exc:
                raise TypeError("composable keys must be hashable") from exc
            sibling_keys = self._child_keys.setdefault(call_site, set())
            if key in sibling_keys:
                if (
                    isinstance(call_site, tuple)
                    and len(call_site) == 2
                    and hasattr(call_site[0], "co_qualname")
                ):
                    location = f"{call_site[0].co_qualname}:{call_site[1]}"
                else:
                    location = repr(call_site)
                raise ValueError(
                    f"duplicate composable key at {location}: {key!r}"
                )
            sibling_keys.add(key)
            identity = (call_site, "key", key)
        else:
            position = self._child_call_counts.get(call_site, 0)
            self._child_call_counts[call_site] = position + 1
            identity = (call_site, "position", position)

        child_scope = self._children.get(identity)
        if child_scope is None or child_scope._disposed:
            child_scope = RecomposeScope(composer=composer, key=key)
        else:
            child_scope.composer = composer
        child_context = copy_context()
        should_compose = (
            child_scope._node is None
            or child_scope._dirty
            or not _same_composable_value(child_scope._inputs, inputs)
            or not _same_composable_context(child_scope._context, child_context)
        )
        child_scope.key = key
        child_scope._context = child_context
        child_scope._inputs = inputs
        child_scope._parent_scope = self
        child_scope._on_invalidate = self._on_invalidate
        self._next_children[identity] = child_scope
        return child_scope, should_compose

    def dispose(self) -> None:
        """Release subscriptions and nested scopes after leaving composition."""
        if self._disposed:
            return
        self._disposed = True
        self._clear_subscriptions()
        errors: list[Exception] = []
        for child_scope in tuple(self._children.values()):
            try:
                child_scope.dispose()
            except Exception as exc:
                errors.append(exc)
        self._children.clear()
        self._slots.clear()
        self._next_slots = None
        self._slot_kinds.clear()
        self._next_slot_kinds = None
        effects = tuple(self._effects.values())
        self._effects.clear()
        for effect in effects:
            cleanup = effect.cleanup
            effect.cleanup = None
            effect.started = False
            if cleanup is not None:
                try:
                    cleanup()
                except Exception as exc:
                    errors.append(exc)
        self._parent_scope = None
        self._inputs = None
        self._on_invalidate = None
        self._on_effect_error = None
        if self._owns_task_runner and self._task_runner is not None:
            try:
                self._task_runner.shutdown()
            except Exception as exc:
                errors.append(exc)
        self._task_runner = None
        self._owns_task_runner = False
        if self._node is not None:
            if getattr(self._node, "_recompose_scope", None) is self:
                delattr(self._node, "_recompose_scope")
            self._node = None
        self._parent = None
        with _DIRTY_SCOPES_LOCK:
            self._dirty = False
            while self in _DIRTY_SCOPES:
                _DIRTY_SCOPES.remove(self)
        _raise_if_errors("errors occurred while disposing RecomposeScope", errors)

    def compose(self) -> LayoutNode:
        if self._disposed:
            raise RuntimeError("a disposed composable scope cannot be recomposed")
        owner = get_ident()
        if self._owner_thread_id is None:
            self._owner_thread_id = owner
        elif self._owner_thread_id != owner:
            raise RuntimeError("a composable scope must recompose on its original UI thread")

        previous_subscriptions = set(self._subscriptions)
        self._next_subscriptions = set()
        self._slot_cursor = 0
        self._next_slots = {}
        self._next_slot_kinds = {}
        self._next_effects = {}
        self._pending_side_effects = []
        self._next_children = {}
        self._child_call_counts.clear()
        self._child_keys.clear()
        with _DIRTY_SCOPES_LOCK:
            self._dirty = False

        def compose_in_context() -> LayoutNode:
            token = _ACTIVE_SCOPE.set(self)
            try:
                return self.composer()
            finally:
                _ACTIVE_SCOPE.reset(token)

        try:
            new_node = self._context.copy().run(compose_in_context)
            if not isinstance(new_node, LayoutNode):
                raise TypeError("a composable function must return a LayoutNode")
        except BaseException:
            next_subscriptions = self._next_subscriptions or set()
            for state in next_subscriptions - previous_subscriptions:
                with state._lock:
                    state._subscribers.discard(self)
            self._next_subscriptions = None
            for identity, child_scope in self._next_children.items():
                if self._children.get(identity) is not child_scope:
                    try:
                        child_scope.dispose()
                    except Exception:
                        pass
            self._next_slots = None
            self._next_slot_kinds = None
            self._next_effects = None
            self._pending_side_effects = None
            self._next_children = None
            raise

        next_subscriptions = self._next_subscriptions or set()
        for state in previous_subscriptions - next_subscriptions:
            with state._lock:
                state._subscribers.discard(self)
        self._subscriptions = next_subscriptions
        self._next_subscriptions = None

        previous_children = self._children
        next_children = self._next_children
        previous_effects = self._effects
        next_effects = self._next_effects
        pending_side_effects = self._pending_side_effects
        next_slots = self._next_slots
        next_slot_kinds = self._next_slot_kinds
        self._next_children = None
        self._next_effects = None
        self._pending_side_effects = None
        self._next_slots = None
        self._next_slot_kinds = None
        self._children = next_children
        self._slots = next_slots
        self._slot_kinds = next_slot_kinds
        self._effects = next_effects
        errors: list[Exception] = []
        for identity, child_scope in previous_children.items():
            if identity not in next_children:
                try:
                    child_scope.dispose()
                except Exception as exc:
                    errors.append(exc)

        if self._node is not None:
            for child in self._node.children:
                prev_child_scope = getattr(child, "_recompose_scope", None)
                if prev_child_scope is not None and prev_child_scope._parent is self._node:
                    prev_child_scope._parent = None
        if self._node is not None and self._parent is not None:
            for idx, child in enumerate(self._parent.children):
                if child is self._node:
                    self._parent.children[idx] = new_node
                    break
        self._node = new_node
        new_node._recompose_scope = self
        for child_scope in self._children.values():
            child_scope.set_invalidation_callback(
                self._on_invalidate, on_effect_error=self._on_effect_error
            )
        for slot_id, effect in previous_effects.items():
            if next_effects.get(slot_id) is effect or effect.cleanup is None:
                continue
            cleanup = effect.cleanup
            effect.cleanup = None
            effect.started = False
            try:
                cleanup()
            except Exception as exc:
                errors.append(exc)
        for effect in next_effects.values():
            if effect.started:
                continue
            try:
                effect_cleanup = effect.setup()
                if effect_cleanup is not None and not callable(effect_cleanup):
                    raise TypeError("disposable_effect setup must return a callable or None")
                effect.cleanup = effect_cleanup
                effect.started = True
            except Exception as exc:
                errors.append(exc)
        for callback in pending_side_effects:
            try:
                callback()
            except Exception as exc:
                errors.append(exc)
        _raise_if_errors("errors occurred during RecomposeScope commit", errors)
        return new_node


def remember(factory: Callable[[], T], *keys: object) -> T:
    """Persist state or expensive objects across recompositions of the current scope."""
    if not callable(factory):
        raise TypeError("remember factory must be callable")
    scope = _ACTIVE_SCOPE.get()
    if scope is None:
        return factory()
    if scope._next_slots is None or scope._next_slot_kinds is None:
        raise RuntimeError("remember() must be called during composition")
    slot_id = scope._slot_cursor
    scope._slot_cursor += 1
    entry: Any = (
        scope._slots.get(slot_id)
        if scope._slot_kinds.get(slot_id) == "remember"
        else None
    )
    if entry is None or entry[0] != keys:
        value = factory()
        scope._next_slots[slot_id] = (keys, value)
        scope._next_slot_kinds[slot_id] = "remember"
        return value
    scope._next_slots[slot_id] = entry
    scope._next_slot_kinds[slot_id] = "remember"
    return entry[1]


def remember_updated_state(value: T) -> State[T]:
    """Return a remembered ``State`` kept up to date without self-recomposition."""
    scope = _ACTIVE_SCOPE.get()
    if scope is None:
        raise RuntimeError("remember_updated_state() must be called during composition")
    state = remember(lambda: mutable_state_of(value))
    state._assign(value, exclude=scope)
    return state


def side_effect(callback: Callable[[], object]) -> None:
    """Run ``callback`` after the current scope commits successfully."""
    if not callable(callback):
        raise TypeError("side effect must be callable")
    scope = _ACTIVE_SCOPE.get()
    if scope is None or scope._pending_side_effects is None or scope._next_slot_kinds is None:
        raise RuntimeError("side_effect() must be called during composition")
    slot_id = scope._slot_cursor
    scope._slot_cursor += 1
    scope._next_slot_kinds[slot_id] = "side_effect"
    scope._pending_side_effects.append(callback)


def disposable_effect(
    *keys: object,
    effect: Callable[[], Callable[[], object] | None],
) -> None:
    """Start an effect after commit and clean it up on key change or disposal."""
    if not callable(effect):
        raise TypeError("disposable_effect effect must be callable")
    scope = _ACTIVE_SCOPE.get()
    if scope is None or scope._next_effects is None or scope._next_slot_kinds is None:
        raise RuntimeError("disposable_effect() must be called during composition")
    slot_id = scope._slot_cursor
    scope._slot_cursor += 1
    previous = (
        scope._effects.get(slot_id)
        if scope._slot_kinds.get(slot_id) == "disposable_effect"
        else None
    )
    scope._next_slot_kinds[slot_id] = "disposable_effect"
    if previous is not None and previous.keys == keys:
        previous.setup = effect
        scope._next_effects[slot_id] = previous
    else:
        scope._next_effects[slot_id] = _EffectRecord(keys=keys, setup=effect)


def launched_effect(
    *keys: object,
    effect: Callable[[], object],
    on_error: Callable[[BaseException], object] | None = None,
) -> None:
    """Run an async effect on a dedicated loop thread until keys change or scope disposal."""
    if not callable(effect):
        raise TypeError("launched_effect effect must be callable")
    if on_error is not None and not callable(on_error):
        raise TypeError("launched_effect on_error must be callable or None")
    scope = _ACTIVE_SCOPE.get()
    if scope is None:
        raise RuntimeError("launched_effect() must be called during composition")

    runner = _ACTIVE_EFFECT_TASK_RUNNER.get() or scope._task_runner
    if runner is None:
        runner = EffectTaskRunner()
        scope._task_runner = runner
        scope._owns_task_runner = True
    else:
        scope._task_runner = runner

    def report_error(error: BaseException) -> None:
        if scope._on_effect_error is not None:
            scope._on_effect_error(error, on_error)
        elif on_error is not None:
            on_error(error)
        else:
            asyncio.get_running_loop().call_exception_handler({
                "message": "unhandled exception in launched_effect",
                "exception": error,
            })

    disposable_effect(
        *keys,
        effect=lambda: runner.launch(effect, on_error, report_error),
    )


def flush_recompositions(*, max_passes: int = 1000) -> int:
    """Recompose only scopes owned by the calling thread."""
    if isinstance(max_passes, bool) or not isinstance(max_passes, int) or max_passes < 1:
        raise ValueError("max_passes must be a positive int")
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
            count += 1
            if count > max_passes:
                raise RuntimeError(
                    f"flush_recompositions exceeded {max_passes} passes; "
                    "check for an infinite invalidation loop"
                )
            scope.compose()
    return count


def composable(
    fn: Callable[..., LayoutNode | None],
) -> Callable[..., LayoutNode]:
    """Track a root or nested function as a retained composition scope."""
    import sys

    _getframe = getattr(sys, "_getframe", None)

    @wraps(fn)
    def wrapper(*args, key: object | None = None, **kwargs) -> LayoutNode:
        if _getframe is not None:
            try:
                caller = _getframe(1)
                call_site = (caller.f_code, caller.f_lineno)
            except ValueError:
                call_site = (fn, 0)
        else:
            frame = currentframe()
            caller = frame.f_back if frame is not None else None
            try:
                call_site = (caller.f_code, caller.f_lineno) if caller is not None else (fn, 0)
            finally:
                del frame, caller

        parent = _ACTIVE_SCOPE.get()

        def composer():
            content = capture_layout_content(lambda: fn(*args, **kwargs))
            if not isinstance(content, LayoutNode):
                build = getattr(content, "build", None)
                if callable(build):
                    return build()
            return content

        if parent is not None:
            scope, should_compose = parent._child_scope(
                call_site,
                key,
                composer,
                (fn, args, tuple(kwargs.items()) if kwargs else ()),
            )
            node = scope.compose() if (should_compose or scope._node is None) else scope._node
            return emit_layout_node(node)

        scope = RecomposeScope(composer=composer, key=key)
        return emit_layout_node(scope.compose())

    return wrapper


__all__ = [
    "DerivedState",
    "EffectTaskRunner",
    "RecomposeScope",
    "State",
    "Subscription",
    "composable",
    "derived_state_of",
    "disposable_effect",
    "flush_recompositions",
    "launched_effect",
    "mutable_state_of",
    "provide_effect_task_runner",
    "remember",
    "remember_updated_state",
    "side_effect",
    "snapshot_transaction",
]
