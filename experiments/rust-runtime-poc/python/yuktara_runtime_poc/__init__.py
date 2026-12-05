"""Public Python wrapper for the isolated Rust runtime proof of concept."""

from __future__ import annotations

try:
    from ._native import clamp_dimensions as rust_clamp_dimensions
except ImportError as error:  # The extension is optional until explicitly built.
    rust_clamp_dimensions = None
    _NATIVE_IMPORT_ERROR = error
else:
    _NATIVE_IMPORT_ERROR = None


def clamp_dimensions_python(
    widths: list[float], min_width: float, max_width: float
) -> list[float]:
    """Reference implementation with the same validation contract."""
    if not isinstance(widths, list):
        raise TypeError("widths must be a list")
    if not all(isinstance(value, (int, float)) for value in widths):
        raise TypeError("widths must contain only numbers")
    if not all(map(_is_finite, (min_width, max_width, *widths))):
        raise ValueError("all widths and bounds must be finite")
    if min_width < 0 or min_width > max_width:
        raise ValueError("width bounds must satisfy 0 <= minimum <= maximum")
    if any(value < 0 for value in widths):
        raise ValueError("all widths must be non-negative")
    return [min(max(value, min_width), max_width) for value in widths]


def clamp_dimensions_native(
    widths: list[float], min_width: float, max_width: float
) -> list[float]:
    """Call the compiled extension or explain how to build this experiment."""
    if rust_clamp_dimensions is None:
        raise RuntimeError(
            "Rust proof-of-concept extension is not built. "
            "Run 'maturin develop --release' in this directory."
        ) from _NATIVE_IMPORT_ERROR
    return rust_clamp_dimensions(widths, min_width, max_width)


def _is_finite(value: int | float) -> bool:
    import math

    return math.isfinite(value)


__all__ = [
    "clamp_dimensions_native",
    "clamp_dimensions_python",
    "rust_clamp_dimensions",
]
