"""Formula-driven elevation and shadow tokens for Yuktara UI."""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite, sqrt


@dataclass(frozen=True, slots=True)
class ShadowLayer:
    """One physically rendered shadow contribution."""

    sigma: float
    offset_y: float
    alpha: float

    def __post_init__(self) -> None:
        values = (self.sigma, self.offset_y, self.alpha)
        if any(not isfinite(value) for value in values):
            raise ValueError("shadow layer values must be finite")
        if self.sigma < 0 or self.alpha < 0 or self.alpha > 1:
            raise ValueError("shadow sigma must be non-negative and alpha in 0..1")


@dataclass(frozen=True, slots=True)
class Elevation:
    """Two-layer ambient/key shadow model for elevation levels 0..5."""

    level: int
    ambient: ShadowLayer
    key: ShadowLayer

    @classmethod
    def from_level(cls, level: int) -> "Elevation":
        if isinstance(level, bool) or not isinstance(level, int) or not 0 <= level <= 5:
            raise ValueError("elevation level must be an integer in 0..5")
        root = sqrt(level)
        return cls(
            level=level,
            ambient=ShadowLayer(
                sigma=2.0 * root,
                offset_y=0.0,
                alpha=min(0.12, 0.024 * level),
            ),
            key=ShadowLayer(
                sigma=1.25 * root,
                offset_y=0.5 * level,
                alpha=min(0.18, 0.036 * level),
            ),
        )

    @property
    def layers(self) -> tuple[ShadowLayer, ...]:
        if self.level == 0:
            return ()
        return self.ambient, self.key


def elevation(level: int) -> Elevation:
    """Return deterministic shadow tokens for elevation level 0..5."""
    return Elevation.from_level(level)


__all__ = ["ShadowLayer", "Elevation", "elevation"]
