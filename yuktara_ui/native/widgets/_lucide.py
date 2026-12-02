"""Lucide icon aliases and embedded asset loading."""
from __future__ import annotations

from functools import lru_cache
from importlib.resources import files

from ..layout import LayoutNode, Size


_ALIASES = {
    "+": "plus",
    "＋": "plus",
    "add": "plus",
    "subtract": "minus",
    "back": "arrow-left",
    "arrow_back": "arrow-left",
    "←": "arrow-left",
    "‹": "chevron-left",
    "›": "chevron-right",
    "▾": "chevron-down",
    "▸": "chevron-right",
    "▴": "chevron-up",
    "⌂": "house",
    "home": "house",
    "house": "house",
    "⚙": "settings",
    "gear": "settings",
    "hamburger": "menu",
    "magnify": "search",
    "notifications": "bell",
    "calendar": "calendar-days",
    "close": "x",
    "cancel": "x",
    "danger": "circle-x",
    "error": "circle-x",
    "information": "info",
    "success": "circle-check",
    "warning": "triangle-alert",
    "alert": "triangle-alert",
    "✓": "check",
    "✔": "check",
    "…": "ellipsis",
    "grid": "layout-grid",
    "▦": "layout-grid",
    "refresh": "refresh-cw",
    "remove": "trash",
}
_SUPPORTED = frozenset({
    "activity", "arrow-left", "bell", "calendar-days", "check",
    "circle-check", "circle-x", "info", "triangle-alert",
    "chevron-down", "chevron-left", "chevron-right", "chevron-up",
    "circle", "ellipsis", "file-text",
    "folder", "house", "layout-grid", "menu", "minus", "plus", "refresh-cw",
    "save", "search", "settings", "trash", "x",
})


def canonical_icon_name(name: str) -> str:
    if not isinstance(name, str) or not name:
        raise ValueError("Icon name must be a non-empty string")
    normalized = name.strip().lower()
    canonical = _ALIASES.get(name, _ALIASES.get(normalized, normalized))
    if canonical not in _SUPPORTED:
        raise ValueError(f"Unsupported icon name: {name!r}")
    return canonical


@lru_cache(maxsize=32)
def lucide_svg(name: str) -> str:
    canonical = canonical_icon_name(name)
    return (
        files("yuktara_ui.native")
        .joinpath("assets", "icons", "lucide", f"{canonical}.svg")
        .read_text(encoding="utf-8")
    )


def lucide_icon_node(name: str, size: float, color: int) -> LayoutNode:
    """Create a vector-painted retained node for an embedded Lucide icon."""
    canonical = canonical_icon_name(name)
    node = LayoutNode.box(
        width=size,
        height=size,
        intrinsic_size=Size(size, size),
    )
    node.text_color = color

    def paint(renderer, target: LayoutNode) -> None:
        renderer.draw_svg(
            lucide_svg(canonical),
            target.bounds.x,
            target.bounds.y,
            target.bounds.width,
            target.bounds.height,
            color=target.text_color,
        )

    node.paint_callback = paint
    return node
