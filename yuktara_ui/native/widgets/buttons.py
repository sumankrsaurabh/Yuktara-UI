"""Interactive button controls with tokenized variants, sizes, icons, and loading states."""
from __future__ import annotations

from ..composition_local import LocalTheme

from dataclasses import dataclass, field
from typing import Callable
from math import isfinite

from ..design_rules import LayoutRules
from ..design_math import control as design_control, tracking_em
from ..layout import Alignment, Insets, LayoutNode, MainAxisAlignment, Size
from ..theme import NativeTheme
from ..colors import Color, apply_state_layer
from ... import _generated_design_tokens as tokens
from ._base import _text_node
from ._keycodes import _ACTIVATE_KEYS, _unmodified
from ._lucide import lucide_icon_node, lucide_svg


def _rules(theme: NativeTheme) -> LayoutRules:
    return getattr(theme, "rules", LayoutRules())


def _blend_argb(color: int, alpha: float) -> int:
    """Preserve the legacy helper used by the core compatibility module."""
    return (
        int(max(0, min(255, round(((color >> 24) & 0xFF) * alpha)))) << 24
    ) | (color & 0xFFFFFF)


def _attach_button_interactions(
    node: LayoutNode,
    *,
    theme: NativeTheme,
    resting_background: int | None,
    inactive: bool,
    on_key: Callable,
) -> None:
    if inactive:
        node.focus_ring_color = None
        return
    node.focus_ring_color = theme.focus

    def argb_color(value: int) -> Color:
        return Color(
            (value >> 16) & 0xFF,
            (value >> 8) & 0xFF,
            value & 0xFF,
            (value >> 24) & 0xFF,
        )

    if resting_background is not None:
        base = argb_color(resting_background)
        if resting_background == theme.primary:
            content_color = theme.on_primary
        elif resting_background == theme.danger:
            content_color = theme.on_danger
        elif resting_background == theme.secondary_soft:
            content_color = theme.secondary
        else:
            content_color = theme.primary
        content = argb_color(content_color)
        hover_background = apply_state_layer(base, content, "hover").to_argb()
        pressed_background = apply_state_layer(base, content, "pressed").to_argb()
    else:
        hover_background = theme.primary_soft
        pressed_background = theme.secondary_soft
    node.on_key_down = on_key
    node.accessibility_actions = ("activate",)
    node.on_pointer_enter = lambda _event=None: setattr(
        node, "background", hover_background
    )
    node.on_pointer_down = lambda _event=None: setattr(
        node, "background", pressed_background
    )
    node.on_pointer_up = lambda _event=None: setattr(
        node, "background", resting_background
    )
    node.on_pointer_leave = lambda _event=None: setattr(
        node, "background", resting_background
    )


def _paint_icon(
    renderer,
    node: LayoutNode,
    icon: str,
    color: int,
    icon_size: float | None = tokens.TOKEN_ICON_LG,
) -> None:
    bounds = node.bounds
    size = (
        min(bounds.width, bounds.height) * 0.5
        if icon_size is None
        else min(icon_size, bounds.width, bounds.height)
    )
    renderer.draw_svg(
        lucide_svg(icon),
        bounds.x + (bounds.width - size) / 2,
        bounds.y + (bounds.height - size) / 2,
        size,
        size,
        color=color,
    )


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
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    VARIANTS = frozenset({
        "primary", "secondary", "tertiary", "outline", "ghost", "text", "link", "danger"
    })
    SIZES = frozenset({"small", "medium", "large"})

    def __post_init__(self):
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Button label must be a non-empty string")
        if not isinstance(self.variant, str) or self.variant not in self.VARIANTS:
            raise ValueError(f"Unsupported button variant: {self.variant}")
        if not isinstance(self.size, str) or self.size not in self.SIZES:
            raise ValueError(f"Unsupported button size: {self.size}")
        for name in ("icon", "trailing_icon"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"Button {name} must be a non-empty string or None")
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
            "secondary": (t.secondary_soft, t.secondary, None, 0),
            "tertiary": (None, t.primary, None, 0),
            "outline": (t.surface, t.on_surface, t.outline_variant, 1),
            "ghost": (None, t.primary, None, 0),
            "text": (None, t.primary, None, 0),
            "link": (None, t.primary, None, 0),
            "danger": (t.danger, t.on_danger, None, 0),
        }
        bg, fg, border_color, border_width = palette[self.variant]
        if inactive:
            bg = (
                t.disabled_surface
                if self.variant not in {"outline", "ghost", "tertiary", "text", "link"}
                else bg
            )
            fg = t.disabled_text
            if border_color is not None:
                border_color = t.border

        metrics = design_control({"small": 32, "medium": 40, "large": 48}[self.size])
        height = metrics["height"]
        font_size = metrics["font"]
        v_pad = metrics["pad_y"]
        h_pad = metrics["pad_x"]
        control_radius = metrics["radius"]
        icon_gap = metrics["gap"]
        letter_spacing = tracking_em(font_size) * font_size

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
            node = _text_node(
                self.label,
                color=fg,
                size=font_size,
                weight="medium",
                font=t.font,
                letter_spacing=letter_spacing,
                padding=Insets.symmetric(horizontal=h_pad, vertical=v_pad),
                align="center",
                vertical_align="center",
                wrap=False,
                background=bg,
                radius=control_radius,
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
            node.text_line_height = metrics["line"]
            node.min_height = max(metrics["height"], t.minimum_touch_target)
            node.fit_background_to_content = True
            node.background_min_height = height
            if self.full_width:
                node.weight = 1.0
                node.min_width = height
            _attach_button_interactions(
                node,
                theme=t,
                resting_background=bg,
                inactive=inactive,
                on_key=on_key,
            )
            if not inactive:
                return node

        # Composite icon + label button row
        children: list[LayoutNode] = []
        leading_icon = "ellipsis" if self.loading else self.icon
        icon_sizes = {
            "small": r.icon_sm,
            "medium": r.icon_md,
            "large": r.icon_lg,
        }
        if leading_icon:
            children.append(lucide_icon_node(leading_icon, icon_sizes[self.size], fg))
        children.append(
            _text_node(
                self.label,
                color=fg,
                size=font_size,
                weight="medium",
                font=t.font,
                letter_spacing=letter_spacing,
                align="center",
                vertical_align="center",
                wrap=False,
                on_click=None if inactive else activate,
            )
        )
        children[-1].text_line_height = metrics["line"]
        if self.trailing_icon and not self.loading:
            children.append(lucide_icon_node(self.trailing_icon, icon_sizes[self.size], fg))
        btn = LayoutNode.row(
            *children,
            spacing=icon_gap,
            height=height,
            padding=Insets.symmetric(horizontal=h_pad, vertical=v_pad),
            main_align=MainAxisAlignment.CENTER,
            background=bg,
            radius=control_radius,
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
        btn.min_height = metrics["hit"]
        btn.fit_background_to_content = True
        btn.background_min_height = height
        if self.full_width:
            btn.weight = 1.0
            btn.min_width = height
        _attach_button_interactions(
            btn,
            theme=t,
            resting_background=bg,
            inactive=inactive,
            on_key=on_key,
        )
        return btn


@dataclass
class IconButton:
    """Accessible icon-only action with a vector-painted icon."""
    icon: str
    label: str
    on_click: Callable | None = None
    variant: str = "standard"
    disabled: bool = False
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.icon, str) or not self.icon.strip():
            raise ValueError("IconButton icon must be a non-empty string")
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("IconButton accessible name must be a non-empty string")
        if not isinstance(self.variant, str) or self.variant not in {"standard", "filled", "tonal", "outlined"}:
            raise ValueError(f"Unsupported IconButton variant: {self.variant}")
        if not isinstance(self.disabled, bool):
            raise TypeError("IconButton disabled must be a boolean")
        if self.on_click is not None and not callable(self.on_click):
            raise TypeError("IconButton on_click must be callable")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("IconButton theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        theme = self.theme
        size = getattr(theme, "icon_button_size_medium", theme.control_height_medium)
        filled = self.variant == "filled"
        background = theme.primary if filled else (
            theme.primary_soft if self.variant == "tonal" else None
        )
        foreground = theme.on_primary if filled else theme.primary
        border_color = theme.outline_variant if self.variant == "outlined" else None
        border_width = 1 if border_color is not None else 0
        if self.disabled:
            foreground = theme.disabled_text
            if background is not None:
                background = theme.disabled_surface
            if border_color is not None:
                border_color = theme.border
        target_size = max(size, theme.minimum_touch_target)
        node = LayoutNode.box(
            width=target_size,
            height=target_size,
            min_width=target_size,
            min_height=target_size,
            background=background,
            radius=theme.radius_large,
            border_color=border_color,
            border_width=border_width,
            key=self.key,
            on_click=None if self.disabled else self.on_click,
            accessibility_role="button",
            accessibility_label=self.label,
            accessibility_disabled=self.disabled,
        )
        node.focus_ring_color = None if self.disabled else theme.focus
        if not self.disabled:
            def on_key(event) -> bool:
                key = getattr(event, "key", None)
                code = getattr(key, "keycode", key)
                mod = int(getattr(key, "mod", getattr(event, "mod", 0)) or 0)
                if code in _ACTIVATE_KEYS and _unmodified(mod):
                    if self.on_click is not None:
                        self.on_click(event)
                    return True
                return False

            _attach_button_interactions(
                node,
                theme=theme,
                resting_background=background,
                inactive=False,
                on_key=on_key,
            )
        node.intrinsic_size = Size(size, size)
        node.paint_callback = lambda renderer, target: _paint_icon(
            renderer, target, self.icon, foreground, None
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
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    SIZES = {"small": 48, "regular": 56, "large": 96}

    def __post_init__(self):
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("FloatingActionButton label must be a non-empty string")
        if not isinstance(self.size, str) or self.size not in self.SIZES:
            raise ValueError(f"Unsupported FloatingActionButton size: {self.size}")
        if not isinstance(self.icon, str) or not self.icon.strip():
            raise ValueError("FloatingActionButton icon must be a non-empty string")
        if not isinstance(self.extended, bool) or not isinstance(self.disabled, bool):
            raise TypeError("FloatingActionButton extended and disabled must be booleans")
        if self.on_click is not None and not callable(self.on_click):
            raise TypeError("FloatingActionButton on_click must be callable")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("FloatingActionButton theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        theme = self.theme
        rules = _rules(theme)
        dimension = self.SIZES[self.size]
        icon_sizes = {
            "small": rules.icon_lg,
            "regular": rules.icon_lg,
            "large": rules.icon_xl,
        }
        icon_size = icon_sizes[self.size]
        foreground = theme.disabled_text if self.disabled else theme.on_primary
        if self.extended:
            label = _text_node(
                self.label,
                color=foreground,
                size=theme.type_label_large,
                weight="medium",
                font=theme.font,
                letter_spacing=tracking_em(theme.type_label_large) * theme.type_label_large,
                align="start",
                vertical_align="center",
                wrap=False,
            )
            icon = lucide_icon_node(self.icon, icon_size, foreground)
            node = LayoutNode.row(
                icon,
                label,
                spacing=theme.space_2,
                height=dimension,
                min_height=dimension,
                padding=Insets.symmetric(horizontal=theme.space_4),
                main_align=MainAxisAlignment.CENTER,
                cross_align=Alignment.CENTER,
                background=theme.disabled_surface if self.disabled else theme.primary,
                radius=theme.radius_pill,
                key=self.key,
                on_click=None if self.disabled else self.on_click,
                accessibility_role="button",
                accessibility_label=self.label,
                accessibility_disabled=self.disabled,
            )
            return node

        node = LayoutNode(
            "box",
            width=dimension,
            height=dimension,
            min_width=dimension,
            min_height=dimension,
            intrinsic_size=Size(dimension, dimension),
            background=theme.disabled_surface if self.disabled else theme.primary,
            radius=theme.radius_pill,
            key=self.key,
            on_click=None if self.disabled else self.on_click,
            accessibility_role="button",
            accessibility_label=self.label,
            accessibility_disabled=self.disabled,
        )
        node.paint_callback = lambda renderer, target: _paint_icon(
            renderer, target, self.icon, foreground, icon_size
        )
        return node