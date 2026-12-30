"""Orchestration layer joining component, layout, paint and native input."""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from contextlib import contextmanager
from math import isfinite
from threading import get_ident
from time import perf_counter_ns
from typing import Callable

from themes._generated_design_tokens import (
    TOKEN_COLOR_LIGHT_BACKGROUND,
    TOKEN_MOTION_BASE,
    TOKEN_MOTION_EASING_STANDARD,
)
from layout import LayoutEngine, LayoutNode, Rect
from rendering import LayoutTreePainter
from rendering import RenderBackend, inspect_backend_capabilities
from integrations.dispatcher import InputDispatcher
from integrations.materials import TITLE_BAR_MODES, TitleBar
from integrations.services import PlatformServices
from integrations.web_style import WebStyle
from reactivity import ComponentInstance, Scheduler
from text import TextMeasurer
from rendering.renderer import RenderSize
from integrations.events import EventType
from components.overlay_manager import OverlayManager
from compose.animation_engine import (
    AnimationHandle,
    AnimationManager,
    DecaySpec,
    SpringSpec,
)
from components.adaptive_helpers import compute_window_adaptive_info
from core.theme import NativeTheme
from .animations import AnimationClock, LocalAnimationClock
from .composition_local import LocalRules, LocalTheme
from reactivity.state import EffectTaskRunner, provide_effect_task_runner
from .state import flush_recompositions
from .dispatchers import RuntimeDispatchers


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


@dataclass(frozen=True)
class RuntimeDiagnostics:
    """Immutable snapshot of runtime frame, resize, and render-loop diagnostics."""

    frame_count: int = 0
    resize_count: int = 0
    render_pass_count: int = 0
    reentrant_render_requests: int = 0
    pending_render_limit_hits: int = 0
    last_layout_ns: int = 0
    last_overlay_layout_ns: int = 0
    last_paint_ns: int = 0
    last_measure_calls: int = 0
    last_arrange_calls: int = 0
    total_measure_calls: int = 0
    total_arrange_calls: int = 0
    last_frame_ns: int = 0
    total_frame_ns: int = 0
    max_frame_ns: int = 0
    effect_error_count: int = 0
    last_effect_error: str | None = None
    backend_fallbacks: tuple[str, ...] = ()


class NativeRuntime:
    """Own one native component tree and its UI-thread lifecycle.

    Layout and input coordinates are expressed in logical window pixels.
    Touch events from native are normalized to [0, 1] and converted here. Pixel
    dimensions and device scale are tracked separately so a high-DPI surface
    can be resized without changing component layout coordinates.
    """

    MAX_RENDER_PASSES = 8
    INTERACTIVE_ROLES = frozenset({
        "button", "checkbox", "switch", "radio", "slider", "textbox",
        "combobox", "tab", "radio-group", "radiogroup", "segment",
        "menuitem", "link", "option", "listitem",
    })
    KEY_ACTIVATION_ROLES = frozenset({
        "button", "checkbox", "switch", "radio", "tab", "segment",
        "menuitem", "link", "option", "listitem",
    })
    MOTION_OPACITY = {
        "idle": 1.0,
        "hover": 1.0,
        "pressed": 0.86,
        "focused": 1.0,
    }

    def __init__(self, build, renderer: RenderBackend, width: float, height: float, *,
                 scheduler: Scheduler | None = None,
                 clear_color=TOKEN_COLOR_LIGHT_BACKGROUND,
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
        self.safe_area = None
        self.renderer_capabilities, self._backend_fallbacks = inspect_backend_capabilities(renderer)
        self.clear_color = clear_color
        if text_measurer is None:
            create_text_measurer = getattr(renderer, "create_text_measurer", None)
            if callable(create_text_measurer):
                text_measurer = create_text_measurer()
        self.layout_engine = LayoutEngine(text_measurer=text_measurer)
        if hasattr(self.layout_engine, "adaptive_info"):
            self.layout_engine.adaptive_info = self.adaptive_info
        self.painter = LayoutTreePainter(renderer)
        self.scheduler = scheduler or Scheduler()
        self.dispatchers = RuntimeDispatchers(self.scheduler, lambda: self._started)
        self.animation_clock = AnimationClock(reduced_motion=reduced_motion)
        self._root_builder = build
        self.effect_task_runner = EffectTaskRunner()
        self.component = ComponentInstance(
            self._build_root,
            scheduler=self.scheduler,
            on_invalidate=self._component_changed,
        )
        self._scope_invalidation_key = object()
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
        self.recomposition_count = 0
        self._rendering = False
        self._dispatching = False
        self._event_batch_depth = 0
        self._pending_render = False
        self._pending_render_layout = True
        self._motion_hovered = None
        self._motion_focused = None
        self._motion_pressed: dict[tuple[str, int], object] = {}
        self._motion_keyboard_pressed = None
        self._motion_states: dict[
            int, tuple[object, float, str, AnimationHandle | None]
        ] = {}
        self._owner_thread_id: int | None = None
        self._started = False
        self.quit_requested = False
        self.window_focused = True
        self.spinner_active = False
        self._diagnostics = RuntimeDiagnostics(backend_fallbacks=self._backend_fallbacks)

    def _build_root(self):
        from .composition_local import LocalOverlayManager
        with provide_effect_task_runner(self.effect_task_runner):
            with LocalAnimationClock.provides(self.animation_clock), LocalOverlayManager.provides(self.overlays):
                root = self._root_builder()
        scope = getattr(root, "_recompose_scope", None)
        if scope is not None:
            scope.set_invalidation_callback(
                self._scope_invalidated,
                on_effect_error=self._scope_effect_error,
            )
        return root

    def _scope_effect_error(self, error, handler):
        def report():
            message = f"{type(error).__name__}: {error}"
            self._diagnostics = replace(
                self._diagnostics,
                effect_error_count=self._diagnostics.effect_error_count + 1,
                last_effect_error=message,
            )
            if handler is not None:
                try:
                    handler(error)
                except BaseException as handler_error:
                    self._diagnostics = replace(
                        self._diagnostics,
                        last_effect_error=(
                            f"effect error handler failed: "
                            f"{type(handler_error).__name__}: {handler_error}"
                        ),
                    )

        if get_ident() == self._owner_thread_id:
            report()
        else:
            self.scheduler.schedule((self, "effect_error"), report)

    def _scope_invalidated(self, _scope):
        if not self._started:
            return
        if get_ident() != self._owner_thread_id:
            self.scheduler.schedule(
                self._scope_invalidation_key, self._process_scope_invalidations
            )
            return
        self._process_scope_invalidations()

    def _process_scope_invalidations(self):
        self._assert_owner_thread()
        if not self._started:
            return
        self._flush_recompositions()
        if self._dispatching or self._rendering or self._event_batch_depth:
            self._mark_pending_render()
        elif self._pending_render and self.root is not None:
            self._pending_render = False
            if self.dispatcher is not None:
                self.dispatcher._normalize_focus()
            self.render()

    @property
    def root(self):
        return self.component.node

    @property
    def diagnostics(self) -> RuntimeDiagnostics:
        """Return an immutable snapshot of runtime performance counters."""
        return self._diagnostics

    @property
    def owner_thread_id(self):
        return self._owner_thread_id

    def _assert_owner_thread(self):
        if self._owner_thread_id is not None and get_ident() != self._owner_thread_id:
            raise RuntimeError("native runtime operations must run on its UI owner thread")

    def _mark_pending_render(self, *, requires_layout=True):
        if not self._pending_render:
            self._pending_render_layout = requires_layout
        elif requires_layout:
            self._pending_render_layout = True
        self._pending_render = True

    def start(self):
        if self._started:
            self._assert_owner_thread()
            return self
        if self._owner_thread_id is not None and get_ident() != self._owner_thread_id:
            raise RuntimeError("a stopped native runtime must be restarted on its original UI thread")
        owner_thread_id = get_ident()
        self.dispatchers.reopen()
        self.scheduler.bind_owner_thread(owner_thread_id)
        self.effect_task_runner = EffectTaskRunner()
        self._owner_thread_id = owner_thread_id
        self._pending_render = False
        self._pending_render_layout = True
        self.overlays.on_change = self._overlay_changed
        self.animations.on_change = self._animation_changed
        self.frame_count = 0
        self.reconcile_count = 0
        self.recomposition_count = 0
        self._diagnostics = RuntimeDiagnostics(backend_fallbacks=self._backend_fallbacks)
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
                    on_touch_scroll_end=self._continue_touch_scroll,
                )
                self.render()
        except Exception:
            self.component.unmount()
            self.effect_task_runner.shutdown()
            if self.dispatcher is not None:
                self.dispatcher.reset()
            self.dispatcher = None
            self._started = False
            self.dispatchers.close()
            raise
        return self

    def _component_changed(self, component):
        self._assert_owner_thread()
        if component.dirty:
            return
        self.reconcile_count += 1
        if component.node is not None:
            if self.dispatcher is None:
                self.dispatcher = InputDispatcher(
                    component.node,
                    overlays=self.overlays,
                    on_touch_scroll_end=self._continue_touch_scroll,
                )
            else:
                self.dispatcher.update_root(component.node)
            self._prune_interaction_motion()
        if self._dispatching or self._rendering or self._event_batch_depth:
            self._mark_pending_render()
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
        self._prune_interaction_motion()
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
        if self._dispatching or self._rendering or self._event_batch_depth:
            self._mark_pending_render()
        else:
            self.render()

    def _animation_changed(self):
        self._assert_owner_thread()
        if self.root is None:
            return
        if self._dispatching or self._rendering or self._event_batch_depth:
            self._mark_pending_render()
        else:
            self.render()

    def _continue_touch_scroll(self, chain, velocity_x: float, velocity_y: float) -> None:
        """Continue a touch drag with bounded friction, starting at the inner viewport."""
        self._assert_owner_thread()
        threshold = 80.0
        max_velocity = 6000.0
        for scroll in chain:
            started = False
            for axis, velocity, maximum in (
                ("scroll_x", velocity_x, scroll.max_scroll_x),
                ("scroll_y", velocity_y, scroll.max_scroll_y),
            ):
                if abs(velocity) < threshold or maximum <= 0:
                    continue
                position = getattr(scroll, axis)
                if velocity < 0 and position <= 0:
                    continue
                if velocity > 0 and position >= maximum:
                    continue
                velocity = max(-max_velocity, min(max_velocity, velocity))
                self.animate_decay(
                    scroll,
                    axis,
                    velocity,
                    spec=DecaySpec(
                        friction=5.5,
                        velocity_threshold=24.0,
                        minimum=0.0,
                        maximum=maximum,
                    ),
                )
                started = True
            if started:
                break

    def animate(
        self,
        target,
        attribute: str,
        to_value,
        *,
        duration_ms=TOKEN_MOTION_BASE,
        easing=TOKEN_MOTION_EASING_STANDARD,
        on_complete=None,
    ) -> AnimationHandle:
        """Animate a numeric property and repaint on each host-clock update."""
        self._assert_owner_thread()
        return self.animations.animate(
            target, attribute, to_value, duration_ms=duration_ms,
            easing=easing, on_complete=on_complete,
        )

    def animate_spring(
        self,
        target,
        attribute: str,
        to_value: float,
        *,
        spec: SpringSpec | None = None,
        initial_velocity: float = 0.0,
        on_complete: Callable | None = None,
    ) -> AnimationHandle:
        """Animate a numeric property with spring physics."""
        self._assert_owner_thread()
        if spec is None:
            return self.animations.animate_spring(
                target, attribute, to_value,
                initial_velocity=initial_velocity, on_complete=on_complete,
            )
        return self.animations.animate_spring(
            target, attribute, to_value, spec=spec,
            initial_velocity=initial_velocity, on_complete=on_complete,
        )

    def animate_decay(
        self,
        target,
        attribute: str,
        initial_velocity: float,
        *,
        spec: DecaySpec | None = None,
        on_complete: Callable | None = None,
    ) -> AnimationHandle:
        """Continue a gesture with friction-based inertial motion."""
        self._assert_owner_thread()
        if spec is None:
            return self.animations.animate_decay(
                target, attribute, initial_velocity, on_complete=on_complete,
            )
        return self.animations.animate_decay(
            target, attribute, initial_velocity, spec=spec,
            on_complete=on_complete,
        )

    def set_reduced_motion(self, enabled: bool):
        self._assert_owner_thread()
        if not isinstance(enabled, bool):
            raise TypeError("reduced_motion must be a boolean")
        self.animations.set_reduced_motion(enabled)
        self.animation_clock.set_reduced_motion(enabled)

    @classmethod
    def _supports_interaction_motion(cls, node) -> bool:
        if node is None or getattr(node, "accessibility_disabled", False):
            return False
        role = (getattr(node, "accessibility_role", None) or "").lower()
        if role in cls.INTERACTIVE_ROLES:
            return True
        return any(
            callable(getattr(node, name, None))
            for name in ("on_click", "on_change", "on_value_change", "on_select")
        )

    def _interaction_state(self, node) -> str:
        if node is self._motion_keyboard_pressed or any(
            pressed is node for pressed in self._motion_pressed.values()
        ):
            return "pressed"
        if node is self._motion_hovered:
            return "hover"
        if node is self._motion_focused:
            return "focused"
        return "idle"

    def _update_interaction_motion(self, node) -> None:
        if not self._supports_interaction_motion(node):
            return
        identity = id(node)
        existing = self._motion_states.get(identity)
        if existing is None:
            base_opacity = float(node.opacity)
            previous_state = "idle"
            previous_handle = None
        else:
            _, base_opacity, previous_state, previous_handle = existing

        state = self._interaction_state(node)
        if state == previous_state:
            return
        if previous_handle is not None:
            self.animations.cancel(previous_handle)
        target_opacity = base_opacity * self.MOTION_OPACITY[state]
        handle = self.animate_spring(node, "opacity", target_opacity)
        self._motion_states[identity] = (node, base_opacity, state, handle)

    def _prune_interaction_motion(self) -> None:
        roots = [self.root]
        roots.extend(entry.root for entry in self.overlays.entries)
        live: set[int] = set()
        pending = [root for root in roots if root is not None]
        while pending:
            node = pending.pop()
            if id(node) in live:
                continue
            live.add(id(node))
            pending.extend(node.children)

        for identity, (node, _, _, handle) in tuple(self._motion_states.items()):
            if identity in live:
                continue
            if handle is not None:
                self.animations.cancel(handle)
            del self._motion_states[identity]
        if self._motion_hovered is not None and id(self._motion_hovered) not in live:
            self._motion_hovered = None
        if self._motion_focused is not None and id(self._motion_focused) not in live:
            self._motion_focused = None
        self._motion_pressed = {
            key: node for key, node in self._motion_pressed.items()
            if id(node) in live
        }
        if (
            self._motion_keyboard_pressed is not None
            and id(self._motion_keyboard_pressed) not in live
        ):
            self._motion_keyboard_pressed = None

    def _apply_interaction_motion(self, result, event) -> None:
        affected = {}
        previous_focus = self._motion_focused
        current_focus = self.dispatcher.focused if self.dispatcher is not None else None
        if previous_focus is not current_focus:
            self._motion_focused = current_focus
            for node in (previous_focus, current_focus):
                if node is not None:
                    affected[id(node)] = node

        pointer = event.pointer
        if pointer is not None:
            pointer_key = (pointer.source, pointer.pointer_id)
            previous_hover = self._motion_hovered
            self._motion_hovered = (
                None if pointer.source == "touch"
                else getattr(result, "current_hover", None)
            )
            if previous_hover is not self._motion_hovered:
                for node in (previous_hover, self._motion_hovered):
                    if node is not None:
                        affected[id(node)] = node

            if event.type == EventType.POINTER_DOWN:
                pressed = getattr(result, "target", None)
                if self._supports_interaction_motion(pressed):
                    self._motion_pressed[pointer_key] = pressed
                    affected[id(pressed)] = pressed
            elif event.type in {EventType.POINTER_UP, EventType.POINTER_CANCEL}:
                pressed = self._motion_pressed.pop(pointer_key, None)
                if pressed is not None:
                    affected[id(pressed)] = pressed

        if event.type in {EventType.KEY_DOWN, EventType.KEY_UP} and event.key is not None:
            keycode = event.key.keycode
            focused = self.dispatcher.focused if self.dispatcher is not None else None
            role = (getattr(focused, "accessibility_role", None) or "").lower()
            previous_pressed = self._motion_keyboard_pressed
            if event.type == EventType.KEY_DOWN and keycode in {13, 32}:
                self._motion_keyboard_pressed = (
                    focused if role in self.KEY_ACTIVATION_ROLES else None
                )
            elif event.type == EventType.KEY_UP and keycode in {13, 32}:
                self._motion_keyboard_pressed = None
            if previous_pressed is not self._motion_keyboard_pressed:
                for node in (previous_pressed, self._motion_keyboard_pressed):
                    if node is not None:
                        affected[id(node)] = node

        for node in affected.values():
            self._update_interaction_motion(node)

    schedule_frame = None

    def render(self, *, immediate=False, layout=True):
        if self.schedule_frame is not None and not immediate:
            self.schedule_frame(layout=layout)
            return
        self._assert_owner_thread()
        if self.root is None:
            return
        if self._rendering:
            self._mark_pending_render(requires_layout=layout)
            self._diagnostics = replace(
                self._diagnostics,
                reentrant_render_requests=self._diagnostics.reentrant_render_requests + 1,
            )
            return
        self._rendering = True
        passes = 0
        frame_started_ns = perf_counter_ns()
        try:
            from .composition_local import LocalOverlayManager
            while True:
                self._pending_render = False
                self._pending_render_layout = True
                measure_calls_before = self.layout_engine.measure_calls
                arrange_calls_before = self.layout_engine.arrange_calls
                layout_started_ns = perf_counter_ns()
                if layout or passes:
                    self.layout_engine.layout(self.root, self.safe_area or Rect(0, 0, self.width, self.height))
                layout_ns = perf_counter_ns() - layout_started_ns

                overlay_layout_started_ns = perf_counter_ns()
                if layout or passes:
                    self.overlays.layout(self.layout_engine, self.width, self.height)
                overlay_layout_ns = perf_counter_ns() - overlay_layout_started_ns
                measure_calls = self.layout_engine.measure_calls - measure_calls_before
                arrange_calls = self.layout_engine.arrange_calls - arrange_calls_before

                paint_started_ns = perf_counter_ns()
                with LocalAnimationClock.provides(self.animation_clock), LocalOverlayManager.provides(self.overlays):
                    self.painter.paint(self.root, clear_color=self.clear_color)
                    for entry in self.overlays.entries:
                        self.painter.paint(entry.root)
                paint_ns = perf_counter_ns() - paint_started_ns
                self.frame_count += 1
                passes += 1
                self._diagnostics = replace(
                    self._diagnostics,
                    frame_count=self.frame_count,
                    render_pass_count=self._diagnostics.render_pass_count + 1,
                    last_layout_ns=layout_ns,
                    last_overlay_layout_ns=overlay_layout_ns,
                    last_paint_ns=paint_ns,
                    last_measure_calls=measure_calls,
                    last_arrange_calls=arrange_calls,
                    total_measure_calls=(
                        self._diagnostics.total_measure_calls + measure_calls
                    ),
                    total_arrange_calls=(
                        self._diagnostics.total_arrange_calls + arrange_calls
                    ),
                )
                if not self._pending_render:
                    break
                if passes >= self.MAX_RENDER_PASSES:
                    self._diagnostics = replace(
                        self._diagnostics,
                        pending_render_limit_hits=(
                            self._diagnostics.pending_render_limit_hits + 1
                        ),
                    )
                    raise RuntimeError(
                        "runtime render exceeded "
                        f"{self.MAX_RENDER_PASSES} re-entrant passes"
                    )
        finally:
            self._rendering = False
            frame_ns = perf_counter_ns() - frame_started_ns
            self._diagnostics = replace(
                self._diagnostics,
                last_frame_ns=frame_ns,
                total_frame_ns=self._diagnostics.total_frame_ns + frame_ns,
                max_frame_ns=max(self._diagnostics.max_frame_ns, frame_ns),
            )

    def _flush_recompositions(self) -> int:
        recomposed = flush_recompositions()
        if not recomposed:
            return 0
        self.recomposition_count += recomposed
        scope = getattr(self.component.node, "_recompose_scope", None)
        if scope is not None and scope._node is not self.component.node:
            self.component.node = scope._node
            if self.dispatcher is not None:
                self.dispatcher.update_root(self.component.node)
        self._prune_interaction_motion()
        self._mark_pending_render()
        return recomposed

    @contextmanager
    def batch_events(self):
        """Coalesce state recomposition and rendering across a host event batch."""
        self._assert_owner_thread()
        self._event_batch_depth += 1
        try:
            yield
        finally:
            self._event_batch_depth -= 1
            if self._event_batch_depth == 0:
                self._flush_recompositions()
                if self._pending_render and self.root is not None:
                    render_layout = self._pending_render_layout
                    self._pending_render = False
                    self._pending_render_layout = True
                    if self.dispatcher is not None:
                        self.dispatcher._normalize_focus()
                    self.render(layout=render_layout)

    def process_pending(self) -> int:
        """Apply cross-thread invalidations on the UI thread and render them."""
        self._assert_owner_thread()
        flushed = self.scheduler.flush()
        recomposed = self._flush_recompositions()
        if (
            self._pending_render
            and not self._rendering
            and self._event_batch_depth == 0
            and self.root is not None
        ):
            render_layout = self._pending_render_layout
            self._pending_render = False
            self._pending_render_layout = True
            self.render(immediate=True, layout=render_layout)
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

    def dispatch(self, event, *, logical=False):
        self._assert_owner_thread()
        if self.dispatcher is None:
            return None
        if not logical:
            event = self._normalize_input_event(event)
        self._dispatching = True
        try:
            from .composition_local import LocalOverlayManager
            with LocalAnimationClock.provides(self.animation_clock), LocalOverlayManager.provides(self.overlays):
                result = self.dispatcher.dispatch(event)
                self._apply_interaction_motion(result, event)
        finally:
            self._dispatching = False
        if self._event_batch_depth == 0:
            self._flush_recompositions()
        pointer = event.pointer
        should_render = self._pending_render or bool(self.animation_clock._animations)
        if pointer is not None:
            should_render = should_render or event.type in {
                EventType.POINTER_DOWN,
                EventType.POINTER_UP,
                EventType.POINTER_CANCEL,
                EventType.POINTER_WHEEL,
            }
            should_render = should_render or (
                event.type == EventType.POINTER_MOTION
                and result.previous_hover is not result.current_hover
            )
            should_render = should_render or (
                event.type == EventType.POINTER_MOTION and
                (pointer.source == "touch" or self.dispatcher.has_capture)
            )
        elif event.type in {EventType.KEY_DOWN, EventType.TEXT_INPUT, EventType.TEXT_EDITING}:
            should_render = True
        if should_render:
            self._mark_pending_render()
            if self._event_batch_depth == 0:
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
            self._motion_hovered = None
            self._motion_focused = None
            self._motion_pressed.clear()
            self._motion_keyboard_pressed = None
            for node, _, _, _ in tuple(self._motion_states.values()):
                self._update_interaction_motion(node)
            self.render()
            return True
        if event.type == EventType.WINDOW_FOCUS_GAINED:
            self.window_focused = True
            return True
        if event.type in {
            EventType.KEY_DOWN, EventType.KEY_UP, EventType.TEXT_INPUT,
            EventType.TEXT_EDITING,
            EventType.POINTER_MOTION, EventType.POINTER_DOWN,
            EventType.POINTER_UP, EventType.POINTER_CANCEL, EventType.POINTER_WHEEL,
        }:
            self.dispatch(event)
        return True

    def advance_time(self, delta_ms: float):
        """Advance animations and timed overlays by a host-supplied delta."""
        self._assert_owner_thread()
        if isinstance(delta_ms, bool) or not isinstance(delta_ms, (int, float)):
            raise TypeError("delta_ms must be a finite non-negative number")
        delta_ms = float(delta_ms)
        if not isfinite(delta_ms) or delta_ms < 0:
            raise ValueError("delta_ms must be a finite non-negative number")
        with self.batch_events():
            pending_before_tick = self._pending_render
            animation_changes = self.animations.advance_time(delta_ms)
            delta_seconds = delta_ms / 1000.0
            stepped = self.animation_clock.tick(delta_seconds)
            spinner_animated = self._advance_indeterminate_indicators(delta_seconds)
            self.spinner_active = spinner_animated
            dismissed_overlay = self.overlays.advance_time(delta_ms)
            if stepped or spinner_animated:
                paint_only = (
                    stepped > 0
                    and not spinner_animated
                    and not pending_before_tick
                    and not self._pending_render
                    and not animation_changes
                    and not dismissed_overlay
                    and not self.animation_clock.last_tick_requires_layout
                )
                self._mark_pending_render(requires_layout=not paint_only)
            return dismissed_overlay

    def _advance_indeterminate_indicators(self, delta_seconds: float) -> bool:
        if delta_seconds <= 0:
            return False
        roots = [self.root]
        roots.extend(entry.root for entry in self.overlays.entries)
        pending = [root for root in roots if root is not None]
        visited: set[int] = set()
        animated = False
        while pending:
            node = pending.pop()
            if id(node) in visited:
                continue
            visited.add(id(node))
            if (
                node.accessibility_role == "progressbar"
                and node.accessibility_range_value is None
            ):
                node._spinner_phase = (node._spinner_phase + delta_seconds * 0.8) % 1.0
                animated = True
            pending.extend(node.children)
        return animated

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
        self._diagnostics = replace(
            self._diagnostics, resize_count=self._diagnostics.resize_count + 1
        )
        self.adaptive_info = compute_window_adaptive_info(
            self.width, self.height,
            pixel_width=self.pixel_width, pixel_height=self.pixel_height,
            scale_x=self.scale_x, scale_y=self.scale_y,
        )
        if hasattr(self.layout_engine, "adaptive_info"):
            self.layout_engine.adaptive_info = self.adaptive_info
        self._notify_viewport_resize(width, height)
        resize_renderer = getattr(self.renderer, "resize", None)
        if callable(resize_renderer):
            resize_renderer(RenderSize(
                max(1, int(round(self.width))),
                max(1, int(round(self.height))),
                self.scale_x,
                self.scale_y,
            ))
        self._motion_hovered = None
        self._motion_pressed.clear()
        self._motion_keyboard_pressed = None
        for node, _, _, _ in tuple(self._motion_states.values()):
            self._update_interaction_motion(node)
        if self._event_batch_depth:
            self._mark_pending_render()
        else:
            self.render()

    def stop(self):
        self._assert_owner_thread()
        if not self._started and self.component.node is None:
            return
        root_scope = getattr(self.component.node, "_recompose_scope", None)
        scope_dispose_error = None
        if root_scope is not None:
            root_scope.set_invalidation_callback(None)
            try:
                root_scope.dispose()
            except Exception as exc:
                scope_dispose_error = exc
        try:
            self.effect_task_runner.shutdown()
        except Exception as exc:
            if scope_dispose_error is None:
                scope_dispose_error = exc
        if self.dispatcher is not None:
            self.dispatcher.reset()
        self.dispatcher = None
        self.overlays.on_change = None
        self.overlays.dismiss_all(reason="runtime-stop")
        self.animations.cancel_all()
        self.animations.on_change = None
        self.animation_clock.clear()
        self.component.unmount()
        self._known_overlay_handles.clear()
        self._overlay_return_focus.clear()
        self._last_overlay_handle = None
        self._motion_hovered = None
        self._motion_focused = None
        self._motion_pressed.clear()
        self._motion_keyboard_pressed = None
        self._motion_states.clear()
        self._pending_render = False
        self._pending_render_layout = True
        self._started = False
        self.dispatchers.close()
        if scope_dispose_error is not None:
            raise scope_dispose_error


@dataclass
class DesktopApp:
    """Run a composable layout tree in a native window."""

    title: str = "Yuktara-UI Application"
    width: int | None = None
    height: int | None = None
    theme: NativeTheme = field(default_factory=NativeTheme)
    resizable: bool = True
    borderless: bool = False
    min_width: int = 320
    min_height: int = 240
    window_corner_radius: float | None = None
    icon_path: str | None = None
    title_bar_mode: TitleBar | str = TitleBar.AUTO
    title_bar_dark: bool | None = None
    renderer_backend: str = "auto"
    web_style: WebStyle = field(default_factory=WebStyle)
    overlays: OverlayManager = field(default_factory=OverlayManager, init=False)
    window: object | None = field(default=None, init=False, repr=False)
    services: PlatformServices = field(default_factory=PlatformServices, init=False, repr=False)
    renderer: object | None = field(default=None, init=False, repr=False)
    runtime: NativeRuntime | None = field(default=None, init=False, repr=False)

    def __post_init__(self):
        if not isinstance(self.web_style, WebStyle):
            raise TypeError("web_style must be a WebStyle")
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("title must be a non-empty string")
        if len(self.title) > 256 or "\x00" in self.title:
            raise ValueError("title must be at most 256 characters and contain no null bytes")
        if (self.width is None) != (self.height is None):
            raise ValueError("window width and height must be provided together")
        if self.width is not None:
            _positive_integer_dimension(self.width, "window width")
            _positive_integer_dimension(self.height, "window height")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        if not isinstance(self.resizable, bool):
            raise TypeError("resizable must be a boolean")
        if not isinstance(self.borderless, bool):
            raise TypeError("borderless must be a boolean")
        for name, value in (("min_width", self.min_width), ("min_height", self.min_height)):
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError(f"{name} must be an integer")
        if self.min_width < 0 or self.min_height < 0 or (self.min_width == 0) != (self.min_height == 0):
            raise ValueError("minimum window dimensions must both be zero or positive")
        if self.window_corner_radius is not None:
            if isinstance(self.window_corner_radius, bool) or not isinstance(
                self.window_corner_radius, (int, float)
            ):
                raise TypeError("window_corner_radius must be a finite non-negative number or None")
            self.window_corner_radius = float(self.window_corner_radius)
            if not isfinite(self.window_corner_radius) or self.window_corner_radius < 0:
                raise ValueError("window_corner_radius must be a finite non-negative number")
        if self.icon_path is not None:
            if not isinstance(self.icon_path, str):
                raise TypeError("icon_path must be a string or None")
            if not self.icon_path.strip() or "\x00" in self.icon_path:
                raise ValueError("icon_path must be a non-empty path without null bytes")
        if not isinstance(self.title_bar_mode, str):
            raise TypeError("title_bar_mode must be a string")
        if self.title_bar_mode not in TITLE_BAR_MODES:
            raise ValueError(f"title_bar_mode must be one of {TITLE_BAR_MODES}")
        if self.title_bar_dark is not None and not isinstance(self.title_bar_dark, bool):
            raise TypeError("title_bar_dark must be a bool or None")
        if not isinstance(self.renderer_backend, str) or self.renderer_backend not in {
            "auto", "cpu", "opengl"
        }:
            raise ValueError("renderer_backend must be 'auto', 'cpu' or 'opengl'.")

    def run(self, root_builder: Callable[[], LayoutNode], *,
            max_frames: int | None = None,
            on_lifecycle: Callable[[str], None] | None = None) -> None:
        """Open the window and run until quit; ``max_frames`` supports smoke tests."""
        if not callable(root_builder):
            raise TypeError("root_builder must be callable")
        if on_lifecycle is not None and not callable(on_lifecycle):
            raise TypeError("on_lifecycle must be callable or None")
        if max_frames is not None and (
            isinstance(max_frames, bool) or not isinstance(max_frames, int) or max_frames < 1
        ):
            raise ValueError("max_frames must be a positive integer or None")

        from core.mobile import mobile_build
        capture = mobile_build.get()
        if capture is not None:
            with LocalTheme.provides(self.theme), LocalRules.provides(self.theme.rules):
                capture.screen(self.title, root_builder())
            return
        from backends import launch
        launch(self, root_builder, max_frames, on_lifecycle)