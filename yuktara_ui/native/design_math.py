"""Canonical mathematical design primitives for Yuktara UI.

All dimensions are expressed in logical pixels. Renderers convert logical
coordinates to physical pixels using the active display scale.
"""
from __future__ import annotations

from math import exp, isfinite
from typing import Final

U: Final[float] = 4.0
N: Final[float] = 5.0
SIGMA: Final[float] = 0.6
CONTROL_HEIGHTS: Final[dict[str, int]] = {"sm": 32, "md": 40, "lg": 48}
CARD_RADII: Final[dict[str, int]] = {"sm": 12, "md": 16, "lg": 24, "xl": 28}
SPACING_STEPS: Final[tuple[int, ...]] = (1, 2, 3, 4, 6, 8, 12, 16)


def _finite(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite number")
    result = float(value)
    if not isfinite(result):
        raise ValueError(f"{name} must be a finite number")
    return result


def snap(value: float, step: float = U) -> float:
    """Snap a logical dimension to the nearest step (default: 4 logical px)."""
    value, step = _finite(value, "value"), _finite(step, "step")
    if step <= 0:
        raise ValueError("step must be positive")
    return step * round(value / step)


def pixel_snap(value: float, scale: float = 1.0) -> float:
    """Snap a logical coordinate to the physical device-pixel grid."""
    value, scale = _finite(value, "value"), _finite(scale, "scale")
    if scale <= 0:
        raise ValueError("scale must be positive")
    return round(value * scale) / scale


def space(n: int) -> float:
    if isinstance(n, bool) or not isinstance(n, int) or n not in SPACING_STEPS:
        raise ValueError(f"spacing step must be one of {SPACING_STEPS}")
    return U * n


def font_size(n: int, base: float = 16.0, ratio: float = 1.2) -> int:
    base, ratio = _finite(base, "base"), _finite(ratio, "ratio")
    if isinstance(n, bool) or not isinstance(n, int) or not -2 <= n <= 6:
        raise ValueError("type-scale index n must be an integer in -2..6")
    if base <= 0 or ratio <= 0:
        raise ValueError("base and ratio must be positive")
    return round(base * ratio**n)


def line_height(font: float, n: int = 0) -> float:
    font = _finite(font, "font")
    if font <= 0:
        raise ValueError("font must be positive")
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("n must be an integer")
    return snap(font * (1.5 - 0.1 * min(max(n, 0), 5)))


def tracking_em(font: float) -> float:
    font = _finite(font, "font")
    if font <= 0:
        raise ValueError("font must be positive")
    return -0.0223 + 0.185 * exp(-0.1745 * font)


def control(height: int) -> dict[str, float | int]:
    """Derive a control metric set from its canonical 32/40/48 px height.

    Horizontal padding uses 0.375H: the supplied design table's 12/16/20 px
    values are authoritative; 0.1H would produce 4/4/4 px after snapping.
    """
    if isinstance(height, bool) or height not in CONTROL_HEIGHTS.values():
        raise ValueError(f"height must be one of {tuple(CONTROL_HEIGHTS.values())}")
    font = round(0.375 * height)
    line = snap(1.4 * font)
    pad_x = snap(0.375 * height)
    return {
        "height": height,
        "font": font,
        "line": line,
        "pad_x": pad_x,
        "pad_y": (height - line) / 2,
        "icon": line,
        "gap": pad_x / 2,
        "radius": 0.3 * height,
        "hit": max(height, 44),
    }


def corner_extent(radius: float, width: float, height: float) -> float:
    radius, width, height = (
        _finite(radius, "radius"),
        _finite(width, "width"),
        _finite(height, "height"),
    )
    if min(radius, width, height) < 0:
        raise ValueError("radius and dimensions must be non-negative")
    return min(radius * (1.0 + SIGMA), min(width, height) / 2.0)


def inner_radius(outer_radius: float, padding: float) -> float:
    outer_radius, padding = _finite(outer_radius, "outer_radius"), _finite(padding, "padding")
    if outer_radius < 0 or padding < 0:
        raise ValueError("outer_radius and padding must be non-negative")
    return max(outer_radius - padding, U)


def baseline(top: float, height: float, cap_height: float) -> float:
    top, height, cap_height = (
        _finite(top, "top"),
        _finite(height, "height"),
        _finite(cap_height, "cap_height"),
    )
    if height < 0 or cap_height < 0:
        raise ValueError("height and cap_height must be non-negative")
    return top + (height + cap_height) / 2.0


SM: Final[dict[str, float | int]] = control(32)
MD: Final[dict[str, float | int]] = control(40)
LG: Final[dict[str, float | int]] = control(48)

__all__ = [
    "U", "N", "SIGMA", "CONTROL_HEIGHTS", "CARD_RADII", "SPACING_STEPS",
    "snap", "pixel_snap", "space", "font_size", "line_height", "tracking_em",
    "control", "corner_extent", "inner_radius", "baseline", "SM", "MD", "LG",
]
