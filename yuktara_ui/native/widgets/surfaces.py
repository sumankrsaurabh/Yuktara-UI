"""Surface-based containers: Surface, Card, AppBar and ListTile."""
from __future__ import annotations

from ..composition_local import LocalTheme

from dataclasses import dataclass, field
from math import isfinite
from typing import Callable, Sequence

from ..design_rules import LayoutRules, nested_radius
from ..design_math import CARD_RADII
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


@dataclass
class Surface:
    """A semantic themed surface."""
    children: Sequence[object] = ()
    variant: str = "base"
    padding: float | Insets | None = None
    spacing: float | None = None
    radius: float | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None
    elevation_level: int = 0

    VARIANTS = frozenset({
        "lowest", "low", "base", "high", "highest", "outlined", "glass",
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
        if isinstance(self.elevation_level, bool) or not isinstance(self.elevation_level, int) or not 0 <= self.elevation_level <= 5:
            raise ValueError("Surface elevation_level must be an integer in 0..5")

    def build(self) -> LayoutNode:
        t = self.theme
        radius = (
            self.radius if self.radius is not None else nested_radius(
                t.radius_2xl if self.variant == "glass" else t.radius_small,
                min(self.padding.top, self.padding.right, self.padding.bottom, self.padding.left),
            )
        )
        backgrounds = {
            "lowest": t.surface_container_lowest,
            "low": t.surface_container_low,
            "base": t.surface_container,
            "high": t.surface_container_high,
            "highest": t.surface_container_highest,
            "outlined": t.surface,
            "glass": t.glass_surface,
        }
        outlined = self.variant == "outlined"
        glass = self.variant == "glass"
        surface_children = [_node(child) for child in self.children]
        for child in surface_children:
            if child.kind == "text" and child.width is None:
                child.width = "100%"
        node = LayoutNode.column(
            *surface_children,
            spacing=self.spacing,
            padding=self.padding,
            background=backgrounds[self.variant],
            radius=radius,
            border_color=(
                t.glass_border if glass else
                t.outline_variant if outlined else None
            ),
            border_width=1.5 if glass else 1 if outlined else 0,
            cross_align=Alignment.STRETCH,
            key=self.key,
            accessibility_role="group",
        )
        if glass:
            node.backdrop_blur = 18.0
        node.shadow_elevation = self.elevation_level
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
        tile_row.focus_ring_color = None
        if clickable:
            tile_row.focus_ring_color = t.focus
            tile_row.focus_ring_width = 2.0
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

            pointer_state = {"hovered": False}

            def sync_surface(interaction="idle") -> None:
                # Selection is persistent and must not disappear while pressing.
                if self.selected:
                    tile_row.background = t.primary_soft
                elif interaction == "hover":
                    tile_row.background = t.surface_container_low
                elif interaction == "pressed":
                    tile_row.background = t.surface_container_high
                else:
                    tile_row.background = background

            def pointer_enter(_event=None):
                pointer_state["hovered"] = True
                sync_surface("hover")

            def pointer_leave(_event=None):
                pointer_state["hovered"] = False
                sync_surface("idle")

            def pointer_down(_event=None):
                sync_surface("pressed")

            def pointer_up(_event=None):
                sync_surface("hover" if pointer_state["hovered"] else "idle")

            def attach(node: LayoutNode) -> None:
                if (
                    node is not tile_row
                    and node.on_click is None
                    and node.on_pointer_up is None
                    and node.on_key_down is None
                ):
                    node.on_pointer_up = activate
                if node.on_pointer_enter is None:
                    node.on_pointer_enter = pointer_enter
                if node.on_pointer_down is None:
                    node.on_pointer_down = pointer_down
                if node.on_pointer_up is None:
                    node.on_pointer_up = pointer_up
                if node.on_pointer_leave is None:
                    node.on_pointer_leave = pointer_leave
                for child in node.children:
                    attach(child)

            attach(tile_row)
            tile_row.on_click = activate
            tile_row.on_pointer_enter = pointer_enter
            tile_row.on_pointer_down = pointer_down
            tile_row.on_pointer_up = pointer_up
            tile_row.on_pointer_leave = pointer_leave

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
    """Themed content surface with optional accessible card interaction."""
    children: Sequence[object] = ()
    padding: float | Insets | None = None
    spacing: float | None = None
    background: int | None = None
    radius: float | None = None
    bordered: bool = True
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    variant: str | None = None
    key: str | None = None
    on_click: Callable[[object], None] | None = None
    accessibility_label: str | None = None
    accessibility_hint: str | None = None
    selected: bool = False
    disabled: bool = False

    VARIANTS = frozenset({"outlined", "filled", "flat", "elevated", "glass"})

    def __post_init__(self):
        if self.variant is not None and self.variant not in self.VARIANTS:
            raise ValueError(f"Unsupported card variant: {self.variant}")
        if not isinstance(self.bordered, bool):
            raise TypeError("Card bordered must be a boolean")
        if not isinstance(self.selected, bool) or not isinstance(self.disabled, bool):
            raise TypeError("Card selected and disabled must be booleans")
        if self.on_click is not None and not callable(self.on_click):
            raise TypeError("Card on_click must be callable")
        if self.on_click is not None and not self.accessibility_label:
            raise ValueError("Interactive cards require an accessibility_label")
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
        r = _rules(t)
        variant = self.variant or ("outlined" if self.bordered else "flat")
        backgrounds = {
            "outlined": t.surface,
            "filled": t.surface_container_low,
            "flat": t.surface,
            "elevated": t.surface_container_high,
            "glass": t.glass_surface,
        }
        has_border = variant in {"outlined", "glass"} if self.variant is not None else self.bordered
        border_color = t.glass_border if variant == "glass" else (
            t.outline_variant if self.variant is not None else t.border
        )
        border_width = 1.5 if variant == "glass" else 1 if has_border else 0
        base_background = self.background if self.background is not None else backgrounds[variant]
        base_radius = self.radius if self.radius is not None else (
            CARD_RADII["xl"] if variant == "glass" else CARD_RADII["lg"]
        )
        card_children = [_node(child) for child in self.children]
        for child in card_children:
            if child.kind == "text" and child.width is None:
                child.width = "100%"
        if self.on_click is not None:
            interactive_roles = {
                "button", "checkbox", "switch", "radio", "slider",
                "textbox", "combobox", "tab", "segment", "link",
            }
            def contains_interactive(target):
                role = (target.accessibility_role or "").lower()
                own_action = any(callable(getattr(target, name, None)) for name in (
                    "on_click", "on_pointer_down", "on_pointer_up", "on_key_down",
                ))
                return own_action or role in interactive_roles or any(
                    contains_interactive(child) for child in target.children
                )
            if any(contains_interactive(child) for child in card_children):
                raise ValueError(
                    "Clickable cards cannot contain nested interactive controls; "
                    "use a non-clickable Card around independently interactive children"
                )
        if self.selected:
            marker = _text_node(
                "✓", color=t.on_primary, size=t.type_body_medium,
                weight="semibold", font=t.font, align="center",
            )
            marker.position = "absolute"
            marker.top = r.space(2)
            marker.right = r.space(2)
            marker.width = 22
            marker.height = 22
            marker.background = t.primary
            marker.radius = t.radius_pill
            marker.text_align = "center"
            marker.text_vertical_align = "center"
            marker.accessibility_hidden = True
            card_children.append(marker)
        node = LayoutNode.column(
            *card_children,
            spacing=self.spacing,
            padding=self.padding,
            background=t.primary_soft if self.selected else base_background,
            radius=base_radius,
            border_color=t.primary if self.selected else (border_color if has_border else None),
            border_width=2.0 if self.selected else border_width,
            cross_align=Alignment.STRETCH,
            key=self.key,
            accessibility_role="button" if self.on_click is not None else "group",
            accessibility_label=self.accessibility_label,
            accessibility_hint=self.accessibility_hint,
            accessibility_disabled=self.disabled,
            accessibility_selected=self.selected,
            on_click=None if self.on_click is None or self.disabled else lambda event: self.on_click(event),
        )
        node.focus_ring_color = None
        if self.on_click is not None and not self.disabled:
            node.focus_ring_color = t.focus
            node.focus_ring_width = 2.0
            state = {"hovered": False}

            def sync(interaction="idle"):
                if self.selected:
                    node.background, node.border_color, node.border_width = t.primary_soft, t.primary, 2.0
                elif interaction == "hover":
                    node.background, node.border_color, node.border_width = t.surface_container_low, t.primary, 1.5
                elif interaction == "pressed":
                    node.background, node.border_color, node.border_width = t.surface_container_high, t.primary, 1.5
                else:
                    node.background = base_background
                    node.border_color = border_color if has_border else None
                    node.border_width = border_width

            def pointer_enter(_event=None):
                state["hovered"] = True
                sync("hover")

            def pointer_leave(_event=None):
                state["hovered"] = False
                sync("idle")

            def pointer_down(_event=None):
                sync("pressed")

            def pointer_up(_event=None):
                sync("hover" if state["hovered"] else "idle")

            node.on_pointer_enter = pointer_enter
            node.on_pointer_leave = pointer_leave
            node.on_pointer_down = pointer_down
            node.on_pointer_up = pointer_up

            def attach_card_action(target):
                role = (target.accessibility_role or "").lower()
                interactive_roles = {
                    "button", "checkbox", "switch", "radio", "slider",
                    "textbox", "combobox", "tab", "segment", "link",
                }
                has_own_action = any(callable(getattr(target, name, None)) for name in (
                    "on_click", "on_pointer_down", "on_pointer_up", "on_key_down",
                ))
                if target is not node and (has_own_action or role in interactive_roles):
                    return
                for child in target.children:
                    attach_card_action(child)
                if target is not node:
                    target._card_action_parent = node
                    target.on_click = lambda event: self.on_click(event)
                    target.on_pointer_enter = pointer_enter
                    target.on_pointer_leave = pointer_leave
                    target.on_pointer_down = pointer_down
                    target.on_pointer_up = pointer_up

            for child in node.children:
                attach_card_action(child)
        if variant == "glass":
            node.backdrop_blur = 18.0
        return node
