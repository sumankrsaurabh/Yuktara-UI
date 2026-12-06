"""Font-backed icon primitives, including Google Material Symbols compatibility."""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from ..core.typography import FontConfig
from ..layout import LayoutNode, Size
from ._base import _node


# Material Symbols share the historic Material Icons codepoints for these
# commonly used names. The map is intentionally explicit: unknown names fail
# rather than silently rendering a missing-glyph box.
_MATERIAL_CODEPOINTS = {
    "home": 0xE88A,
    "search": 0xE8B6,
    "settings": 0xE8B8,
    "menu": 0xE5D2,
    "close": 0xE5CD,
    "check": 0xE5CA,
    "add": 0xE145,
    "remove": 0xE15B,
    "delete": 0xE872,
    "edit": 0xE3C9,
    "favorite": 0xE87E,
    "star": 0xE838,
    "account_circle": 0xE853,
    "person": 0xE7FD,
    "notifications": 0xE7F4,
    "calendar_today": 0xE935,
    "schedule": 0xE8B5,
    "arrow_back": 0xE5C4,
    "arrow_forward": 0xE5C8,
    "chevron_left": 0xE5CB,
    "chevron_right": 0xE5CC,
    "expand_more": 0xE5CF,
    "expand_less": 0xE5CE,
    "more_vert": 0xE5D4,
    "more_horiz": 0xE5D3,
    "info": 0xE88E,
    "warning": 0xE002,
    "error": 0xE000,
    "help": 0xE887,
    "visibility": 0xE8F4,
    "visibility_off": 0xE8F5,
    "download": 0xE2C4,
    "upload": 0xE2C6,
    "share": 0xE80D,
    "copy": 0xE14D,
    "folder": 0xE2C7,
    "description": 0xE873,
    "image": 0xE3F4,
    "language": 0xE894,
    "lock": 0xE897,
    "lock_open": 0xE898,
    "mail": 0xE0BE,
    "send": 0xE163,
    "refresh": 0xE5D5,
    "tune": 0xE8B8,
    "filter_list": 0xE152,
    "grid_view": 0xE9B0,
    "view_list": 0xE8EF,
    "dashboard": 0xF1B2,
    "favorite_border": 0xE87E,
    "shopping_cart": 0xE8CC,
    "payments": 0xEF63,
    "logout": 0xE9BA,
}


def _positive_size(value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError("Icon size must be a finite positive number")
    result = float(value)
    if not isfinite(result) or result <= 0:
        raise ValueError("Icon size must be a finite positive number")
    return result


@dataclass
class FontIcon:
    """Render one glyph from an installed or application-supplied icon font.

    The font is resolved locally by Skia. No browser, SVG conversion or network
    access is involved. Supply font_path when the family is not installed on
    the host machine.
    """

    glyph: str
    font_family: str
    size: float = 24.0
    color: int = 0xFF202124
    font_path: str | None = None
    weight: str = "normal"
    label: str | None = None
    key: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.glyph, str) or len(self.glyph) != 1:
            raise ValueError("FontIcon glyph must be exactly one Unicode character")
        if not isinstance(self.font_family, str) or not self.font_family.strip():
            raise ValueError("FontIcon font_family must be a non-empty string")
        _positive_size(self.size)
        if isinstance(self.color, bool) or not isinstance(self.color, int):
            raise TypeError("FontIcon color must be an ARGB integer")
        if self.font_path is not None and (
            not isinstance(self.font_path, str) or not self.font_path.strip()
        ):
            raise ValueError("font_path must be a non-empty path or None")
        if self.weight not in {"normal", "medium", "semibold", "bold"}:
            raise ValueError("weight must be normal, medium, semibold or bold")
        if self.label is not None and (
            not isinstance(self.label, str) or not self.label.strip()
        ):
            raise ValueError("label must be a non-empty string or None")

    def build(self) -> LayoutNode:
        size = _positive_size(self.size)
        config = FontConfig(
            family=self.font_family,
            size=size,
            weight=self.weight,
            font_path=self.font_path,
        )
        node = LayoutNode.box(
            width=size,
            height=size,
            intrinsic_size=Size(size, size),
            key=self.key,
        )
        if self.label is None:
            node.accessibility_hidden = True
        else:
            node.accessibility_role = "image"
            node.accessibility_label = self.label

        def paint(renderer, target: LayoutNode) -> None:
            # Material-style icon fonts use a square em. This baseline centres
            # the glyph optically while preserving the component's exact box.
            baseline = target.bounds.y + target.bounds.height * 0.82
            renderer.draw_text(
                self.glyph,
                target.bounds.x + target.bounds.width * 0.12,
                baseline,
                color=self.color,
                font=config,
            )

        node.paint_callback = paint
        return node


@dataclass
class MaterialIcon:
    """Google Material Symbols glyph rendered from a local font installation.

    Install a Material Symbols font or pass its local file path. The default
    family is the Outlined style; Rounded and Sharp families are selectable.
    """

    name: str
    size: float = 24.0
    color: int = 0xFF202124
    style: str = "outlined"
    font_path: str | None = None
    weight: str = "normal"
    label: str | None = None
    key: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or self.name not in _MATERIAL_CODEPOINTS:
            raise ValueError(
                f"Unsupported Material icon name: {self.name!r}. "
                "Use a supported snake_case Material icon name."
            )
        if self.style not in {"outlined", "rounded", "sharp"}:
            raise ValueError("MaterialIcon style must be outlined, rounded or sharp")
        _positive_size(self.size)

    def build(self) -> LayoutNode:
        family = {
            "outlined": "Material Symbols Outlined",
            "rounded": "Material Symbols Rounded",
            "sharp": "Material Symbols Sharp",
        }[self.style]
        return FontIcon(
            glyph=chr(_MATERIAL_CODEPOINTS[self.name]),
            font_family=family,
            size=self.size,
            color=self.color,
            font_path=self.font_path,
            weight=self.weight,
            label=self.label or self.name.replace("_", " ").title(),
            key=self.key,
        ).build()


__all__ = ["FontIcon", "MaterialIcon"]
