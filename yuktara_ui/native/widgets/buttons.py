"""Interactive button controls with tokenized variants, sizes, icons, and loading states."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable
from math import isfinite

from ..design_rules import LayoutRules
from ..layout import Alignment, Insets, LayoutNode, Size
from ..theme import NativeTheme
from ._base import _text_node
from ._keycodes import _ACTIVATE_KEYS, _unmodified


def _rules(theme: NativeTheme) -> LayoutRules:
    return getattr(theme, "rules", LayoutRules())


def _blend_argb(color: int, alpha: float) -> int:
    return (int(max(0, min(255, round(((color >> 24) & 0xFF) * alpha)))) << 24) | (color & 0xFFFFFF)


def _paint_icon(renderer, node: LayoutNode, icon: str, color: int) -> None:
    module = renderer._module()
    paint = module.Paint(Color=color, AntiAlias=True, StrokeWidth=2.0)
    paint.setStyle(module.Paint.kStroke_Style)
    canvas = renderer.canvas
    bounds = node.bounds
    cx, cy = bounds.x + bounds.width / 2, bounds.y + bounds.height / 2
    radius = min(bounds.width, bounds.height) * 0.22
    normalized = icon.lower()
    if normalized in {"add", "plus", "+"}:
        canvas.drawLine(cx - radius, cy, cx + radius, cy, paint)
        canvas.drawLine(cx, cy - radius, cx, cy + radius, paint)
    elif normalized in {"menu", "hamburger"}:
        for offset in (-radius, 0, radius):
            canvas.drawLine(cx - radius, cy + offset, cx + radius, cy + offset, paint)
    elif icon in {"←", "back", "arrow_back"}:
        path = module.Path()
        path.moveTo(cx + radius, cy - radius)
        path.lineTo(cx - radius, cy)
        path.lineTo(cx + radius, cy + radius)
        canvas.drawPath(path, paint)
    elif normalized in {"search", "magnify"}:
        canvas.drawCircle(cx - radius * 0.2, cy - radius * 0.2, radius * 0.7, paint)
        canvas.drawLine(cx + radius * 0.3, cy + radius * 0.3, cx + radius, cy + radius, paint)
    else:
        canvas.drawCircle(cx, cy, radius, paint)


@dataclass
class Button:
    """Native push button adhering to theme tokens and ergonomic hit-target rules."""
    label: str
    on_click: Callable | None = None
    variant: str = "primary"  # "primary" | "secondary" | "outline" | "ghost" | "danger"
    size: str = "medium"      # "small" | "medium" | "large"
    icon: str | None = None
    trailing_icon: str | None = None
    disabled: bool = False
    loading: bool = False
    full_width: bool = False
    accessibility_hint: str | None = None
    theme: NativeTheme = field(default_factory=NativeTheme)
    key: str | None = None

    VARIANTS = frozenset({"primary", "secondary", "outline", "ghost", "danger"})
    SIZES = frozenset({"small", "medium", "large"})

    def __post_init__(self):
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Button label must be a non-empty string")
        if self.variant not in self.VARIANTS:
            raise ValueError(f"Unsupported button variant: {self.variant}")
        if self.size not in self.SIZES:
            raise ValueError(f"Unsupported button size: {self.size}")
        if self.on_click is not None and not callable(self.on_click):
            raise TypeError("Button on_click must be callable")
        if any(not isinstance(flag, bool) for flag in (self.disabled, self.loading, self.full_width)):
            raise TypeError("Button disabled, loading and full_width must be booleans")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        t = self.theme
        r = _rules(t)
        inactive = self.disabled or self.loading

        palette = {
            "primary": (t.primary, t.on_primary, None, 0),
            "secondary": (t.primary_soft, t.primary, None, 0),
            "outline": (t.surface, t.on_surface, t.outline_variant, 1),
            "ghost": (None, t.primary, None, 0),
            "danger": (t.danger, getattr(t, "on_danger", 0xFFFFFFFF), None, 0),
        }
        bg, fg, border_color, border_width = palette[self.variant]
        if inactive:
            bg = t.disabled_surface if self.variant not in {"outline", "ghost"} else bg
            fg = t.disabled_text
            if border_color is not None:
                border_color = t.border

        font_sizes = {
            "small": t.type_label_medium,
            "medium": t.type_label_large,
            "large": t.type_title_medium,
        }
        horizontal_pads = {
            "small": r.space(3),
            "medium": r.space(4),
            "large": r.space(6),
        }
        height = r.control_height(self.size)
        font_size = font_sizes[self.size]
        h_pad = horizontal_pads[self.size]

        def activate(event=None) -> None:
            if not inactive and self.on_click is not None:
                self.on_click(event)

        def on_key(event) -> bool:
            if inactive:
                return False
            key = getattr(event, "key", None)
            code = getattr(key, "keycode", key)
            mod = int(getattr(key, "mod", getattr(event, "mod", 0)) or 0)
            if code in _ACTIVATE_KEYS and _unmodified(mod):
                activate(event)
                return True
            return False

        # Fast path: single text node when no icons are attached
        if self.icon is None and self.trailing_icon is None and not self.loading:
            v_pad = max(0.0, (height - font_size * 1.35) / 2.0)
            node = _text_node(
                self.label,
                color=fg,
                size=font_size,
                weight="semibold",
                font=t.font,
                padding=Insets.symmetric(horizontal=h_pad, vertical=v_pad),
                align="center",
                wrap=False,
                background=bg,
                radius=t.radius_medium,
                border_color=border_color,
                border_width=border_width,
                height=height,
                role="button",
                label=self.label,
                disabled=inactive,
                hint=self.accessibility_hint,
                key=self.key,
                on_click=None if inactive else activate,
            )
            if self.full_width:
                node.weight = 1.0
            if not inactive:
                node.on_key_down = on_key
                node.min_height = max(height, t.control_height_medium)
                node.min_width = height if self.full_width else node.min_width
                node.accessibility_actions = ("activate",)
                node.on_pointer_enter = lambda _event=None: setattr(node, "background", _blend_argb(bg, 0.92) if bg is not None else bg)
                node.on_pointer_down = lambda _event=None: setattr(node, "background", _blend_argb(bg, 0.82) if bg is not None else bg)
                node.on_pointer_up = lambda _event=None: setattr(node, "background", bg)
                node.on_pointer_leave = lambda _event=None: setattr(node, "background", bg)
                node.on_focus = lambda _event=None: (setattr(node, "border_color", t.focus), setattr(node, "border_width", 2))
                node.on_blur = lambda _event=None: (setattr(node, "border_color", None), setattr(node, "border_width", 0))
                node.accessibility_actions = ("activate",)
                return node

        # Composite icon + label button row
        children: list[LayoutNode] = []
        leading_glyph = "…" if self.loading else self.icon
        if leading_glyph:
            children.append(
                _text_node(
                    leading_glyph,
                    color=fg,
                    size=font_size,
                    weight="semibold",
                    font=t.font,
                    wrap=False,
                    on_click=None if inactive else activate,
                )
            )
        children.append(
            _text_node(
                self.label,
                color=fg,
                size=font_size,
                weight="semibold",
                font=t.font,
                wrap=False,
                on_click=None if inactive else activate,
            )
        )
        if self.trailing_icon and not self.loading:
            children.append(
                _text_node(
                    self.trailing_icon,
                    color=fg,
                    size=font_size,
                    weight="semibold",
                    font=t.font,
                    wrap=False,
                    on_click=None if inactive else activate,
                )
            )
        btn = LayoutNode.row(
            *children,
            spacing=r.space(2),
            height=height,
            padding=Insets.symmetric(horizontal=h_pad, vertical=r.space(1)),
            background=bg,
            radius=t.radius_medium,
            border_color=border_color,
            border_width=border_width,
            cross_align=Alignment.CENTER,
            key=self.key,
            accessibility_role="button",
            accessibility_label=self.label,
            accessibility_disabled=inactive,
            accessibility_hint=self.accessibility_hint,
            on_click=None if inactive else activate,
        )
        if self.full_width:
            btn.weight = 1.0
        if not inactive:
            btn.on_key_down = on_key
        return btn


@dataclass
class IconButton:
    """Accessible icon-only action with a vector-painted icon."""
    icon: str
    label: str
    on_click: Callable | None = None
    variant: str = "standard"
    disabled: bool = False
    theme: NativeTheme = field(default_factory=NativeTheme)
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.icon, str) or not self.icon:
            raise ValueError("IconButton icon must be a non-empty string")
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("IconButton accessible name must be a non-empty string")
        if self.variant not in {"standard", "filled", "tonal", "outlined"}:
            raise ValueError(f"Unsupported IconButton variant: {self.variant}")
        if not isinstance(self.disabled, bool):
            raise TypeError("IconButton disabled must be a boolean")
        if self.on_click is not None and not callable(self.on_click):
            raise TypeError("IconButton on_click must be callable")

    def build(self) -> LayoutNode:
        theme = self.theme
        size = getattr(theme, "icon_button_size_medium", theme.control_height_medium)
        filled = self.variant == "filled"
        background = theme.primary if filled else (
            theme.primary_soft if self.variant == "tonal" else None
        )
        foreground = theme.on_primary if filled else theme.primary
        if self.disabled:
            foreground = theme.disabled_text
            if background is not None:
                background = theme.disabled_surface
        node = LayoutNode.box(
            width=size,
            height=size,
            min_width=size,
            min_height=size,
            background=background,
            radius=theme.radius_pill,
            key=self.key,
            on_click=None if self.disabled else self.on_click,
            accessibility_role="button",
            accessibility_label=self.label,
            accessibility_disabled=self.disabled,
        )
        node.intrinsic_size = Size(size, size)
        node.paint_callback = lambda renderer, target: _paint_icon(
            renderer, target, self.icon, foreground
        )
        return node


@dataclass
class FloatingActionButton:
    """Prominent circular or extended action button."""
    label: str
    icon: str = "add"
    on_click: Callable | None = None
    size: str = "regular"
    extended: bool = False
    disabled: bool = False
    theme: NativeTheme = field(default_factory=NativeTheme)
    key: str | None = None

    SIZES = {"small": 48, "regular": 56, "large": 96}

    def __post_init__(self):
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("FloatingActionButton label must be a non-empty string")
        if self.size not in self.SIZES:
            raise ValueError(f"Unsupported FloatingActionButton size: {self.size}")
        if not isinstance(self.extended, bool) or not isinstance(self.disabled, bool):
            raise TypeError("FloatingActionButton extended and disabled must be booleans")
        if self.on_click is not None and not callable(self.on_click):
            raise TypeError("FloatingActionButton on_click must be callable")

    def build(self) -> LayoutNode:
        theme = self.theme
        dimension = self.SIZES[self.size]
        padding = Insets(top=12, right=20, bottom=12, left=24) if self.extended else Insets()
        node = LayoutNode(
            "text" if self.extended else "box",
            text=self.label if self.extended else None,
            text_color=theme.on_primary,
            font_size=theme.type_label_large,
            text_align="start",
            text_wrap=False,
            width=None if self.extended else dimension,
            height=None if self.extended else dimension,
            min_width=None if self.extended else dimension,
            min_height=dimension,
            intrinsic_size=Size(dimension, dimension),
            padding=padding,
            background=theme.disabled_surface if self.disabled else theme.primary,
            radius=theme.radius_pill,
            key=self.key,
            on_click=None if self.disabled else self.on_click,
            accessibility_role="button",
            accessibility_label=self.label,
            accessibility_disabled=self.disabled,
        )
        foreground = theme.disabled_text if self.disabled else theme.on_primary
        node.paint_callback = lambda renderer, target: _paint_icon(
            renderer, target, self.icon, foreground
        )
        return node