"""Deterministic, host-clock-driven animation primitives for native widgets."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from itertools import count
import math
from threading import RLock

from themes._generated_design_tokens import (
    TOKEN_MOTION_BASE,
    TOKEN_MOTION_EASING_STANDARD,
)

MAX_ANIMATIONS = 4096


def _raise_if_errors(message: str, errors: list[Exception]) -> None:
    if not errors:
        return
    if len(errors) == 1:
        raise errors[0]
    raise ExceptionGroup(message, errors)


@dataclass(frozen=True, slots=True)
class AnimationHandle:
    id: int


@dataclass(frozen=True, slots=True)
class SpringSpec:
    """Mass-spring-damper parameters for a physically based animation."""

    damping_ratio: float = 0.82
    stiffness: float = 280.0
    mass: float = 1.0
    position_threshold: float = 0.001
    velocity_threshold: float = 0.01

    def __post_init__(self) -> None:
        for name in (
            "damping_ratio",
            "stiffness",
            "mass",
            "position_threshold",
            "velocity_threshold",
        ):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError(f"SpringSpec {name} must be a finite positive number")
            if not math.isfinite(float(value)) or value <= 0:
                raise ValueError(f"SpringSpec {name} must be a finite positive number")

    @classmethod
    def gentle(cls) -> SpringSpec:
        return cls(damping_ratio=1.0, stiffness=180.0)

    @classmethod
    def responsive(cls) -> SpringSpec:
        return cls(damping_ratio=0.82, stiffness=420.0)

    @classmethod
    def bouncy(cls) -> SpringSpec:
        return cls(damping_ratio=0.55, stiffness=300.0)

    @classmethod
    def stiff(cls) -> SpringSpec:
        return cls(damping_ratio=1.0, stiffness=700.0)


@dataclass(frozen=True, slots=True)
class DecaySpec:
    """Exponential friction and optional bounds for momentum/inertial motion."""

    friction: float = 5.0
    velocity_threshold: float = 5.0
    minimum: float | None = None
    maximum: float | None = None

    def __post_init__(self) -> None:
        for name in ("friction", "velocity_threshold"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError(f"DecaySpec {name} must be a finite positive number")
            if not math.isfinite(float(value)) or value <= 0:
                raise ValueError(f"DecaySpec {name} must be a finite positive number")
        for name in ("minimum", "maximum"):
            value = getattr(self, name)
            if value is not None:
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise TypeError(f"DecaySpec {name} must be finite or None")
                if not math.isfinite(float(value)):
                    raise ValueError(f"DecaySpec {name} must be finite")
                object.__setattr__(self, name, float(value))
        if (
            self.minimum is not None
            and self.maximum is not None
            and self.minimum > self.maximum
        ):
            raise ValueError("DecaySpec minimum must not exceed maximum")


SPRING_GENTLE = SpringSpec.gentle()
SPRING_RESPONSIVE = SpringSpec.responsive()
SPRING_BOUNCY = SpringSpec.bouncy()
SPRING_STIFF = SpringSpec.stiff()
DECAY_DEFAULT = DecaySpec()


@dataclass
class _Animation:
    handle: AnimationHandle
    target: object
    attribute: str
    start: float
    end: float
    duration_ms: float
    elapsed_ms: float
    easing: Callable[[float], float]
    on_complete: Callable | None = None
    update: Callable[[float], bool] | None = None


class AnimationManager:
    """Thread-safe property interpolator driven by an explicit host clock."""

    EASINGS = {
        "linear": lambda t: t,
        "ease_in": lambda t: t * t,
        "ease_out": lambda t: 1 - (1 - t) * (1 - t),
        "ease_in_out": lambda t: 3 * t * t - 2 * t * t * t,
        "ease_out_cubic": lambda t: 1 - (1 - t) ** 3,
        "ease_in_sine": lambda t: 1 - math.cos(t * math.pi / 2),
        "ease_out_sine": lambda t: math.sin(t * math.pi / 2),
        "ease_in_out_sine": lambda t: -(math.cos(math.pi * t) - 1) / 2,
        "ease_in_quint": lambda t: t**5,
        "ease_out_quint": lambda t: 1 - (1 - t) ** 5,
        "ease_in_out_quint": lambda t: (
            16 * t**5 if t < 0.5 else 1 - (-2 * t + 2) ** 5 / 2
        ),
        "ease_out_back": lambda t: (
            1 + 2.70158 * (t - 1) ** 3 + 1.70158 * (t - 1) ** 2
        ),
        "ease_out_bounce": lambda t: (
            7.5625 * t * t
            if t < 1 / 2.75
            else 7.5625 * (t - 1.5 / 2.75) ** 2 + 0.75
            if t < 2 / 2.75
            else 7.5625 * (t - 2.25 / 2.75) ** 2 + 0.9375
            if t < 2.5 / 2.75
            else 7.5625 * (t - 2.625 / 2.75) ** 2 + 0.984375
        ),
    }

    def __init__(
        self,
        *,
        on_change: Callable | None = None,
        reduced_motion: bool = False,
        max_animations: int = MAX_ANIMATIONS,
    ) -> None:
        if not isinstance(reduced_motion, bool):
            raise TypeError("reduced_motion must be a boolean")
        if on_change is not None and not callable(on_change):
            raise TypeError("on_change must be callable or None")
        if isinstance(max_animations, bool) or not isinstance(max_animations, int) or max_animations <= 0:
            raise ValueError("max_animations must be a positive integer")
        self._lock = RLock()
        self._ids = count(1)
        self._animations: list[_Animation] = []
        self._max_animations = max_animations
        self.on_change = on_change
        self.reduced_motion = reduced_motion

    @property
    def active_count(self) -> int:
        with self._lock:
            return len(self._animations)

    @property
    def handles(self) -> tuple[AnimationHandle, ...]:
        with self._lock:
            return tuple(item.handle for item in self._animations)

    def _changed(self) -> None:
        callback = self.on_change
        if callback is not None:
            callback()

    @staticmethod
    def _number(value, label: str) -> float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(f"{label} must be an int or float")
        if not math.isfinite(float(value)):
            raise ValueError(f"{label} must be finite")
        return float(value)

    @staticmethod
    def _validate_target(target, attribute: str, on_complete: Callable | None) -> None:
        if target is None or not isinstance(attribute, str) or not attribute or "\x00" in attribute:
            raise ValueError("target and a non-empty attribute name without null bytes are required")
        if not hasattr(target, attribute):
            raise AttributeError(f"{type(target).__name__} has no attribute {attribute!r}")
        if on_complete is not None and not callable(on_complete):
            raise TypeError("on_complete must be callable")

    @staticmethod
    def _validate_property_value(attribute: str, value: float) -> None:
        if attribute == "opacity" and not 0.0 <= value <= 1.0:
            raise ValueError("opacity animation targets must be between 0 and 1")

    def _replace_animation_locked(self, target, attribute: str) -> None:
        self._animations = [
            item
            for item in self._animations
            if not (item.target is target and item.attribute == attribute)
        ]

    def _append_animation_locked(self, animation: _Animation) -> None:
        if len(self._animations) >= self._max_animations:
            raise RuntimeError(f"animation limit ({self._max_animations}) reached")
        self._animations.append(animation)

    def animate(
        self,
        target,
        attribute: str,
        to_value,
        *,
        duration_ms: float = TOKEN_MOTION_BASE,
        easing: str = TOKEN_MOTION_EASING_STANDARD,
        on_complete: Callable | None = None,
    ) -> AnimationHandle:
        """Animate ``target.attribute`` to a numeric value."""
        self._validate_target(target, attribute, on_complete)
        start = self._number(getattr(target, attribute), "starting value")
        end = self._number(to_value, "to_value")
        self._validate_property_value(attribute, end)
        duration = self._number(duration_ms, "duration_ms")
        if duration < 0:
            raise ValueError("duration_ms must be non-negative")
        if not isinstance(easing, str) or easing not in self.EASINGS:
            raise ValueError(f"easing must be one of {sorted(self.EASINGS)}")

        with self._lock:
            self._replace_animation_locked(target, attribute)
            handle = AnimationHandle(next(self._ids))
            immediate = self.reduced_motion or duration == 0 or start == end
            if not immediate:
                self._append_animation_locked(
                    _Animation(
                        handle,
                        target,
                        attribute,
                        start,
                        end,
                        duration,
                        0.0,
                        self.EASINGS[easing],
                        on_complete,
                    )
                )
        if immediate:
            setattr(target, attribute, end)
            self._changed()
            if on_complete is not None:
                on_complete()
        return handle

    def animate_spring(
        self,
        target,
        attribute: str,
        to_value: float,
        *,
        spec: SpringSpec = SPRING_RESPONSIVE,
        initial_velocity: float = 0.0,
        on_complete: Callable | None = None,
    ) -> AnimationHandle:
        """Animate a numeric property with an analytic damped spring solution."""
        self._validate_target(target, attribute, on_complete)
        if not isinstance(spec, SpringSpec):
            raise TypeError("spec must be a SpringSpec")
        start = self._number(getattr(target, attribute), "starting value")
        end = self._number(to_value, "to_value")
        velocity = self._number(initial_velocity, "initial_velocity")
        self._validate_property_value(attribute, end)

        displacement = start - end
        elapsed = [0.0]
        omega = math.sqrt(spec.stiffness / spec.mass)
        zeta = spec.damping_ratio

        def update(delta_ms: float) -> bool:
            elapsed[0] += delta_ms / 1000.0
            time = elapsed[0]
            if zeta < 1.0:
                damped_frequency = omega * math.sqrt(1.0 - zeta * zeta)
                coefficient = (velocity + zeta * omega * displacement) / damped_frequency
                cosine = math.cos(damped_frequency * time)
                sine = math.sin(damped_frequency * time)
                decay = math.exp(-zeta * omega * time)
                offset = decay * (displacement * cosine + coefficient * sine)
                speed = decay * (
                    (-zeta * omega * displacement + coefficient * damped_frequency) * cosine
                    + (-zeta * omega * coefficient - displacement * damped_frequency) * sine
                )
            elif zeta == 1.0:
                coefficient = velocity + omega * displacement
                decay = math.exp(-omega * time)
                offset = (displacement + coefficient * time) * decay
                speed = (coefficient - omega * (displacement + coefficient * time)) * decay
            else:
                root = math.sqrt(zeta * zeta - 1.0)
                rate_a = -omega * (zeta - root)
                rate_b = -omega * (zeta + root)
                coefficient_a = (velocity - rate_b * displacement) / (rate_a - rate_b)
                coefficient_b = displacement - coefficient_a
                part_a = coefficient_a * math.exp(rate_a * time)
                part_b = coefficient_b * math.exp(rate_b * time)
                offset = part_a + part_b
                speed = rate_a * part_a + rate_b * part_b

            value = end + offset
            if attribute == "opacity":
                value = min(1.0, max(0.0, value))
            setattr(target, attribute, value)
            settled = (
                abs(offset) <= spec.position_threshold
                and abs(speed) <= spec.velocity_threshold
            )
            if settled:
                setattr(target, attribute, end)
            return not settled

        with self._lock:
            self._replace_animation_locked(target, attribute)
            handle = AnimationHandle(next(self._ids))
            immediate = self.reduced_motion or (
                abs(displacement) <= spec.position_threshold
                and abs(velocity) <= spec.velocity_threshold
            )
            if not immediate:
                self._append_animation_locked(
                    _Animation(
                        handle,
                        target,
                        attribute,
                        start,
                        end,
                        0.0,
                        0.0,
                        self.EASINGS["linear"],
                        on_complete,
                        update,
                    )
                )
        if immediate:
            setattr(target, attribute, end)
            self._changed()
            if on_complete is not None:
                on_complete()
        return handle

    def animate_decay(
        self,
        target,
        attribute: str,
        initial_velocity: float,
        *,
        spec: DecaySpec = DECAY_DEFAULT,
        on_complete: Callable | None = None,
    ) -> AnimationHandle:
        """Animate a numeric property under exponential friction until it settles."""
        self._validate_target(target, attribute, on_complete)
        if not isinstance(spec, DecaySpec):
            raise TypeError("spec must be a DecaySpec")
        start = self._number(getattr(target, attribute), "starting value")
        velocity = self._number(initial_velocity, "initial_velocity")
        if spec.minimum is not None and start < spec.minimum:
            raise ValueError("starting value is below DecaySpec minimum")
        if spec.maximum is not None and start > spec.maximum:
            raise ValueError("starting value is above DecaySpec maximum")
        if attribute == "opacity":
            if spec.minimum is not None and not 0 <= spec.minimum <= 1:
                raise ValueError("opacity decay minimum must be between 0 and 1")
            if spec.maximum is not None and not 0 <= spec.maximum <= 1:
                raise ValueError("opacity decay maximum must be between 0 and 1")
        limit_min = spec.minimum
        limit_max = spec.maximum
        if attribute == "opacity":
            limit_min = max(0.0, limit_min) if limit_min is not None else 0.0
            limit_max = min(1.0, limit_max) if limit_max is not None else 1.0

        asymptote = start + velocity / spec.friction
        if limit_min is not None:
            asymptote = max(limit_min, asymptote)
        if limit_max is not None:
            asymptote = min(limit_max, asymptote)

        elapsed = [0.0]

        def update(delta_ms: float) -> bool:
            elapsed[0] += delta_ms / 1000.0
            decay = math.exp(-spec.friction * elapsed[0])
            value = start + velocity / spec.friction * (1.0 - decay)
            speed = velocity * decay
            if limit_min is not None and value < limit_min:
                value = limit_min
                speed = 0.0
            if limit_max is not None and value > limit_max:
                value = limit_max
                speed = 0.0
            setattr(target, attribute, value)
            settled = abs(speed) <= spec.velocity_threshold
            if settled:
                setattr(target, attribute, asymptote)
            return not settled

        with self._lock:
            self._replace_animation_locked(target, attribute)
            handle = AnimationHandle(next(self._ids))
            immediate = self.reduced_motion or abs(velocity) <= spec.velocity_threshold
            if not immediate:
                self._append_animation_locked(
                    _Animation(
                        handle,
                        target,
                        attribute,
                        start,
                        asymptote,
                        0.0,
                        0.0,
                        self.EASINGS["linear"],
                        on_complete,
                        update,
                    )
                )
        if immediate:
            setattr(target, attribute, asymptote)
            self._changed()
            if on_complete is not None:
                on_complete()
        return handle

    def cancel(self, handle: AnimationHandle, *, finish: bool = False) -> bool:
        with self._lock:
            item = next((entry for entry in self._animations if entry.handle == handle), None)
            if item is None:
                return False
            self._animations.remove(item)
        if finish:
            setattr(item.target, item.attribute, item.end)
            self._changed()
            if item.on_complete is not None:
                item.on_complete()
        return True

    def cancel_all(self) -> int:
        """Discard every active animation without applying final values."""
        with self._lock:
            count_removed = len(self._animations)
            self._animations.clear()
            return count_removed

    def set_reduced_motion(self, enabled: bool) -> None:
        if not isinstance(enabled, bool):
            raise TypeError("reduced_motion must be a boolean")
        with self._lock:
            if enabled == self.reduced_motion:
                return
            self.reduced_motion = enabled
        if enabled:
            self.finish_all()

    def finish_all(self) -> int:
        with self._lock:
            items, self._animations = self._animations, []
        for item in items:
            setattr(item.target, item.attribute, item.end)
        if items:
            self._changed()
        errors: list[Exception] = []
        for item in items:
            if item.on_complete is not None:
                try:
                    item.on_complete()
                except Exception as exc:
                    errors.append(exc)
        _raise_if_errors("errors occurred while finishing animations", errors)
        return len(items)

    def advance_time(self, delta_ms: float) -> int:
        delta = self._number(delta_ms, "delta_ms")
        if delta < 0:
            raise ValueError("delta_ms must be non-negative")
        with self._lock:
            if not self._animations or delta == 0:
                return 0
            snapshot = tuple(self._animations)

        completed: list[_Animation] = []
        changed = 0
        errors: list[Exception] = []
        for item in snapshot:
            try:
                if item.update is not None:
                    if not item.update(delta):
                        completed.append(item)
                else:
                    item.elapsed_ms = min(item.duration_ms, item.elapsed_ms + delta)
                    progress = item.elapsed_ms / item.duration_ms
                    value = item.start + (item.end - item.start) * item.easing(progress)
                    if progress >= 1:
                        value = item.end
                        completed.append(item)
                    if item.attribute == "opacity":
                        value = min(1.0, max(0.0, value))
                    setattr(item.target, item.attribute, value)
                changed += 1
            except Exception as exc:
                completed.append(item)
                errors.append(exc)

        with self._lock:
            for item in completed:
                if item in self._animations:
                    self._animations.remove(item)
        if changed:
            self._changed()
        for item in completed:
            if item.on_complete is not None:
                try:
                    item.on_complete()
                except Exception as exc:
                    errors.append(exc)
        _raise_if_errors("errors occurred while advancing animations", errors)
        return changed


__all__ = [
    "AnimationHandle",
    "AnimationManager",
    "DecaySpec",
    "DECAY_DEFAULT",
    "SPRING_BOUNCY",
    "SPRING_GENTLE",
    "SPRING_RESPONSIVE",
    "SPRING_STIFF",
    "SpringSpec",
]