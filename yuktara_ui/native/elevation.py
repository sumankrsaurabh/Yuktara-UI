"""Formula-derived elevation and shadow tokens for native Yuktara surfaces."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from .. import _generated_design_tokens as tokens


@dataclass(frozen=True, slots=True)
class ShadowStyle:
    """One deterministic shadow layer in logical pixels."""

    offset_x: float
    offset_y: float
    blur: float
    spread: float
    opacity: float


def elevation_shadow(level: int, *, dark: bool = False) -> ShadowStyle:
    """Resolve elevation 0..4 from shared blur tokens and fixed ratios.

    Offset is 1/4 of the token blur. Opacity grows linearly by 0.02 per
    elevation level from a 0.08 base; dark surfaces use 1.25x opacity.
    """
    if isinstance(level, bool) or not isinstance(level, int) or not 0 <= level <= 4:
        raise ValueError("elevation level must be an integer from 0 to 4")
    if not isinstance(dark, bool):
        raise TypeError("dark must be a bool")
    blur = float(getattr(tokens, f"TOKEN_ELEVATION_LEVEL_{level}"))
    opacity = 0.0 if level == 0 else (0.08 + 0.02 * level) * (1.25 if dark else 1.0)
    return ShadowStyle(
        offset_x=0.0,
        offset_y=blur / 4.0,
        blur=blur,
        spread=0.0,
        opacity=opacity,
    )


__all__ = ["ShadowStyle", "elevation_shadow"]
