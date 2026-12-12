"""Crisp, cached vector icon nodes with optically centered artwork."""
from __future__ import annotations

from functools import lru_cache
from importlib.resources import files
import re

from layout import LayoutNode, Size

_ALIASES = {"add": "plus", "home": "house", "gear": "settings", "close": "x"}
_SUPPORTED = frozenset({
    "activity", "arrow-left", "bell", "calendar-days", "check", "chevron-down",
    "chevron-left", "chevron-right", "chevron-up", "circle", "circle-check",
    "circle-x", "ellipsis", "file-text", "folder", "house", "info", "layout-grid",
    "eye", "eye-off", "menu", "minus", "plus", "refresh-cw", "save", "search", "settings", "trash",
    "triangle-alert", "x",
})


def canonical_icon_name(name: str) -> str:
    if not isinstance(name, str) or not name.strip():
        raise ValueError("icon name must be a non-empty string")
    canonical = _ALIASES.get(name.strip().lower(), name.strip().lower())
    if canonical not in _SUPPORTED:
        raise ValueError(f"unsupported icon name: {name!r}")
    return canonical


@lru_cache(maxsize=64)
def lucide_svg(name: str) -> str:
    canonical = canonical_icon_name(name)
    return files("assets").joinpath("icons", "lucide", f"{canonical}.svg").read_text(encoding="utf-8")


def paint_lucide_icon(renderer, name: str, bounds, color: int, size: float | None = None) -> None:
    svg = lucide_svg(name)
    requested = min(bounds.width, bounds.height) if size is None else size
    # Lucide assets use a 24-unit viewBox. Centering the coordinate frame keeps
    # consistent optical sizing while Skia preserves vector resolution.
    rect_size = min(requested, bounds.width, bounds.height)
    x = bounds.x + (bounds.width - rect_size) / 2
    y = bounds.y + (bounds.height - rect_size) / 2
    scale = getattr(getattr(renderer, "size", None), "content_scale", 1.0)
    try:
        scale = max(1.0, float(scale))
    except (TypeError, ValueError):
        scale = 1.0
    x = round(x * scale * 2) / (scale * 2)
    y = round(y * scale * 2) / (scale * 2)
    renderer.draw_svg(svg, x, y, rect_size, rect_size, color=color)


def lucide_icon_node(name: str, size: float, color: int) -> LayoutNode:
    canonical = canonical_icon_name(name)
    node = LayoutNode.box(width=size, height=size, intrinsic_size=Size(size, size))
    node.paint_callback = lambda renderer, target: paint_lucide_icon(
        renderer, canonical, target.bounds, target.text_color, size
    )
    node.text_color = color
    return node


__all__ = ["canonical_icon_name", "lucide_icon_node", "lucide_svg", "paint_lucide_icon"]
