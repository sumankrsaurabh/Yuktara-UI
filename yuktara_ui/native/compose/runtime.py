"""Orchestration layer joining component, layout, paint and native input."""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from math import isfinite
from threading import get_ident
from typing import Callable

from ..layout import LayoutEngine, LayoutNode, Rect
from ..rendering import LayoutTreePainter
from ..platform.dispatcher import InputDispatcher
from ..reactivity import Component, Scheduler
from ..text import TextMeasurer
from ..renderer import RenderSize, SkiaRenderer
from ..platform.events import EventType
from ..overlays import OverlayManager
from ..animations import AnimationManager, AnimationHandle
from ..adaptive import compute_window_adaptive_info
from ..core.theme import NativeTheme
from .animations import DEFAULT_CLOCK
from .composition_local import LocalRules, LocalTheme
from .state import flush_recompositions


def _positive_finite_dimension(value, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite positive number")
    number = float(value)
    if not isfinite(number) or number <= 0:
        raise ValueError(f"{name} must be a finite positive number")
    return number


def _positive_integer_dimension(value, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be a positive integer")
    if value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


class NativeRuntime:
    """Own one native component tree and its UI-thread lifecycle.

    Layout and input coordinates are expressed in logical window pixels.
    Touch events from SDL3 are normalized to [0, 1] and converted here. Pixel
    dimensions and device scale are tracked separately so a high-DPI surface
    can be resized without changing component layout coordinates.
    """

    def __init__(self, build, renderer, width: float, height: float, *,
                 scheduler: Scheduler | None = None, clear_color="#FFFFFF",
                 text_measurer: TextMeasurer | None = None,
                 reduced_motion: bool = False,
                 overlays: OverlayManager | None = None):
        width = _positive_finite_dimension(width, "runtime width")
        height = _positive_finite_dimension(height, "runtime height")
        self.width = width
        self.height = height
        renderer_size = getattr(renderer, "size", None)
        self.scale_x = float(getattr(renderer_size, "scale", 1.0))
        self.scale_y = float(getattr(renderer_size, "scale_y", None) or self.scale_x)
        self.pixel_width = max(1, int(round(self.width * self.scale_x)))
        self.pixel_height = max(1, int(round(self.height * self.scale_y)))
        self.adaptive_info = compute_window_adaptive_info(
            self.width, self.height,
            pixel_width=self.pixel_width, pixel_height=self.pixel_height,
            scale_x=self.scale_x, scale_y=self.scale_y,
        )
        self.renderer = renderer
        self.clear_color = clear_color
        if text_measurer is None and isinstance(renderer, SkiaRenderer):
            text_measurer = TextMeasurer(renderer._skia, renderer._fonts)
        self.layout_engine = LayoutEngine(text_measurer=text_measurer)
        if hasattr(self.layout_engine, "adaptive_info"):
            self.layout_engine.adaptive_info = self.adaptive_info
        self.painter = LayoutTreePainter(renderer)
        self.scheduler = scheduler or Scheduler()
        self.component = Component(build, scheduler=self.scheduler,
                                   on_invalidate=self._component_changed)
        if overlays is not None and not isinstance(overlays, OverlayManager):
            raise TypeError("overlays must be an OverlayManager instance")
        self.overlays = overlays or OverlayManager()
        self.overlays.on_change = self._overlay_changed
        self.overlay_manager = self.overlays
        self.animations = AnimationManager(on_change=self._animation_changed,
                                           reduced_motion=reduced_motion)
        self.animation_manager = self.animations
        self._last_overlay_handle = None
        self._known_overlay_handles = set()
        self._overlay_return_focus: dict[object, object] = {}
        self.dispatcher = None
        self.frame_count = 0
        self.reconcile_count = 0
        self._rendering = False
        self._dispatching = False
        self._pending_render = False
        self._owner_thread_id: int | None = None
        self._started = False
        self.quit_requested = False
        self.window_focused = True

    @property
    def root(self):
        return self.component.node

    @property
    def owner_thread_id(self):
        return self._owner_thread_id

    def _assert_owner_thread(self):
        if self._owner_thread_id is not None and get_ident() != self._owner_thread_id:
            raise RuntimeError("native runtime operations must run on its UI owner thread")

    def start(self):
        if self._started:
            self._assert_owner_thread()
            return self
        if self._owner_thread_id is not None and get_ident() != self._owner_thread_id:
            raise RuntimeError("a stopped native runtime must be restarted on its original UI thread")
        owner_thread_id = get_ident()
        self.scheduler.bind_owner_thread(owner_thread_id)
        self._owner_thread_id = owner_thread_id
        self.overlays.on_change = self._overlay_changed
        self.animations.on_change = self._animation_changed
        self.frame_count = 0
        self.reconcile_count = 0
        self.quit_requested = False
        self.window_focused = True
        self._started = True
        try:
            self.component.mount()
            if self.component.node is not None:
                self._notify_viewport_resize(self.width, self.height)
                self.dispatcher = InputDispatcher(
                    self.component.node,
                    overlays=self.overlays,
                )
                self.render()
        except Exception:
            self.component.unmount()
            if self.dispatcher is not None:
                self.dispatcher.reset()
            self.dispatcher = None
            self._started = False
            raise
        return self

    def _component_changed(self, component):
        self._assert_owner_thread()
        if component.dirty:
            return
        self.reconcile_count += 1
        if component.node is not None:
            if self.dispatcher is None:
                self.dispatcher = InputDispatcher(component.node, overlays=self.overlays)
            else:
                self.dispatcher.update_root(component.node)
        if self._dispatching or self._rendering:
            self._pending_render = True
        else:
            self.render()

    def _overlay_changed(self):
        self._assert_owner_thread()
        if self.root is None:
            return
        current_entries = self.overlays.entries
        current_handles = {entry.handle for entry in current_entries}
        removed_handles = self._known_overlay_handles - current_handles
        newly_added = [entry for entry in current_entries
                       if entry.handle not in self._known_overlay_handles]
        if self.dispatcher is not None:
            if newly_added:
                prior_focus = getattr(self.dispatcher, "focused", None)
                top_added = newly_added[-1]
                if top_added.pointer_events and top_added.kind in {"dialog", "context_menu"}:
                    if prior_focus is not None:
                        self._overlay_return_focus[top_added.handle] = prior_focus
                    self.dispatcher._normalize_focus()
                    self.dispatcher._focus_first_in_root(top_added.root)
                else:
                    self.dispatcher._normalize_focus()
            else:
                restored = False
                for handle in removed_handles:
                    target = self._overlay_return_focus.pop(handle, None)
                    if target is not None and not restored:
                        focus_fn = getattr(self.dispatcher, "focus", None)
                        if callable(focus_fn) and focus_fn(target):
                            restored = True
                self.dispatcher._normalize_focus()
        else:
            for handle in removed_handles:
                self._overlay_return_focus.pop(handle, None)
        self._known_overlay_handles = current_handles
        self._last_overlay_handle = self.overlays.top.handle if self.overlays.top else None
        if self._dispatching or self._rendering:
            self._pending_render = True
        else:
            self.render()

    def _animation_changed(self):
        self._assert_owner_thread()
        if self.root is None:
            return
        if self._dispatching or self._rendering:
            self._pending_render = True
        else:
            self.render()

    def animate(self, target, attribute: str, to_value, *, duration_ms=220,
                easing="ease_in_out", on_complete=None) -> AnimationHandle:
        """Animate a numeric property and repaint on each host-clock update."""
        self._assert_owner_thread()
        return self.animations.animate(
            target, attribute, to_value, duration_ms=duration_ms,
            easing=easing, on_complete=on_complete,
        )

    def set_reduced_motion(self, enabled: bool):
        self._assert_owner_thread()
        self.animations.set_reduced_motion(enabled)

    def render(self):
        self._assert_owner_thread()
        if self.root is None:
            return
        if self._rendering:
            self._pending_render = True
            return
        self._rendering = True
        passes = 0
        try:
            while True:
                self._pending_render = False
                self.layout_engine.layout(self.root, Rect(0, 0, self.width, self.height))
                self.overlays.layout(self.layout_engine, self.width, self.height)
                self.painter.paint(self.root, clear_color=self.clear_color)
                for entry in self.overlays.entries:
                    self.painter.paint(entry.root)
                self.frame_count += 1
                passes += 1
                if not self._pending_render or passes >= 8:
                    break
        finally:
            self._rendering = False

    def process_pending(self) -> int:
        """Apply cross-thread invalidations on the UI thread and render them."""
        self._assert_owner_thread()
        flushed = self.scheduler.flush()
        recomposed = flush_recompositions()
        if recomposed:
            scope = getattr(self.component.node, "_recompose_scope", None)
            if scope is not None and scope._node is not self.component.node:
                self.component.node = scope._node
                if self.dispatcher is not None:
                    self.dispatcher.update_root(self.component.node)
            self._pending_render = True
        if self._pending_render and not self._rendering and self.root is not None:
            self.render()
        return flushed + recomposed

    def _normalize_input_event(self, event):
        pointer = event.pointer
        if pointer is None or pointer.source != "touch":
            return event
        scaled = replace(
            pointer,
            x=pointer.x * self.width,
            y=pointer.y * self.height,
            delta_x=pointer.delta_x * self.width,
            delta_y=pointer.delta_y * self.height,
        )
        return replace(event, pointer=scaled)

    def _notify_viewport_resize(self, width: float, height: float) -> None:
        if self.root is None:
            return
        pending = [self.root]
        visited: set[int] = set()
        while pending:
            node = pending.pop()
            if id(node) in visited:
                continue
            visited.add(id(node))
            callback = getattr(node, "on_viewport_resize", None)
            if callable(callback):
                callback(width, height)
            pending.extend(node.children)

    def dispatch(self, event):
        self._assert_owner_thread()
        if self.dispatcher is None:
            return None
        event = self._normalize_input_event(event)
        self._dispatching = True
        try:
            result = self.dispatcher.dispatch(event)
        finally:
            self._dispatching = False
        pointer = event.pointer
        should_render = self._pending_render
        if pointer is not None:
            should_render = should_render or event.type in {
                EventType.POINTER_UP, EventType.POINTER_WHEEL
            }
            should_render = should_render or (
                event.type == EventType.POINTER_MOTION and
                (pointer.source == "touch" or self.dispatcher.has_capture)
            )
        elif event.type in {EventType.KEY_DOWN, EventType.TEXT_INPUT, EventType.TEXT_EDITING}:
            should_render = True
        if should_render:
            self._pending_render = False
            if self.dispatcher is not None:
                self.dispatcher._normalize_focus()
            self.render()
        return result

    def handle_event(self, event):
        """Handle a normalized SDL/backend event and return whether to continue."""
        self._assert_owner_thread()
        if event.type == EventType.QUIT:
            self.quit_requested = True
            return False
        if event.type == EventType.WINDOW_RESIZED and event.window is not None:
            if event.window.width > 0 and event.window.height > 0:
                self.resize(event.window.width, event.window.height)
            return True
        if event.type == EventType.WINDOW_PIXEL_SIZE_CHANGED and event.window is not None:
            if event.window.width > 0 and event.window.height > 0:
                self.resize(self.width, self.height,
                            pixel_width=event.window.width,
                            pixel_height=event.window.height)
            return True
        if event.type == EventType.WINDOW_FOCUS_LOST:
            self.window_focused = False
            if self.dispatcher is not None:
                self.dispatcher.reset()
            self.render()
            return True
        if event.type == EventType.WINDOW_FOCUS_GAINED:
            self.window_focused = True
            return True
        if event.type in {
            EventType.KEY_DOWN, EventType.KEY_UP, EventType.TEXT_INPUT,
            EventType.TEXT_EDITING,
            EventType.POINTER_MOTION, EventType.POINTER_DOWN,
            EventType.POINTER_UP, EventType.POINTER_WHEEL,
        }:
            self.dispatch(event)
        return True

    def advance_time(self, delta_ms: float):
        """Advance animations and timed overlays by a host-supplied delta."""
        self._assert_owner_thread()
        self.animations.advance_time(delta_ms)
        DEFAULT_CLOCK.tick(max(0.0, float(delta_ms)) / 1000.0)
        return self.overlays.advance_time(delta_ms)

    def resize(self, width: float, height: float, *,
               pixel_width: int | None = None,
               pixel_height: int | None = None):
        """Resize logical layout and optionally update the backing pixel size.

        Dimensions are validated before mutating runtime state. A failed resize
        therefore leaves the previous logical and backing sizes intact.
        """
        self._assert_owner_thread()
        width = _positive_finite_dimension(width, "runtime width")
        height = _positive_finite_dimension(height, "runtime height")

        if pixel_width is None:
            resolved_pixel_width = max(1, int(round(width * self.scale_x)))
            scale_x = self.scale_x
        else:
            resolved_pixel_width = _positive_integer_dimension(pixel_width, "pixel width")
            scale_x = resolved_pixel_width / width

        if pixel_height is None:
            resolved_pixel_height = max(1, int(round(height * self.scale_y)))
            scale_y = self.scale_y
        else:
            resolved_pixel_height = _positive_integer_dimension(pixel_height, "pixel height")
            scale_y = resolved_pixel_height / height

        if (
            width == self.width and height == self.height
            and resolved_pixel_width == self.pixel_width
            and resolved_pixel_height == self.pixel_height
            and scale_x == self.scale_x and scale_y == self.scale_y
        ):
            return
        self.width = width
        self.height = height
        self.pixel_width = resolved_pixel_width
        self.pixel_height = resolved_pixel_height
        self.scale_x = scale_x
        self.scale_y = scale_y
        self.adaptive_info = compute_window_adaptive_info(
            self.width, self.height,
            pixel_width=self.pixel_width, pixel_height=self.pixel_height,
            scale_x=self.scale_x, scale_y=self.scale_y,
        )
        if hasattr(self.layout_engine, "adaptive_info"):
            self.layout_engine.adaptive_info = self.adaptive_info
        self._notify_viewport_resize(width, height)
        if isinstance(self.renderer, SkiaRenderer):
            self.renderer.resize(RenderSize(
                max(1, int(round(self.width))),
                max(1, int(round(self.height))),
                self.scale_x,
                self.scale_y,
            ))
        self.render()

    def stop(self):
        self._assert_owner_thread()
        if not self._started and self.component.node is None:
            return
        if self.dispatcher is not None:
            self.dispatcher.reset()
        self.dispatcher = None
        self.overlays.on_change = None
        self.overlays.dismiss_all(reason="runtime-stop")
        self.animations.cancel_all()
        self.animations.on_change = None
        self.component.unmount()
        self._known_overlay_handles.clear()
        self._overlay_return_focus.clear()
        self._last_overlay_handle = None
        self._pending_render = False
        self._started = False


@dataclass
class DesktopApp:
    """Run a composable layout tree in a native SDL3 window."""

    title: str = "Yuktara-UI Application"
    width: int = 1280
    height: int = 800
    theme: NativeTheme = field(default_factory=NativeTheme)
    resizable: bool = True
    overlays: OverlayManager = field(default_factory=OverlayManager, init=False)
    window: object | None = field(default=None, init=False, repr=False)
    renderer: object | None = field(default=None, init=False, repr=False)
    runtime: NativeRuntime | None = field(default=None, init=False, repr=False)

    def __post_init__(self):
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("title must be a non-empty string")
        _positive_integer_dimension(self.width, "window width")
        _positive_integer_dimension(self.height, "window height")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        if not isinstance(self.resizable, bool):
            raise TypeError("resizable must be a boolean")

    def run(self, root_builder: Callable[[], LayoutNode], *,
            max_frames: int | None = None) -> None:
        """Open the window and run until quit; ``max_frames`` supports smoke tests."""
        if not callable(root_builder):
            raise TypeError("root_builder must be callable")
        if max_frames is not None and (
            isinstance(max_frames, bool) or not isinstance(max_frames, int) or max_frames < 1
        ):
            raise ValueError("max_frames must be a positive integer or None")

        from ..platform.sdl3 import SDL3Window
        from ..platform.skia_bridge import renderer_frame
        from ..rendering.renderer import RenderSize, SkiaRenderer

        self.window = SDL3Window(
            title=self.title,
            width=self.width,
            height=self.height,
            resizable=self.resizable,
        )
        self.renderer = SkiaRenderer(RenderSize(self.width, self.height))

        def build_root() -> LayoutNode:
            with LocalTheme.provides(self.theme):
                with LocalRules.provides(self.theme.rules):
                    root = root_builder()
            if not isinstance(root, LayoutNode):
                raise TypeError("root_builder must return a LayoutNode")
            return root

        self.runtime = NativeRuntime(
            build_root,
            self.renderer,
            self.width,
            self.height,
            clear_color=self.theme.background,
            overlays=self.overlays,
        )

        def frame_provider(runtime: NativeRuntime):
            return renderer_frame(
                runtime.renderer,
                skia_module=runtime.renderer._module(),
            )

        self.window.run_runtime(
            self.runtime,
            frame_provider,
            max_frames=max_frames,
        )