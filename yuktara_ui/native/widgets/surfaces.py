"""Surface-based containers: Surface, Card, AppBar and ListTile."""
from __future__ import annotations

from ..composition_local import LocalTheme

from dataclasses import dataclass, field
from math import isfinite
from typing import Callable, Sequence

from ..design_rules import LayoutRules, nested_radius
from ..layout import Alignment, Insets, LayoutNode
from ..theme import NativeTheme
from ._base import _insets, _node, _text_node
from ._keycodes import _ACTIVATE_KEYS, _unmodified


def _rules(theme: NativeTheme) -> LayoutRules:
    return getattr(theme, "rules", LayoutRules())


def _nonnegative_number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite non-negative number")
    result = float(value)
    if not isfinite(result) or result < 0.0:
        raise ValueError(f"{name} must be a finite non-negative number")
    return result


def _paint_liquid_highlight(renderer, node: LayoutNode, theme: NativeTheme) -> None:
    bounds = node.bounds
    inset = max(2.0, node.radius * 0.12)
    width = max(0.0, bounds.width - inset * 2)
    height = max(0.0, bounds.height - inset * 2)
    if width < 24 or height < 12:
        return

    def tinted(color: int, alpha: int) -> int:
        return (alpha << 24) | (color & 0xFFFFFF)

    gradient = getattr(renderer, "draw_linear_gradient_rect", None)
    if callable(gradient):
        gradient(
            bounds.x + inset, bounds.y + inset, width, height,
            (
                tinted(theme.liquid_cyan, 0x12),
                tinted(theme.liquid_blue, 0x08),
                tinted(theme.liquid_violet, 0x12),
            ),
            radius=max(0.0, node.radius - inset),
            vertical=True,
        )
        gradient(
            bounds.x + inset * 2, bounds.y + inset,
            max(0.0, width - inset * 4), min(2.0, height / 8),
            (
                tinted(theme.liquid_cyan, 0x88),
                tinted(theme.liquid_blue, 0x38),
                tinted(theme.liquid_violet, 0x05),
            ),
            radius=1.0,
        )


@dataclass
class Surface:
    """A semantic themed surface, including Yuktara's liquid-glass finish."""
    children: Sequence[object] = ()
    variant: str = "base"
    padding: float | Insets | None = None
    spacing: float | None = None
    radius: float | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    VARIANTS = frozenset({
        "lowest", "low", "base", "high", "highest", "outlined", "glass", "liquid",
    })

    def __post_init__(self):
        if self.variant not in self.VARIANTS:
            raise ValueError(f"Unsupported surface variant: {self.variant}")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        r = _rules(self.theme)
        if isinstance(self.children, (str, bytes)):
            raise TypeError("Surface children must be a sequence of widgets or LayoutNodes")
        object.__setattr__(self, "children", tuple(self.children))
        resolved_pad = r.space(4) if self.padding is None else self.padding
        resolved_spacing = r.space(2) if self.spacing is None else self.spacing
        object.__setattr__(self, "padding", _insets(resolved_pad, "Surface padding"))
        object.__setattr__(self, "spacing", _nonnegative_number(resolved_spacing, "Surface spacing"))
        if self.radius is not None:
            object.__setattr__(self, "radius", _nonnegative_number(self.radius, "Surface radius"))

    def build(self) -> LayoutNode:
        t = self.theme
        backgrounds = {
            "lowest": t.surface_container_lowest,
            "low": t.surface_container_low,
            "base": t.surface_container,
            "high": t.surface_container_high,
            "highest": t.surface_container_highest,
            "outlined": t.surface,
            "glass": t.glass_surface,
            "liquid": t.liquid_surface,
        }
        outlined = self.variant == "outlined"
        glass = self.variant in {"glass", "liquid"}
        node = LayoutNode.column(
            *[_node(child) for child in self.children],
            spacing=self.spacing,
            padding=self.padding,
            background=backgrounds[self.variant],
            radius=(
                self.radius if self.radius is not None else nested_radius(
                    t.radius_2xl if glass else t.radius_small,
                    min(
                        self.padding.top,
                        self.padding.right,
                        self.padding.bottom,
                        self.padding.left,
                    ),
                )
            ),
            border_color=(
                t.liquid_edge if self.variant == "liquid" else
                t.glass_border if glass else
                t.outline_variant if outlined else None
            ),
            border_width=1.5 if glass else 1 if outlined else 0,
            cross_align=Alignment.STRETCH,
            key=self.key,
            accessibility_role="group",
        )
        if glass:
            node.backdrop_blur = 12.0 if self.variant == "glass" else 22.0
        if self.variant == "liquid":
            node.paint_callback = lambda renderer, painted_node: _paint_liquid_highlight(
                renderer, painted_node, t
            )
        return node


@dataclass
class ListTile:
    """Single-row list item with leading, title, subtitle and trailing content."""
    title: str
    subtitle: str | None = None
    leading: object | None = None
    trailing: object | None = None
    selected: bool = False
    disabled: bool = False
    dense: bool = False
    on_click: Callable | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None
    show_divider: bool = False

    def __post_init__(self):
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("ListTile title must be a non-empty string")
        if self.subtitle is not None and not isinstance(self.subtitle, str):
            raise TypeError("ListTile subtitle must be a string or None")
        if any(not isinstance(value, bool) for value in (self.selected, self.disabled, self.dense)):
            raise TypeError("selected, disabled and dense must be booleans")
        if not isinstance(self.show_divider, bool):
            raise TypeError("ListTile show_divider must be a boolean")
        if self.on_click is not None and not callable(self.on_click):
            raise TypeError("on_click must be callable")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        t = self.theme
        r = _rules(t)
        title = _text_node(
            self.title,
            color=t.disabled_text if self.disabled else (t.primary if self.selected else t.on_surface),
            size=t.type_body_medium if self.dense else t.type_body_large,
            weight="semibold" if self.selected else "medium",
            font=t.font,
            role="text",
            label=self.title,
        )
        text_children = [title]
        if self.subtitle is not None:
            subtitle = _text_node(
                self.subtitle,
                color=t.disabled_text if self.disabled else t.muted,
                size=t.type_label_large if self.dense else t.type_body_medium,
                font=t.font,
                role="text",
                label=self.subtitle,
            )
            text_children.append(subtitle)
        text_block = LayoutNode.column(
            *text_children,
            spacing=r.space(1),
            cross_align=Alignment.START,
        )
        text_block.weight = 1.0

        children = []
        if self.leading is not None:
            children.append(_node(self.leading))
        children.append(text_block)
        if self.trailing is not None:
            children.append(_node(self.trailing))

        clickable = self.on_click is not None and not self.disabled
        background = (
            t.disabled_surface if self.disabled else
            (t.primary_soft if self.selected else t.surface)
        )
        tile_row = LayoutNode.row(
            *children,
            spacing=r.space(3),
            padding=Insets.symmetric(
                horizontal=r.space(4),
                vertical=r.space(1) if self.dense else r.space(2),
            ),
            background=background,
            radius=t.radius_extra_small,
            cross_align=Alignment.CENTER,
            key=self.key,
            accessibility_role="button" if self.on_click is not None else "listitem",
            accessibility_label=self.title,
            accessibility_value=self.subtitle,
            accessibility_selected=self.selected,
            accessibility_disabled=self.disabled,
            accessibility_actions=("activate",) if clickable else (),
        )
        tile_height = (
            (64 if self.subtitle is not None else 48)
            if self.dense
            else (72 if self.subtitle is not None else 56)
        )
        tile_row.min_height = max(t.minimum_touch_target, tile_height)
        tile_row.focus_ring_color = t.focus
        if self.show_divider:
            def paint_divider(renderer, node: LayoutNode) -> None:
                draw_rect = getattr(renderer, "draw_rect", None)
                if callable(draw_rect):
                    inset = r.space(4)
                    draw_rect(
                        node.bounds.x + inset,
                        node.bounds.bottom - 1,
                        max(0.0, node.bounds.width - inset * 2),
                        1,
                        t.outline_variant,
                    )

            tile_row.paint_callback = paint_divider
        if clickable:
            last_event = {"ref": None}

            def activate(event=None) -> None:
                if event is not None and last_event["ref"] is event:
                    return
                last_event["ref"] = event
                self.on_click(event)

            def attach(node: LayoutNode) -> None:
                if (
                    node is not tile_row
                    and node.on_click is None
                    and node.on_pointer_up is None
                    and node.on_key_down is None
                ):
                    node.on_pointer_up = activate
                if node.on_pointer_enter is None:
                    node.on_pointer_enter = lambda _event=None: setattr(
                        tile_row, "background", t.primary_soft
                    )
                if node.on_pointer_down is None:
                    node.on_pointer_down = lambda _event=None: setattr(
                        tile_row, "background", t.secondary_soft
                    )
                if node.on_pointer_leave is None:
                    node.on_pointer_leave = lambda _event=None: setattr(
                        tile_row, "background", background
                    )
                for child in node.children:
                    attach(child)

            attach(tile_row)
            tile_row.on_click = activate
            tile_row.on_pointer_enter = lambda _event=None: setattr(
                tile_row, "background", t.primary_soft
            )
            tile_row.on_pointer_down = lambda _event=None: setattr(
                tile_row, "background", t.secondary_soft
            )
            tile_row.on_pointer_up = lambda _event=None: setattr(
                tile_row, "background", background
            )
            tile_row.on_pointer_leave = lambda _event=None: setattr(
                tile_row, "background", background
            )

            def on_key(event) -> bool:
                key = getattr(event, "key", None)
                code = getattr(key, "keycode", key)
                mod = int(getattr(key, "mod", getattr(event, "mod", 0)) or 0)
                if code in _ACTIVATE_KEYS and _unmodified(mod):
                    activate(event)
                    return True
                return False

            tile_row.on_key_down = on_key
        return tile_row


@dataclass
class AppBar:
    """A shared application toolbar with optional leading and trailing actions."""
    title: str
    subtitle: str | None = None
    leading: object | None = None
    actions: Sequence[object] = ()
    variant: str = "surface"
    size: str = "regular"
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    VARIANTS = frozenset({"surface", "flat", "outlined"})
    SIZES = frozenset({"compact", "regular", "prominent"})

    def __post_init__(self):
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("AppBar title must be a non-empty string")
        if self.subtitle is not None and not isinstance(self.subtitle, str):
            raise TypeError("AppBar subtitle must be a string or None")
        if self.variant not in self.VARIANTS:
            raise ValueError(f"Unsupported AppBar variant: {self.variant}")
        if self.size not in self.SIZES:
            raise ValueError(f"Unsupported AppBar size: {self.size}")
        if isinstance(self.actions, (str, bytes)):
            raise TypeError("AppBar actions must be a sequence of widgets")
        normalized_actions = tuple(self.actions)
        if any(action is None for action in normalized_actions):
            raise ValueError("AppBar actions cannot contain None")
        object.__setattr__(self, "actions", normalized_actions)
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        t = self.theme
        r = _rules(t)
        heights = {
            "compact": r.appbar_height_compact,
            "regular": r.appbar_height_regular,
            "prominent": r.appbar_height_prominent,
        }
        title_sizes = {
            "compact": t.type_title_medium,
            "regular": t.type_title_large,
            "prominent": t.type_headline_medium,
        }
        background = {
            "surface": t.surface_container_low,
            "flat": t.background,
            "outlined": t.surface,
        }[self.variant]
        children = []
        if self.leading is not None:
            children.append(_node(self.leading))
        title_children = [
            _text_node(
                self.title,
                color=t.on_surface,
                size=title_sizes[self.size],
                weight="semibold",
                font=t.font,
                role="heading",
                label=self.title,
            )
        ]
        if self.subtitle is not None:
            title_children.append(
                _text_node(
                    self.subtitle,
                    color=t.muted,
                    size=t.type_body_small,
                    font=t.font,
                    role="text",
                    label=self.subtitle,
                )
            )
        title_block = LayoutNode.column(
            *title_children,
            spacing=r.space(1),
            cross_align=Alignment.START,
        )
        title_block.weight = 1.0
        children.append(title_block)
        children.extend(_node(action) for action in self.actions)
        return LayoutNode.row(
            *children,
            height=heights[self.size],
            spacing=r.space(2),
            padding=Insets.symmetric(horizontal=r.space(4), vertical=r.space(2)),
            background=background,
            border_color=t.outline_variant if self.variant == "outlined" else None,
            border_width=1 if self.variant == "outlined" else 0,
            cross_align=Alignment.CENTER,
            key=self.key,
            accessibility_role="toolbar",
            accessibility_label=self.title,
        )


@dataclass
class Card:
    """Content container with semantic fills and an optional liquid-glass finish."""
    children: Sequence[object] = ()
    padding: float | Insets | None = None
    spacing: float | None = None
    background: int | None = None
    radius: float | None = None
    bordered: bool = True
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    variant: str | None = None
    key: str | None = None

    VARIANTS = frozenset({"outlined", "filled", "flat", "elevated", "glass", "liquid"})

    def __post_init__(self):
        if self.variant is not None and self.variant not in self.VARIANTS:
            raise ValueError(f"Unsupported card variant: {self.variant}")
        if not isinstance(self.bordered, bool):
            raise TypeError("Card bordered must be a boolean")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        r = _rules(self.theme)
        if isinstance(self.children, (str, bytes)):
            raise TypeError("Card children must be a sequence of widgets or LayoutNodes")
        object.__setattr__(self, "children", tuple(self.children))
        resolved_spacing = r.space(2) if self.spacing is None else self.spacing
        resolved_padding = r.space(4) if self.padding is None else self.padding
        object.__setattr__(self, "spacing", _nonnegative_number(resolved_spacing, "Card spacing"))
        if self.radius is not None:
            object.__setattr__(self, "radius", _nonnegative_number(self.radius, "Card radius"))
        object.__setattr__(self, "padding", _insets(resolved_padding, "Card padding"))

    def build(self) -> LayoutNode:
        t = self.theme
        variant = self.variant or ("outlined" if self.bordered else "flat")
        backgrounds = {
            "outlined": t.surface,
            "filled": t.surface_container_low,
            "flat": t.surface,
            "elevated": t.surface_container_low,
            "glass": t.glass_surface,
            "liquid": t.liquid_surface,
        }
        has_border = (
            variant in {"outlined", "glass", "liquid"}
            if self.variant is not None else self.bordered
        )
        border_color = (
            t.liquid_edge if variant == "liquid" else
            t.glass_border if variant == "glass" else
            t.outline_variant if self.variant is not None else t.border
        )
        border_width = 1.5 if variant in {"glass", "liquid"} else 1 if has_border else 0
        node = LayoutNode.column(
            *[_node(child) for child in self.children],
            spacing=self.spacing,
            padding=self.padding,
            background=self.background if self.background is not None else backgrounds[variant],
            radius=(
                    self.radius
                    if self.radius is not None
                    else nested_radius(
                        t.radius_extra_large
                        if variant in {"glass", "liquid"}
                        else t.radius_small,
                        min(
                            self.padding.top,
                            self.padding.right,
                            self.padding.bottom,
                            self.padding.left,
                        ),
                    )
                ),
            border_color=border_color if has_border else None,
                border_width=border_width,
            cross_align=Alignment.STRETCH,
            key=self.key,
            accessibility_role="group",
        )
        if variant in {"glass", "liquid"}:
            node.backdrop_blur = 12.0 if variant == "glass" else 22.0
        if variant == "liquid":
            node.paint_callback = lambda renderer, painted_node: _paint_liquid_highlight(
                renderer, painted_node, t
            )
        return node