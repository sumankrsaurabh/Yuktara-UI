"""Declarative frame-based animations (tween and damped spring)."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite, sqrt
from typing import Callable

from compose.animation_engine import AnimationManager, SpringSpec
from themes._generated_design_tokens import (
    TOKEN_MOTION_BASE,
    TOKEN_MOTION_EASING_STANDARD,
)
from .composition_local import CompositionLocal
from .state import State, mutable_state_of, remember


@dataclass
class AnimationClock:
    """Stepped once per native frame with delta_seconds."""

    def __init__(self, *, reduced_motion: bool = False) -> None:
        if not isinstance(reduced_motion, bool):
            raise TypeError("reduced_motion must be a boolean")
        self._animations: dict[int, Callable[[float], bool]] = {}
        self._finish_callbacks: dict[int, Callable[[], None]] = {}
        self._next_id = 0
        self.reduced_motion = reduced_motion

    def register(
        self,
        step_fn: Callable[[float], bool],
        *,
        on_finish: Callable[[], None] | None = None,
    ) -> int:
        if not callable(step_fn):
            raise TypeError("animation step must be callable")
        if on_finish is not None and not callable(on_finish):
            raise TypeError("animation finish callback must be callable or None")
        self._next_id += 1
        handle = self._next_id
        if self.reduced_motion:
            if on_finish is not None:
                on_finish()
            return handle
        self._animations[handle] = step_fn
        if on_finish is not None:
            self._finish_callbacks[handle] = on_finish
        return handle

    def cancel(self, handle: int | None) -> bool:
        if handle is None:
            return False
        self._finish_callbacks.pop(handle, None)
        return self._animations.pop(handle, None) is not None

    def clear(self) -> int:
        count = len(self._animations)
        self._animations.clear()
        self._finish_callbacks.clear()
        return count

    def set_reduced_motion(self, enabled: bool) -> None:
        if not isinstance(enabled, bool):
            raise TypeError("reduced_motion must be a boolean")
        if enabled == self.reduced_motion:
            return
        self.reduced_motion = enabled
        if enabled:
            callbacks = tuple(self._finish_callbacks.values())
            self.clear()
            for callback in callbacks:
                callback()

    def tick(self, dt: float) -> int:
        if isinstance(dt, bool) or not isinstance(dt, (int, float)):
            raise TypeError("animation delta must be a finite non-negative number")
        dt = float(dt)
        if not isfinite(dt) or dt < 0:
            raise ValueError("animation delta must be a finite non-negative number")
        stepped = 0
        for handle, step_fn in tuple(self._animations.items()):
            if self._animations.get(handle) is not step_fn:
                continue
            stepped += 1
            if not step_fn(dt) and self._animations.get(handle) is step_fn:
                del self._animations[handle]
                finish = self._finish_callbacks.pop(handle, None)
                if finish is not None:
                    finish()
        return stepped


DEFAULT_CLOCK = AnimationClock()
LocalAnimationClock: CompositionLocal[AnimationClock] = CompositionLocal(lambda: DEFAULT_CLOCK)


def animate_float_as_state(
    target: float,
    *,
    duration_ms: float = TOKEN_MOTION_BASE,
    spring: bool = False,
    damping_ratio: float = 0.85,
    stiffness: float = 320.0,
    spring_spec: SpringSpec | None = None,
    initial_velocity: float | None = None,
    easing: str = TOKEN_MOTION_EASING_STANDARD,
    clock: AnimationClock | None = None,
) -> State[float]:
    """Smoothly animate a float toward ``target`` across rendered frames."""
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
    spring = spring or spring_spec is not None
    if spring_spec is not None:
        damping_ratio = spring_spec.damping_ratio
        stiffness = spring_spec.stiffness
    if spring:
        for value, name in ((damping_ratio, "damping_ratio"), (stiffness, "stiffness")):
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError(f"{name} must be a finite positive number")
            if not isfinite(float(value)) or value <= 0:
                raise ValueError(f"{name} must be a finite positive number")
    clock = clock or LocalAnimationClock.current
    state = remember(lambda: mutable_state_of(float(target)))
    vel = remember(lambda: [0.0])
    last_target = remember(lambda: [float(target)])
    active_animation = remember(lambda: [None])

    if float(target) != last_target[0]:
        last_target[0] = float(target)
        clock.cancel(active_animation[0])
        start_val = state.value
        if initial_velocity is not None:
            vel[0] = float(initial_velocity)
        elapsed = [0.0]
        duration_s = max(0.001, duration_ms / 1000.0)
        easing_function = AnimationManager.EASINGS[easing]

        def step(dt: float) -> bool:
            if not spring:
                elapsed[0] = min(duration_s, elapsed[0] + dt)
                p = elapsed[0] / duration_s
                eased = easing_function(p)
                state.value = start_val + (target - start_val) * eased
                return elapsed[0] < duration_s
            remaining = min(dt, 0.25)
            while remaining > 0.0:
                step_dt = min(remaining, 1.0 / 120.0)
                disp = state.value - target
                mass = spring_spec.mass if spring_spec is not None else 1.0
                accel = (
                    -stiffness * disp
                    - 2.0 * damping_ratio * sqrt(stiffness * mass) * vel[0]
                ) / mass
                vel[0] += accel * step_dt
                state.value += vel[0] * step_dt
                remaining -= step_dt
            position_threshold = (
                spring_spec.position_threshold if spring_spec is not None else 0.01
            )
            velocity_threshold = (
                spring_spec.velocity_threshold if spring_spec is not None else 0.01
            )
            settled = (
                abs(state.value - target) < position_threshold
                and abs(vel[0]) < velocity_threshold
            )
            if settled:
                state.value = float(target)
            return not settled

        if duration_ms <= 0 or clock.reduced_motion:
            state.value = float(target)
            vel[0] = 0.0
            active_animation[0] = None
        else:
            def finish() -> None:
                state.value = float(target)
                vel[0] = 0.0
                active_animation[0] = None

            active_animation[0] = clock.register(step, on_finish=finish)
    return state