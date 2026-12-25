"""Nested superellipse corner resolution shared by surfaces and clipping."""
from __future__ import annotations

from math import isfinite


def _finite_nonnegative(value: float, name: str) -> float:
    """Validate a finite non-negative scalar without accepting bool or -0.0."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite number")
    result = float(value)
    if not isfinite(result):
        raise ValueError(f"{name} must be finite")
    if result < 0.0:
        raise ValueError(f"{name} must be non-negative")
    return 0.0 if result == 0.0 else result


def resolve_nested_radius(
    outer_radius: float, padding: float, original_inner_radius: float
) -> float:
    """Resolve a child's radius without over-insetting deep nested surfaces.

    For padding below half the outer radius, follow the inset-curve rule
    (outer radius minus padding), capped by the child's declared radius.
    At or beyond the half-radius threshold, preserve the child's original
    radius instead of collapsing it toward zero. The parent clip remains the
    authority at the intersection, so this never permits visible overflow.
    """
    outer = _finite_nonnegative(outer_radius, "outer_radius")
    pad = _finite_nonnegative(padding, "padding")
    inner = _finite_nonnegative(original_inner_radius, "original_inner_radius")
    if pad * 2.0 >= outer:
        return inner
    resolved = min(inner, max(0.0, outer - pad))
    return 0.0 if resolved == 0.0 else resolved


def normalize_corner_radii(
    width: float,
    height: float,
    top_left: float,
    top_right: float,
    bottom_right: float,
    bottom_left: float,
) -> tuple[float, float, float, float]:
    """Proportionally normalize corner radii when adjacent sums overlap."""
    w = _finite_nonnegative(width, "width")
    h = _finite_nonnegative(height, "height")
    tl = _finite_nonnegative(top_left, "top_left")
    tr = _finite_nonnegative(top_right, "top_right")
    br = _finite_nonnegative(bottom_right, "bottom_right")
    bl = _finite_nonnegative(bottom_left, "bottom_left")

    if w == 0.0 or h == 0.0:
        return (0.0, 0.0, 0.0, 0.0)

    factors = [1.0]
    for total, available in (
        (tl + tr, w),
        (bl + br, w),
        (tl + bl, h),
        (tr + br, h),
    ):
        if total > 0.0:
            factors.append(available / total)

    scale = min(factors)
    return (
        0.0 if tl * scale == 0.0 else tl * scale,
        0.0 if tr * scale == 0.0 else tr * scale,
        0.0 if br * scale == 0.0 else br * scale,
        0.0 if bl * scale == 0.0 else bl * scale,
    )


__all__ = ["resolve_nested_radius", "normalize_corner_radii"]