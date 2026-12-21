"""Activity owner for one native desktop window and its ViewModels."""

from __future__ import annotations

from typing import Callable, Mapping

from layout import LayoutNode

from .lifecycle import (
    LifecycleEvent,
    LifecycleRegistry,
    LifecycleState,
    ViewModelProvider,
    ViewModelStore,
)
from .runtime import DesktopApp
from .composition_local import LocalSavedStateHandle, LocalViewModelStoreOwner
from .saved_state import SavedStateHandle


class Activity:
    """Own a desktop app lifecycle, composition root, and ViewModel store.

    Subclasses implement ``build()`` and may override lifecycle callbacks.
    The activity creates its models in ``on_create`` and its root content is
    composed by the existing ``DesktopApp``/``NativeRuntime`` pipeline.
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
        if self.lifecycle.state not in {
            LifecycleState.INITIALIZED,
            LifecycleState.CREATED,
        }:
            raise RuntimeError("activity content cannot change after run() starts")
        if not callable(content):
            raise TypeError("activity content must be callable")
        self._content = content

    def view_model(self, model_type, *, key: str | None = None, factory=None):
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

    def _handle_host_lifecycle(self, event: str) -> None:
        lifecycle_event = LifecycleEvent(event)
        try:
            self.lifecycle.handle_event(lifecycle_event)
            callback = {
                LifecycleEvent.START: self.on_start,
                LifecycleEvent.RESUME: self.on_resume,
                LifecycleEvent.PAUSE: self.on_pause,
                LifecycleEvent.STOP: self.on_stop,
                LifecycleEvent.DESTROY: self.on_destroy,
            }.get(lifecycle_event)
            if callback is not None:
                callback()
        finally:
            if lifecycle_event is LifecycleEvent.DESTROY:
                self.view_model_store.clear()

    def run(self, *, max_frames: int | None = None) -> None:
        """Run once in the native window, then destroy the activity scope."""
        if self._run_called:
            raise RuntimeError("an Activity instance can only be run once")
        self._run_called = True
        self.lifecycle.handle_event(LifecycleEvent.CREATE)
        browser_mounted = False
        try:
            self.on_create()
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
            import sys

            browser_mounted = sys.platform == "emscripten"
        finally:
            if not browser_mounted:
                self._finish()

    def _finish(self):
        state = self.lifecycle.state
        try:
            if state is LifecycleState.RESUMED:
                self._handle_host_lifecycle(LifecycleEvent.PAUSE.value)
                state = self.lifecycle.state
            if state is LifecycleState.STARTED:
                self._handle_host_lifecycle(LifecycleEvent.STOP.value)
        finally:
            if self.lifecycle.state is not LifecycleState.DESTROYED:
                self._handle_host_lifecycle(LifecycleEvent.DESTROY.value)


ComponentActivity = Activity

__all__ = ["Activity", "ComponentActivity"]
