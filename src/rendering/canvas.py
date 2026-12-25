"""CSS color conversion helpers for packed 32-bit unsigned ARGB integers."""
from __future__ import annotations


def css_color(argb: int) -> str:
    """Convert a packed 32-bit unsigned ARGB int to a CSS ``#rrggbbaa`` string."""
    if type(argb) is not int or not 0 <= argb <= 0xFFFFFFFF:
        raise ValueError(
            f"argb must be a packed 32-bit unsigned ARGB int, got {argb!r}"
        )
    return f"#{argb & 0xFFFFFF:06x}{(argb >> 24) & 0xFF:02x}"


__all__ = ["css_color"]