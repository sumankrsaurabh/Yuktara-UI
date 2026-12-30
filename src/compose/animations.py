"""Declarative frame-based animations (tween and damped spring)."""
from __future__ import annotations

from collections.abc import Callable
from math import isfinite, sqrt
from threading import RLock

from compose.animation_engine import AnimationManager, SpringSpec
from core.units import Duration
from themes._generated_design_tokens import (
    TOKEN_MOTION_BASE,
    TOKEN_MOTION_EASING_STANDARD,
)
from .composition_local import CompositionLocal
from .state import State, mutable_state_of, remember

MAX_ANIMATIONS = 4096


def _raise_if_errors(message: str, errors: list[Exception]) -> None:
    if not errors:
        return
    if len(errors) == 1:
        raise errors[0]
    raise ExceptionGroup(message, errors)


class AnimationClock:
    """Thread-safe clock stepped once per native frame with delta_seconds."""

    def __init__(self, *, reduced_motion: bool = False) -> None:
        if not isinstance(reduced_motion, bool):
            raise TypeError("reduced_motion must be a boolean")
        self._lock = RLock()
        self._animations: dict[int, Callable[[float], bool]] = {}
        self._finish_callbacks: dict[int, Callable[[], None]] = {}
        self._layout_required: dict[int, bool] = {}
        self._next_id = 0
        self._last_tick_requires_layout = True
        self._reduced_motion = reduced_motion

    @property
    def reduced_motion(self) -> bool:
        with self._lock:
            return self._reduced_motion

    @property
    def last_tick_requires_layout(self) -> bool:
        with self._lock:
            return self._last_tick_requires_layout

    def register(
        self,
        step_fn: Callable[[float], bool],
        *,
        on_finish: Callable[[], None] | None = None,
        requires_layout: bool = True,
    ) -> int:
        if not callable(step_fn):
            raise TypeError("animation step must be callable")
        if on_finish is not None and not callable(on_finish):
            raise TypeError("animation finish callback must be callable or None")
        if not isinstance(requires_layout, bool):
            raise TypeError("requires_layout must be a boolean")

        with self._lock:
            self._next_id += 1
            handle = self._next_id
            if self._reduced_motion:
                reduced = True
            else:
                if len(self._animations) >= MAX_ANIMATIONS:
                    raise RuntimeError(
                        f"animation clock limit ({MAX_ANIMATIONS}) reached"
                    )
                self._animations[handle] = step_fn
                self._layout_required[handle] = requires_layout
                if on_finish is not None:
                    self._finish_callbacks[handle] = on_finish
                reduced = False

        if reduced and on_finish is not None:
            on_finish()
        return handle

    def cancel(self, handle: int | None) -> bool:
        if handle is None:
            return False
        with self._lock:
            self._finish_callbacks.pop(handle, None)
            self._layout_required.pop(handle, None)
            return self._animations.pop(handle, None) is not None

    def clear(self) -> int:
        with self._lock:
            count = len(self._animations)
            self._animations.clear()
            self._finish_callbacks.clear()
            self._layout_required.clear()
            return count

    def set_reduced_motion(self, enabled: bool) -> None:
        if not isinstance(enabled, bool):
            raise TypeError("reduced_motion must be a boolean")
        with self._lock:
            if enabled == self._reduced_motion:
                return
            self._reduced_motion = enabled
            if not enabled:
                return
            callbacks = tuple(self._finish_callbacks.values())
            self._animations.clear()
            self._finish_callbacks.clear()
            self._layout_required.clear()

        errors: list[Exception] = []
        for callback in callbacks:
            try:
                callback()
            except Exception as exc:
                errors.append(exc)
        _raise_if_errors("errors occurred while finishing animations for reduced motion", errors)

    def tick(self, dt: float) -> int:
        if isinstance(dt, bool) or not isinstance(dt, (int, float)):
            raise TypeError("animation delta must be a finite non-negative number")
        dt = float(dt)
        if not isfinite(dt) or dt < 0:
            raise ValueError("animation delta must be a finite non-negative number")

        with self._lock:
            snapshot = tuple(self._animations.items())
            self._last_tick_requires_layout = False

        stepped = 0
        requires_layout = False
        errors: list[Exception] = []

        for handle, step_fn in snapshot:
            with self._lock:
                if self._animations.get(handle) is not step_fn:
                    continue
                requires_layout = requires_layout or self._layout_required.get(handle, True)
            stepped += 1
            try:
                keep_running = step_fn(dt)
            except Exception as exc:
                keep_running = False
                errors.append(exc)

            if not keep_running:
                with self._lock:
                    if self._animations.get(handle) is step_fn:
                        del self._animations[handle]
                        self._layout_required.pop(handle, None)
                        finish = self._finish_callbacks.pop(handle, None)
                    else:
                        finish = None
                if finish is not None:
                    try:
                        finish()
                    except Exception as exc:
                        errors.append(exc)

        with self._lock:
            self._last_tick_requires_layout = requires_layout

        _raise_if_errors("errors occurred during animation clock tick", errors)
        return stepped


DEFAULT_CLOCK = AnimationClock()
LocalAnimationClock: CompositionLocal[AnimationClock] = CompositionLocal(
    lambda: DEFAULT_CLOCK, name="LocalAnimationClock"
)


def animate_float_as_state(
    target: float,
    *,
    duration_ms: float | Duration = TOKEN_MOTION_BASE,
    spring: bool = False,
    damping_ratio: float = 0.85,
    stiffness: float = 320.0,
    spring_spec: SpringSpec | None = None,
    initial_velocity: float | None = None,
    easing: str = TOKEN_MOTION_EASING_STANDARD,
    clock: AnimationClock | None = None,
) -> State[float]:
    """Smoothly animate a float toward ``target`` across rendered frames."""
    if isinstance(duration_ms, Duration):
        duration_ms = duration_ms.value * 1000
    for value, name in ((target, "target"), (duration_ms, "duration_ms")):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(f"{name} must be a finite number")
        if not isfinite(float(value)):
            raise ValueError(f"{name} must be a finite number")
    if duration_ms < 0:
        raise ValueError("duration_ms must be non-negative")
    if not isinstance(spring, bool):
        raise TypeError("spring must be a boolean")
    if spring_spec is not None and not isinstance(spring_spec, SpringSpec):
        raise TypeError("spring_spec must be a SpringSpec or None")
    if initial_velocity is not None:
        if isinstance(initial_velocity, bool) or not isinstance(initial_velocity, (int, float)):
            raise TypeError("initial_velocity must be a finite number or None")
        if not isfinite(float(initial_velocity)):
            raise ValueError("initial_velocity must be finite")
    if not isinstance(easing, str) or easing not in AnimationManager.EASINGS:
        raise ValueError(f"easing must be one of {sorted(AnimationManager.EASINGS)}")

    target_val = float(target)
    use_spring = spring or spring_spec is not None
    mass = 1.0
    if spring_spec is not None:
        damping_ratio = spring_spec.damping_ratio
        stiffness = spring_spec.stiffness
        mass = spring_spec.mass
    if use_spring:
        for value, name in (
            (damping_ratio, "damping_ratio"),
            (stiffness, "stiffness"),
            (mass, "mass"),
        ):
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError(f"{name} must be a finite positive number")
            if not isfinite(float(value)) or value <= 0:
                raise ValueError(f"{name} must be a finite positive number")

    active_clock = clock or LocalAnimationClock.current
    state = remember(lambda: mutable_state_of(target_val))
    vel = remember(lambda: [0.0])
    last_target = remember(lambda: [target_val])
    active_animation = remember(lambda: [None])

    if target_val != last_target[0]:
        last_target[0] = target_val
        active_clock.cancel(active_animation[0])
        start_val = state.value
        if initial_velocity is not None:
            vel[0] = float(initial_velocity)
        elapsed = [0.0]
        duration_s = max(0.001, float(duration_ms) / 1000.0)
        easing_function = AnimationManager.EASINGS[easing]
        position_threshold = (
            spring_spec.position_threshold if spring_spec is not None else 0.01
        )
        velocity_threshold = (
            spring_spec.velocity_threshold if spring_spec is not None else 0.01
        )

        def step(dt: float) -> bool:
            if not use_spring:
                elapsed[0] = min(duration_s, elapsed[0] + dt)
                p = elapsed[0] / duration_s
                eased = easing_function(p)
                state.value = start_val + (target_val - start_val) * eased
                return elapsed[0] < duration_s

            remaining = min(dt, 0.25)
            damping_coeff = 2.0 * damping_ratio * sqrt(stiffness * mass)
            while remaining > 0.0:
                step_dt = min(remaining, 1.0 / 120.0)
                disp = state.value - target_val
                accel = (-stiffness * disp - damping_coeff * vel[0]) / mass
                vel[0] += accel * step_dt
                state.value += vel[0] * step_dt
                remaining -= step_dt

            settled = (
                abs(state.value - target_val) < position_threshold
                and abs(vel[0]) < velocity_threshold
            )
            if settled:
                state.value = target_val
                vel[0] = 0.0
            return not settled

        if active_clock.reduced_motion or (not use_spring and duration_ms <= 0):
            state.value = target_val
            vel[0] = 0.0
            active_animation[0] = None
        else:
            def finish() -> None:
                state.value = target_val
                vel[0] = 0.0
                active_animation[0] = None

            active_animation[0] = active_clock.register(step, on_finish=finish)
    return state


__all__ = [
    "AnimationClock",
    "DEFAULT_CLOCK",
    "LocalAnimationClock",
    "animate_float_as_state",
]