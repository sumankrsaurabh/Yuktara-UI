"""Composable navigation with entry-scoped saved state and ViewModels."""
from __future__ import annotations

from dataclasses import dataclass, field
from threading import RLock
from types import MappingProxyType
from typing import Callable, Mapping
from uuid import uuid4

from layout import LayoutNode

from .composition_local import (
    LocalNavController,
    LocalSavedStateHandle,
    LocalViewModelStoreOwner,
)
from .lifecycle import (
    LifecycleEvent,
    LifecycleRegistry,
    LifecycleState,
    ViewModel,
    ViewModelStore,
)
from .saved_state import SavedStateHandle
from .state import State, composable
from .viewmodel import view_model

MAX_KEY_LENGTH = 256
MAX_BACK_STACK_SIZE = 256


def _validate_identifier(value: str, name: str) -> str:
    if not isinstance(value, str) or not value or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    if len(value) > MAX_KEY_LENGTH:
        raise ValueError(f"{name} exceeds maximum length of {MAX_KEY_LENGTH}")
    if "\x00" in value:
        raise ValueError(f"{name} must not contain null bytes")
    return value


def _raise_if_errors(message: str, errors: list[Exception]) -> None:
    if not errors:
        return
    if len(errors) == 1:
        raise errors[0]
    raise ExceptionGroup(message, errors)


@dataclass(frozen=True)
class NavDestination:
    """A route name and a screen builder receiving its back stack entry."""

    route: str
    content: Callable[[NavBackStackEntry], LayoutNode]

    def __post_init__(self) -> None:
        _validate_identifier(self.route, "destination route")
        if not callable(self.content):
            raise TypeError("destination content must be callable")


@dataclass(eq=False)
class NavBackStackEntry:
    """One destination instance and its lifecycle-owned state."""

    route: str
    arguments: Mapping[str, object] = field(default_factory=dict)
    entry_id: str = field(default_factory=lambda: uuid4().hex)
    saved_state_handle: SavedStateHandle = field(default_factory=SavedStateHandle)
    view_model_store: ViewModelStore = field(default_factory=ViewModelStore)
    lifecycle: LifecycleRegistry = field(default_factory=LifecycleRegistry)
    _destroyed: bool = field(default=False, init=False, repr=False)

    def __post_init__(self) -> None:
        _validate_identifier(self.route, "back stack route")
        _validate_identifier(self.entry_id, "back stack entry_id")
        if not isinstance(self.saved_state_handle, SavedStateHandle):
            raise TypeError("saved_state_handle must be a SavedStateHandle")
        if not isinstance(self.view_model_store, ViewModelStore):
            raise TypeError("view_model_store must be a ViewModelStore")
        if not isinstance(self.lifecycle, LifecycleRegistry):
            raise TypeError("lifecycle must be a LifecycleRegistry")
        argument_copy = SavedStateHandle(self.arguments).snapshot()
        self.arguments = MappingProxyType(argument_copy)

    def activate(self) -> None:
        state = self.lifecycle.state
        if state is LifecycleState.CREATED:
            self.lifecycle.handle_event(LifecycleEvent.START)
            state = self.lifecycle.state
        if state is LifecycleState.STARTED:
            self.lifecycle.handle_event(LifecycleEvent.RESUME)

    def deactivate(self) -> None:
        state = self.lifecycle.state
        if state is LifecycleState.RESUMED:
            self.lifecycle.handle_event(LifecycleEvent.PAUSE)
            state = self.lifecycle.state
        if state is LifecycleState.STARTED:
            self.lifecycle.handle_event(LifecycleEvent.STOP)

    def destroy(self) -> None:
        if self._destroyed:
            return
        self._destroyed = True
        try:
            self.deactivate()
        finally:
            try:
                if self.lifecycle.state is not LifecycleState.DESTROYED:
                    self.lifecycle.handle_event(LifecycleEvent.DESTROY)
            finally:
                self.view_model_store.clear()

    def save_state(self) -> dict:
        return {
            "route": self.route,
            "entry_id": self.entry_id,
            "arguments": SavedStateHandle(self.arguments).snapshot(),
            "saved_state": self.saved_state_handle.snapshot(),
        }


class NavController(ViewModel):
    """Own a navigation back stack and one ViewModel store per entry."""

    SAVED_STATE_VERSION = 1

    def __init__(
        self,
        start_destination: str | None = None,
        *,
        arguments: Mapping[str, object] | None = None,
        restored_state: Mapping[str, object] | None = None,
        saved_state_handle: SavedStateHandle | None = None,
        saved_state_key: str = "navigation",
        max_back_stack_size: int = MAX_BACK_STACK_SIZE,
    ) -> None:
        super().__init__()
        if saved_state_handle is not None and not isinstance(
            saved_state_handle, SavedStateHandle
        ):
            raise TypeError("saved_state_handle must be a SavedStateHandle or None")
        _validate_identifier(saved_state_key, "saved_state_key")
        if max_back_stack_size <= 0:
            raise ValueError("max_back_stack_size must be positive")
        self._lock = RLock()
        self._max_back_stack_size = max_back_stack_size
        self._back_stack: list[NavBackStackEntry] = []
        self._revision = State(0)
        self._entry_state_subscriptions: dict[str, object] = {}
        self._host_saved_state_handle = saved_state_handle
        self._saved_state_key = saved_state_key
        self._revision_subscription = None
        if (
            restored_state is None
            and saved_state_handle is not None
            and saved_state_key in saved_state_handle
        ):
            restored_state = saved_state_handle[saved_state_key]
        if restored_state is not None:
            self.restore_state(restored_state)
        else:
            if not isinstance(start_destination, str) or not start_destination.strip():
                raise ValueError("start_destination must be a non-empty route")
            _validate_identifier(start_destination, "start_destination")
            first = self._new_entry(start_destination, arguments or {})
            first.activate()
            self._back_stack.append(first)
            self._observe_entry_state(first)
        self._revision_subscription = self._revision.subscribe(
            self._on_revision_changed
        )
        self._persist_saved_state()

    def _observe_entry_state(self, entry: NavBackStackEntry) -> None:
        sub = entry.saved_state_handle.revision.subscribe(
            lambda _new, _old: self._persist_saved_state()
        )
        with self._lock:
            self._entry_state_subscriptions[entry.entry_id] = sub

    def _forget_entry_state(self, entry: NavBackStackEntry) -> None:
        with self._lock:
            subscription = self._entry_state_subscriptions.pop(entry.entry_id, None)
        if subscription is not None:
            subscription.cancel()

    def _on_revision_changed(self, _new_value: int, _old_value: int) -> None:
        self._persist_saved_state()

    def _persist_saved_state(self) -> None:
        if self._host_saved_state_handle is None:
            return
        self._host_saved_state_handle[self._saved_state_key] = self.save_state()

    @staticmethod
    def _new_entry(
        route: str,
        arguments: Mapping[str, object] | None = None,
        *,
        entry_id: str | None = None,
        saved_state: Mapping[str, object] | None = None,
    ) -> NavBackStackEntry:
        entry = NavBackStackEntry(
            route=route,
            arguments=arguments or {},
            entry_id=entry_id or uuid4().hex,
            saved_state_handle=SavedStateHandle(saved_state),
        )
        entry.lifecycle.handle_event(LifecycleEvent.CREATE)
        return entry

    @property
    def revision(self) -> State[int]:
        return self._revision

    @property
    def back_stack(self) -> tuple[NavBackStackEntry, ...]:
        with self._lock:
            return tuple(self._back_stack)

    @property
    def current_entry(self) -> NavBackStackEntry:
        with self._lock:
            if not self._back_stack:
                raise RuntimeError("navigation back stack is empty")
            return self._back_stack[-1]

    @property
    def current_route(self) -> str:
        return self.current_entry.route

    def navigate(
        self,
        route: str,
        *,
        arguments: Mapping[str, object] | None = None,
    ) -> NavBackStackEntry:
        if self.is_cleared:
            raise RuntimeError("a cleared NavController cannot navigate")
        _validate_identifier(route, "route")
        entry = self._new_entry(route, arguments)
        with self._lock:
            if len(self._back_stack) >= self._max_back_stack_size:
                entry.destroy()
                raise RuntimeError(
                    f"navigation back stack limit ({self._max_back_stack_size}) reached"
                )
            previous = self._back_stack[-1] if self._back_stack else None
            if previous is not None:
                previous.deactivate()
            try:
                entry.activate()
            except Exception:
                entry.destroy()
                if previous is not None:
                    previous.activate()
                raise
            self._back_stack.append(entry)
        self._observe_entry_state(entry)
        self._revision.value += 1
        return entry

    def pop_back_stack(self) -> bool:
        if self.is_cleared:
            return False
        with self._lock:
            if len(self._back_stack) <= 1:
                return False
            removed = self._back_stack.pop()
            current = self._back_stack[-1]
        self._forget_entry_state(removed)
        try:
            removed.destroy()
        finally:
            try:
                current.activate()
            finally:
                self._revision.value += 1
        return True

    def navigate_up(self) -> bool:
        return self.pop_back_stack()

    def save_state(self) -> dict:
        with self._lock:
            stack = [entry.save_state() for entry in self._back_stack]
        return {
            "version": self.SAVED_STATE_VERSION,
            "back_stack": stack,
        }

    def restore_state(self, snapshot: Mapping[str, object]) -> None:
        if not isinstance(snapshot, Mapping):
            raise TypeError("navigation state must be a mapping")
        version = snapshot.get("version")
        if version != self.SAVED_STATE_VERSION:
            raise ValueError(f"unsupported navigation state version: {version!r}")
        raw_entries = snapshot.get("back_stack")
        if not isinstance(raw_entries, (list, tuple)) or not raw_entries:
            raise ValueError("navigation state must contain a non-empty back_stack")
        if len(raw_entries) > self._max_back_stack_size:
            raise ValueError(
                f"saved back_stack exceeds maximum size of {self._max_back_stack_size}"
            )
        restored: list[NavBackStackEntry] = []
        seen_entry_ids: set[str] = set()
        for raw in raw_entries:
            if not isinstance(raw, Mapping):
                raise TypeError("each saved back stack entry must be a mapping")
            route = raw.get("route")
            entry_id = raw.get("entry_id")
            arguments = raw.get("arguments", {})
            saved = raw.get("saved_state", {})
            if not isinstance(route, str) or not isinstance(entry_id, str):
                raise ValueError("saved entries need string route and entry_id values")
            _validate_identifier(route, "saved route")
            _validate_identifier(entry_id, "saved entry_id")
            if entry_id in seen_entry_ids:
                raise ValueError("saved navigation entry ids must be unique")
            seen_entry_ids.add(entry_id)
            if not isinstance(arguments, Mapping) or not isinstance(saved, Mapping):
                raise TypeError("saved arguments and state must be mappings")
            restored.append(
                self._new_entry(
                    route,
                    arguments,
                    entry_id=entry_id,
                    saved_state=saved,
                )
            )

        for entry in restored[:-1]:
            entry.lifecycle.handle_event(LifecycleEvent.START)
            entry.lifecycle.handle_event(LifecycleEvent.STOP)
        restored[-1].activate()

        with self._lock:
            previous = self._back_stack
            self._back_stack = restored

        errors: list[Exception] = []
        for entry in previous:
            self._forget_entry_state(entry)
            try:
                entry.destroy()
            except Exception as exc:
                errors.append(exc)
        for entry in restored:
            self._observe_entry_state(entry)
        self._revision.value += 1
        _raise_if_errors("errors occurred while restoring navigation state", errors)

    def on_cleared(self) -> None:
        with self._lock:
            entries = tuple(self._back_stack)
            self._back_stack.clear()
            rev_sub = self._revision_subscription
            self._revision_subscription = None
        if rev_sub is not None:
            rev_sub.cancel()
        errors: list[Exception] = []
        for entry in entries:
            self._forget_entry_state(entry)
            try:
                entry.destroy()
            except Exception as exc:
                errors.append(exc)
        _raise_if_errors("errors occurred while clearing NavController", errors)


def remember_nav_controller(
    start_destination: str,
    *,
    key: str = "navigation",
    arguments: Mapping[str, object] | None = None,
) -> NavController:
    """Get an Activity-scoped controller restored from the active saved state."""
    _validate_identifier(key, "navigation key")
    owner = LocalViewModelStoreOwner.current
    if owner is None:
        raise RuntimeError("remember_nav_controller() requires an Activity owner")
    saved_state = LocalSavedStateHandle.current
    if saved_state is None:
        raise RuntimeError("remember_nav_controller() requires a SavedStateHandle")
    return view_model(
        NavController,
        key=f"navigation:{key}",
        factory=lambda: NavController(
            start_destination,
            arguments=arguments,
            saved_state_handle=saved_state,
            saved_state_key=key,
        ),
    )


@composable
def _render_destination(
    controller: NavController,
    entry: NavBackStackEntry,
    destination: NavDestination,
) -> LayoutNode:
    with LocalNavController.provides(controller):
        with LocalViewModelStoreOwner.provides(entry):
            with LocalSavedStateHandle.provides(entry.saved_state_handle):
                root = destination.content(entry)
    if not isinstance(root, LayoutNode):
        raise TypeError(f"destination {entry.route!r} must return a LayoutNode")
    return root


@composable
def NavHost(
    controller: NavController,
    destinations: Mapping[str, NavDestination | Callable[[NavBackStackEntry], LayoutNode]],
) -> LayoutNode:
    """Compose the current destination and scope its models/state to its entry."""
    if not isinstance(controller, NavController):
        raise TypeError("controller must be a NavController")
    if not isinstance(destinations, Mapping):
        raise TypeError("destinations must map route names to destination builders")
    controller.revision.value
    entry = controller.current_entry
    destination = destinations.get(entry.route)
    if destination is None:
        raise KeyError(f"no navigation destination registered for {entry.route!r}")
    if not isinstance(destination, NavDestination):
        destination = NavDestination(entry.route, destination)
    elif destination.route != entry.route:
        raise ValueError("destination mapping key must match NavDestination.route")
    return _render_destination(controller, entry, destination, key=entry.entry_id)


def current_nav_controller() -> NavController:
    """Return the controller provided by the current ``NavHost`` screen."""
    controller = LocalNavController.current
    if not isinstance(controller, NavController):
        raise RuntimeError("current_nav_controller() must be called in a NavHost screen")
    return controller


__all__ = [
    "NavBackStackEntry",
    "NavController",
    "NavDestination",
    "NavHost",
    "current_nav_controller",
    "remember_nav_controller",
]