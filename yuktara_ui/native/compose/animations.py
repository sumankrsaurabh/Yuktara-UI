"""Declarative frame-based animations (tween and damped spring)."""
from __future__ import annotations

from dataclasses import dataclass
from math import exp, sqrt
from typing import Callable

from .state import State, mutable_state_of, remember


@dataclass
class AnimationClock:
    """Stepped once per SDL3 frame with delta_seconds."""
    _animations: list[Callable[[float], bool]]

    def __init__(self) -> None:
        self._animations = []

    def register(self, step_fn: Callable[[float], bool]) -> None:
        self._animations.append(step_fn)

    def tick(self, dt: float) -> None:
        self._animations = [fn for fn in self._animations if fn(dt)]


DEFAULT_CLOCK = AnimationClock()


def animate_float_as_state(
    target: float,
    *,
    duration_ms: float = 220.0,
    spring: bool = False,
    damping_ratio: float = 0.85,
    stiffness: float = 320.0,
    clock: AnimationClock = DEFAULT_CLOCK,
) -> State[float]:
    """Smoothly animate a float toward ``target`` across rendered frames."""
    state = remember(lambda: mutable_state_of(float(target)))
    vel = remember(lambda: [0.0])
    last_target = remember(lambda: [float(target)])

    if float(target) != last_target[0]:
        last_target[0] = float(target)
        start_val = state.value
        elapsed = [0.0]
        duration_s = max(0.001, duration_ms / 1000.0)

        def step(dt: float) -> bool:
            if not spring:
                elapsed[0] = min(duration_s, elapsed[0] + dt)
                p = elapsed[0] / duration_s
                # Cubic ease-out
                eased = 1.0 - (1.0 - p) ** 3
                state.value = start_val + (target - start_val) * eased
                return elapsed[0] < duration_s
            # Critically/under-damped spring integration
            disp = state.value - target
            accel = -stiffness * disp - 2.0 * damping_ratio * sqrt(stiffness) * vel[0]
            vel[0] += accel * dt
            state.value += vel[0] * dt
            settled = abs(state.value - target) < 0.01 and abs(vel[0]) < 0.01
            if settled:
                state.value = float(target)
            return not settled

        clock.register(step)
    return state