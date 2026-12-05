"""Nested superellipse corner resolution shared by surfaces and clipping."""
from __future__ import annotations

from math import isfinite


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
    values = (outer_radius, padding, original_inner_radius)
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not isfinite(v)
           for v in values):
        raise ValueError("radii and padding must be finite numbers")
    if outer_radius < 0 or padding < 0 or original_inner_radius < 0:
        raise ValueError("radii and padding must be non-negative")
    if padding * 2 >= outer_radius:
        return float(original_inner_radius)
    return min(float(original_inner_radius), max(0.0, float(outer_radius) - float(padding)))


def normalize_corner_radii(
    width: float, height: float, top_left: float, top_right: float,
    bottom_right: float, bottom_left: float
) -> tuple[float, float, float, float]:
    """Proportionally normalize corner radii when adjacent sums overlap."""
    values = (width, height, top_left, top_right, bottom_right, bottom_left)
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not isfinite(v)
           for v in values):
        raise ValueError("geometry values must be finite numbers")
    if width < 0 or height < 0 or any(r < 0 for r in values[2:]):
        raise ValueError("dimensions and radii must be non-negative")
    tl, tr, br, bl = map(float, values[2:])
    factors = [1.0]
    for total, available in (
        (tl + tr, width), (bl + br, width),
        (tl + bl, height), (tr + br, height),
    ):
        if total > 0:
            factors.append(available / total)
    scale = min(1.0, *factors)
    return tl * scale, tr * scale, br * scale, bl * scale


__all__ = ["resolve_nested_radius", "normalize_corner_radii"]
