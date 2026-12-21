"""Apple-style continuous corner path for all rounded Skia surfaces."""
from __future__ import annotations

from collections import OrderedDict
from math import cos, isfinite, radians, sin, tan

from rendering.design_math import SIGMA, continuous_corner_params

_PATH_CACHE: OrderedDict[tuple[float, ...], object] = OrderedDict()
_MAX_CACHED_PATHS = 512


def continuous_corner_path(
    skia,
    rect,
    radius: float | tuple[float, float, float, float],
    smoothing: float = SIGMA,
):
    """Build a closed, tangent-continuous corner path inside the rectangle.

    Returns None for a zero radius, preserving the renderer's rectangle
    contract. The radius is clamped by the shorter half-axis in design math.
    """
    width, height = float(rect.width()), float(rect.height())
    if isinstance(radius, (tuple, list)):
        if len(radius) != 4:
            raise ValueError("corner radii must contain four values")
        radii = tuple(float(value) for value in radius)
        if any(not isfinite(value) or value < 0 for value in radii):
            raise ValueError("corner radii must be finite and non-negative")
    else:
        value = float(radius)
        if not isfinite(value) or value < 0:
            raise ValueError("radius must be finite and non-negative")
        radii = (value, value, value, value)
    if not any(radii) or width <= 0.0 or height <= 0.0:
        return None
    left, top = float(rect.left()), float(rect.top())
    key = (
        round(width, 2),
        round(height, 2),
        *(round(value, 2) for value in radii),
        round(float(smoothing), 4),
    )
    cached = _PATH_CACHE.get(key)
    if cached is not None:
        _PATH_CACHE.move_to_end(key)
        copy = skia.Path(cached)
        copy.offset(left, top)
        return copy
    corners = []
    for corner_radius, orientation in zip(
        (radii[1], radii[2], radii[3], radii[0]),
        (
            ((1.0, 0.0), (0.0, 1.0)),
            ((0.0, 1.0), (-1.0, 0.0)),
            ((-1.0, 0.0), (0.0, -1.0)),
            ((0.0, -1.0), (1.0, 0.0)),
        ),
    ):
        u, v = orientation
        if corner_radius:
            k = continuous_corner_params(corner_radius, width, height, smoothing)
            p = k["p"]
            r, a, b, c, d = (k[n] for n in ("radius", "a", "b", "c", "d"))
            beta = radians(45.0 * k["smoothing"])
            theta = radians(k["arc_degrees"])
            handle = (4.0 / 3.0) * tan(theta / 4.0) * r
            corners.append((p, u, v, r, a, b, c, d, beta, theta, handle))
        else:
            corners.append((0.0, u, v, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0))

    def at(start, u, v, along, across):
        return (
            start[0] + u[0] * along + v[0] * across,
            start[1] + u[1] * along + v[1] * across,
        )

    path = skia.Path()
    starts = (
        lambda p: (width - p, 0.0),
        lambda p: (width, height - p),
        lambda p: (p, height),
        lambda p: (0.0, p),
    )
    for index, (data, start_fn) in enumerate(zip(corners, starts)):
        p, u, v, r, a, b, c, d, beta, theta, handle = data
        start = start_fn(p)
        if index == 0:
            path.moveTo(*start)
        else:
            path.lineTo(*start)
        if r == 0.0:
            continue
        first_end = at(start, u, v, a + b + c, d)
        path.cubicTo(
            *at(start, u, v, a, 0.0),
            *at(start, u, v, a + b, 0.0),
            *first_end,
        )
        tangent_start = (cos(beta), sin(beta))
        phi_end = beta + theta
        tangent_end = (cos(phi_end), sin(phi_end))
        arc_end_offset = (
            r * (sin(phi_end) - sin(beta)),
            r * (cos(beta) - cos(phi_end)),
        )
        arc_end = at(first_end, u, v, *arc_end_offset)
        control_1 = at(first_end, u, v, tangent_start[0] * handle, tangent_start[1] * handle)
        control_2 = at(arc_end, u, v, -tangent_end[0] * handle, -tangent_end[1] * handle)
        path.cubicTo(*control_1, *control_2, *arc_end)
        path.cubicTo(
            *at(arc_end, u, v, d, c),
            *at(arc_end, u, v, d, b + c),
            *at(arc_end, u, v, d, a + b + c),
        )
    path.close()
    _PATH_CACHE[key] = path
    if len(_PATH_CACHE) > _MAX_CACHED_PATHS:
        _PATH_CACHE.popitem(last=False)
    copy = skia.Path(path)
    copy.offset(left, top)
    return copy


__all__ = ["continuous_corner_path"]
