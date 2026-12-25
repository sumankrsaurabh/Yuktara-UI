"""Activity owner for one native desktop window and its ViewModels."""

from __future__ import annotations

from collections.abc import Callable, Mapping
import sys
from threading import RLock
from typing import TypeVar

from layout import LayoutNode

from .composition_local import LocalSavedStateHandle, LocalViewModelStoreOwner
from .lifecycle import (
    LifecycleEvent,
    LifecycleRegistry,
    LifecycleState,
    ViewModel,
    ViewModelProvider,
    ViewModelStore,
)
from .runtime import DesktopApp
from .saved_state import SavedStateHandle

VM = TypeVar("VM", bound=ViewModel)


def _raise_if_errors(message: str, errors: list[Exception]) -> None:
    if not errors:
        return
    if len(errors) == 1:
        raise errors[0]
    raise ExceptionGroup(message, errors)


class Activity:
    """Own a desktop app lifecycle, composition root, and ViewModel store.

    Subclasses may define a class-level ``title``, implement ``build()`` or call
    ``set_content()`` in ``on_create()``, and override lifecycle callbacks.
    """

    def __init__(
        self,
        content: Callable[[], LayoutNode] | None = None,
        *,
        saved_state: Mapping[str, object] | None = None,
        **window_options,
    ) -> None:
        if content is not None and not callable(content):
            raise TypeError("activity content must be callable or None")
        class_title = getattr(type(self), "title", None)
        if isinstance(class_title, str) and "title" not in window_options:
            window_options["title"] = class_title
        self._lock = RLock()
        self._content = content
        self.app = DesktopApp(**window_options)
        self.lifecycle = LifecycleRegistry()
        self.view_model_store = ViewModelStore()
        self.view_models = ViewModelProvider(self.view_model_store)
        self.saved_state_handle = SavedStateHandle(saved_state)
        self._run_called = False

    @property
    def title(self) -> str:
        return self.app.title

    @property
    def window(self):
        return self.app.window

    @property
    def runtime(self):
        return self.app.runtime

    def build(self) -> LayoutNode:
        """Build this activity's root node; override or pass content to init."""
        raise NotImplementedError("Activity subclasses must implement build()")

    def set_content(self, content: Callable[[], LayoutNode]) -> None:
        """Set or replace the root builder before this activity starts."""
        if not callable(content):
            raise TypeError("activity content must be callable")
        with self._lock:
            if self.lifecycle.state not in {
                LifecycleState.INITIALIZED,
                LifecycleState.CREATED,
            }:
                raise RuntimeError("activity content cannot change after run() starts")
            self._content = content

    def view_model(
        self,
        model_type: type[VM],
        *,
        key: str | None = None,
        factory: Callable[[], VM] | None = None,
    ) -> VM:
        """Get the activity-scoped model for ``model_type``."""
        return self.view_models.get(model_type, key=key, factory=factory)

    def save_state(self) -> dict:
        """Return serializable activity state for caller-managed persistence."""
        return self.saved_state_handle.snapshot()

    def on_create(self) -> None:
        """Called once before the native host opens."""

    def on_start(self) -> None:
        """Called after the native runtime starts."""

    def on_resume(self) -> None:
        """Called when the window becomes active or regains focus."""

    def on_pause(self) -> None:
        """Called when the native window loses focus or is shutting down."""

    def on_stop(self) -> None:
        """Called after the native runtime stops."""

    def on_destroy(self) -> None:
        """Called before the activity clears its ViewModel store."""

    def _handle_host_lifecycle(self, event: str | LifecycleEvent) -> None:
        lifecycle_event = (
            event if isinstance(event, LifecycleEvent) else LifecycleEvent(event)
        )
        errors: list[Exception] = []
        try:
            self.lifecycle.handle_event(lifecycle_event)
        except Exception as exc:
            errors.append(exc)

        callback = {
            LifecycleEvent.START: self.on_start,
            LifecycleEvent.RESUME: self.on_resume,
            LifecycleEvent.PAUSE: self.on_pause,
            LifecycleEvent.STOP: self.on_stop,
            LifecycleEvent.DESTROY: self.on_destroy,
        }.get(lifecycle_event)
        if callback is not None:
            try:
                callback()
            except Exception as exc:
                errors.append(exc)

        if lifecycle_event is LifecycleEvent.DESTROY:
            try:
                self.view_model_store.clear()
            except Exception as exc:
                errors.append(exc)
            try:
                self.saved_state_handle.close()
            except Exception as exc:
                errors.append(exc)

        _raise_if_errors(
            f"errors occurred during activity lifecycle event {lifecycle_event.value!r}",
            errors,
        )

    def run(self, *, max_frames: int | None = None) -> None:
        """Run once in the native window, then destroy the activity scope."""
        with self._lock:
            if self._run_called:
                raise RuntimeError("an Activity instance can only be run once")
            self._run_called = True

        self.lifecycle.handle_event(LifecycleEvent.CREATE)
        browser_mounted = False
        try:
            self.on_create()
            with self._lock:
                content = self._content if self._content is not None else self.build

            def build_root() -> LayoutNode:
                with LocalViewModelStoreOwner.provides(self):
                    with LocalSavedStateHandle.provides(self.saved_state_handle):
                        return content()

            self.app.run(
                build_root,
                max_frames=max_frames,
                on_lifecycle=self._handle_host_lifecycle,
            )
            browser_mounted = sys.platform == "emscripten"
        finally:
            if not browser_mounted:
                self._finish()

    def _finish(self) -> None:
        errors: list[Exception] = []
        state = self.lifecycle.state
        if state is LifecycleState.RESUMED:
            try:
                self._handle_host_lifecycle(LifecycleEvent.PAUSE)
            except Exception as exc:
                errors.append(exc)
            state = self.lifecycle.state
        if state is LifecycleState.STARTED:
            try:
                self._handle_host_lifecycle(LifecycleEvent.STOP)
            except Exception as exc:
                errors.append(exc)
        if self.lifecycle.state is not LifecycleState.DESTROYED:
            try:
                self._handle_host_lifecycle(LifecycleEvent.DESTROY)
            except Exception as exc:
                errors.append(exc)
        _raise_if_errors("errors occurred while finishing Activity", errors)


ComponentActivity = Activity

__all__ = ["Activity", "ComponentActivity"]