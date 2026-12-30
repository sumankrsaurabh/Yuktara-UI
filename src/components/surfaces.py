"""Surface family: quiet cards, list rows, and app bars with shared geometry."""
from __future__ import annotations
from core.units import dp
from compose.modifier import Modifier
from . import button as _buttons

from dataclasses import KW_ONLY, dataclass
from typing import Any, Callable

from core.design_rules import inner_radius
from core.shapes import Shape, resolve_shape
from layout import Alignment, Insets, LayoutNode
from ._base import (
    WidgetComponent,
    _animate_node_bg,
    _animate_node_border,
    _blend_colors,
    _interactive,
    _row,
    _state_colors,
    _text_node,
)
from .display import Label, Text, _as_node


@dataclass
class Surface(WidgetComponent):
    child: Any = None
    _: KW_ONLY
    shape: Shape | None = None
    content_padding: Insets = Insets.all(16)
    color: int | None = None
    radius: float | None = None
    outlined: bool = False
    elevation: int = 0
    glass: bool = False

    def _surface_shape(self) -> Shape:
        default = self.theme.radius_extra_large if self.glass else self.theme.radius_large
        return resolve_shape(self.shape, self.radius, default)

    def build(self):
        t = self.theme
        shape = self._surface_shape()
        bg = (t.glass_surface if self.glass else t.surface) if self.color is None else self.color
        border_c = t.glass_border if self.glass else (t.outline_variant if self.outlined else None)
        border_w = 1 if (self.outlined or self.glass) else 0
        node = LayoutNode.box(
            _as_node(self.child),
            padding=self.content_padding,
            background=bg,
            radius=shape.radius, corner_radii=shape.corner_radii, outline=shape.outline,
            border_color=border_c,
            border_width=border_w,
            key=self.key,
        )
        node.shadow_elevation = self.elevation
        if self.glass:
            node.backdrop_blur = 18.0
            node.backdrop_refraction = True
        return node


@dataclass(kw_only=True)
class Card(Surface):
    title: str | None = None
    subtitle: str | None = None
    on_click: Any = None
    selected: bool = False
    disabled: bool = False
    accessibility_label: str | None = None
    elevation: int = 1

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.selected, bool) or not isinstance(self.disabled, bool):
            raise TypeError("selected and disabled must be booleans")
        if self.on_click is not None and not callable(self.on_click):
            raise TypeError("on_click must be callable or None")
        if self.on_click is not None and not self.accessibility_label and not self.title:
            raise ValueError("Clickable Card requires an accessibility label")

    def build(self):
        t = self.theme
        children = []
        if self.title:
            children.append(Text(self.title, role="title", weight="semibold", theme=t).build())
        if self.subtitle:
            children.append(Text(self.subtitle, role="body", color=t.muted, theme=t).build())
        if self.child is not None:
            if isinstance(self.child, (tuple, list)):
                children.extend(_as_node(item) for item in self.child)
            else:
                children.append(_as_node(self.child))
        bg = (t.glass_surface if self.glass else t.surface) if self.color is None else self.color
        border_c = t.glass_border if self.glass else t.outline_variant
        shape = self._surface_shape()
        node = super().build() if not children else LayoutNode.column(
            *children,
            spacing=t.space_2,
            padding=self.content_padding,
            background=bg,
            radius=shape.radius, corner_radii=shape.corner_radii, outline=shape.outline,
            border_color=border_c,
            border_width=1,
            key=self.key,
        )
        node.shadow_elevation = 0 if self.disabled else self.elevation
        if self.glass:
            node.backdrop_blur = 18.0
            node.backdrop_refraction = True
        if self.selected:
            node.border_color = t.primary
            node.border_width = 2
            node.background = t.primary_soft
            marker = _text_node("✓", color=t.on_primary, size=10, weight="bold",
                                font=t.font, align="center", vertical_align="center",
                                width=16, height=16, background=t.primary, radius=8)
            marker.accessibility_hidden = True
            node.children.append(marker)
        node.accessibility_role = "button" if self.on_click else "group"
        node.accessibility_label = self.accessibility_label or self.title
        node.accessibility_selected = self.selected
        node.accessibility_disabled = self.disabled
        if self.on_click:
            if not self.accessibility_label and not self.title:
                raise ValueError("Clickable Card requires an accessibility label")
            stack = list(getattr(node, "children", ()))
            while stack:
                child = stack.pop()
                if getattr(child, "on_click", None) is not None or getattr(child, "accessibility_role", None) in {"button","checkbox","switch","radio","slider","textbox","combobox"}:
                    raise ValueError("Card cannot contain nested interactive controls")
                stack.extend(getattr(child, "children", ()))
            _interactive(node, t, disabled=self.disabled, on_click=self.on_click)
            resting_border = node.border_color
            resting_bg = node.background
            resting_elev = node.shadow_elevation
            hover_bg, pressed_bg = _state_colors(resting_bg, t, tint=t.primary)
            hover_border = _blend_colors(
                resting_border if resting_border is not None else t.outline_variant,
                t.primary,
                0.45,
            )
            if self.disabled:
                node.on_pointer_enter = None
                node.on_pointer_leave = None
                node.on_pointer_down = None
            else:
                node.on_pointer_enter = lambda _e=None: (
                    _animate_node_border(node, hover_border, 0.14),
                    _animate_node_bg(node, hover_bg, 0.15),
                    setattr(node, "shadow_elevation", min(5, resting_elev + 1)),
                )
                node.on_pointer_leave = lambda _e=None: (
                    _animate_node_border(node, resting_border, 0.16),
                    _animate_node_bg(node, resting_bg, 0.16),
                    setattr(node, "shadow_elevation", resting_elev),
                )
                node.on_pointer_down = lambda _e=None: (
                    _animate_node_bg(node, pressed_bg, 0.10),
                    setattr(node, "shadow_elevation", max(0, resting_elev - 1)),
                )

                def pointer_up(event=None):
                    pointer = getattr(event, "pointer", None)
                    is_touch = (
                        pointer is None
                        or getattr(pointer, "source", "mouse") == "touch"
                    )
                    _animate_node_bg(
                        node, resting_bg if is_touch else hover_bg, 0.15,
                    )
                    node.shadow_elevation = (
                        resting_elev if is_touch
                        else min(5, resting_elev + 1)
                    )

                node.on_pointer_up = pointer_up
                for child in getattr(node, "children", ()):
                    if getattr(child, "accessibility_hidden", False):
                        continue
                    child.on_click = self.on_click
                    child._card_action_parent = node
        return node


@dataclass
class ListTile(WidgetComponent):
    title: str
    _: KW_ONLY
    subtitle: str | None = None
    leading: Any = None
    trailing: Any = None
    on_click: Any = None
    selected: bool = False
    disabled: bool = False

    def build(self):
        t = self.theme
        children = []
        if self.leading is not None:
            children.append(_as_node(self.leading))
        title_color = (
            t.disabled_text if self.disabled
            else (t.primary if self.selected else t.foreground)
        )
        labels = [Text(self.title, role="body", color=title_color,
                       weight="semibold" if self.selected else "medium", theme=t).build()]
        if self.subtitle:
            labels.append(Text(self.subtitle, role="caption",
                               color=t.disabled_text if self.disabled else t.muted, theme=t).build())
        children.append(LayoutNode.column(*labels, spacing=2, weight=1))
        if self.trailing is not None:
            children.append(_as_node(self.trailing))
        node = _row(*children, spacing=t.space_3, padding=Insets.symmetric(vertical=t.space_2, horizontal=t.space_3),
                    min_height=48, background=t.primary_soft if self.selected else None,
                    radius=t.radius_medium, key=self.key, accessibility_role="listitem",
                    accessibility_label=self.title, accessibility_selected=self.selected)
        return (_interactive(node, t, disabled=self.disabled, on_click=self.on_click))


@dataclass
class AppBar(WidgetComponent):
    title: str
    _: KW_ONLY
    leading: Any = None
    actions: tuple[Any, ...] = ()
    prominent: bool = False
    glass: bool = True
    elevation: int = 0
    draggable: bool = False

    def build(self):
        t = self.theme
        left = [] if self.leading is None else [_as_node(self.leading)]
        title_node = Text(self.title, role="h3" if self.prominent else "title",
                          weight="semibold", theme=t).build()
        title_node.weight = 1
        left.append(title_node)
        node = _row(*left, *[_as_node(a) for a in self.actions], spacing=t.space_2,
                    padding=Insets.symmetric(vertical=t.space_2, horizontal=t.space_4),
                    min_height=88 if self.prominent else 56,
                    background=t.glass_surface if self.glass else t.surface,
                    radius=0, key=self.key,
                    accessibility_role="toolbar", accessibility_label=self.title)
        node.shadow_elevation = self.elevation
        if self.glass:
            node.backdrop_blur = 18.0
            node.backdrop_refraction = True
        if not isinstance(self.draggable, bool):
            raise TypeError("draggable must be a boolean")
        if self.draggable:
            from compose.composition_local import LocalWindow

            start_drag = getattr(LocalWindow.current, "start_window_drag", None)
            if callable(start_drag):
                def begin_window_drag(event=None):
                    pointer = getattr(event, "pointer", None)
                    if pointer is None or pointer.source == "mouse":
                        start_drag()

                node.on_pointer_down = begin_window_drag
        node.paint_callback = lambda r, target: r.draw_line(
            target.bounds.x, target.bounds.bottom - 1,
            target.bounds.right, target.bounds.bottom - 1,
            t.outline_variant, stroke_width=1,
        )
        return node


@dataclass(kw_only=True)
class ElevatedCard(Card):
    elevation: int = 2


@dataclass(kw_only=True)
class OutlinedCard(Card):
    elevation: int = 0


@dataclass
class GlassCard(Card):
    glass: bool = True
    elevation: int = 2


@dataclass
class GroupBox(WidgetComponent):
    title: str = "Section"
    child: Any = None
    children: tuple[Any, ...] = ()
    footer: str | None = None

    def build(self):
        t = self.theme
        body_items = []
        if self.child is not None:
            body_items.append(_as_node(self.child))
        body_items.extend(_as_node(c) for c in self.children)
        box = LayoutNode.column(
            *body_items,
            spacing=t.space_2,
            padding=Insets.all(t.space_3),
            background=t.surface_container_low,
            border_color=t.outline_variant,
            border_width=1,
            radius=t.radius_large,
        )
        items = [Text(self.title, role="overline", color=t.muted, weight="semibold", theme=t).build(), box]
        if self.footer:
            items.append(Text(self.footer, role="caption", color=t.muted, theme=t).build())
        return (
            LayoutNode.column(*items, spacing=t.space_1 + 2, key=self.key, accessibility_role="group", accessibility_label=self.title)
        )


@dataclass
class ProfileCard(WidgetComponent):
    name: str = "Ada Lovelace"
    role: str = "Staff Designer"
    status: str = "online"
    bio: str | None = None
    action_label: str | None = "Follow"
    on_action: Any = None
    title: str | None = None

    def build(self):
        t = self.theme
        from .display import Avatar
        display_name = self.title or self.name
        top = _row(
            Avatar(name=display_name, status=self.status, size=48, theme=t).build(),
            LayoutNode.column(
                Text(display_name, role="title-medium", weight="semibold", wrap=False, theme=t).build(),
                Text(self.role, role="caption", color=t.muted, wrap=False, theme=t).build(),
                spacing=2, weight=1,
            ),
            *([_buttons.FilledTonalButton(
                lambda action=self.on_action: action(None) if action else None,
                self.action_label,
                content_padding=_buttons.PaddingValues.symmetric(horizontal=dp(12), vertical=dp(6)),
                theme=t,
            )] if self.action_label else []),
            spacing=t.space_3,
        )
        items = [top]
        if self.bio:
            items.append(Text(self.bio, role="body-small", color=t.muted, theme=t).build())
        return Card(child=items, content_padding=Insets.all(t.space_4), elevation=1, theme=t, key=self.key).build()


@dataclass
class MediaCard(WidgetComponent):
    title: str = "Spatial Audio"
    subtitle: str | None = "Apple Music · 3:42"
    icon: str = "activity"
    on_play: Any = None

    def build(self):
        t = self.theme
        from .display import Image
        pad = t.space_3
        outer_r = t.radius_large + 4
        inner_r = inner_radius(outer_r, pad, minimum=t.radius_small)
        cover = Image(modifier=Modifier().size(dp(240), dp(116)), alt=self.title, radius=inner_r, theme=t).build()
        footer = _row(
            LayoutNode.column(
                Text(self.title, role="label", weight="semibold", wrap=False, theme=t).build(),
                *([Text(self.subtitle, role="caption", color=t.muted, wrap=False, theme=t).build()] if self.subtitle else []),
                spacing=2, weight=1,
            ),
            _buttons.IconButton(
                lambda action=self.on_play: action(None) if action else None,
                'circle',
                content_description='Play',
                colors=_buttons.IconButtonColors(t.primary, t.on_primary),
                theme=t,
            ),
            spacing=t.space_2,
        )
        return Card(child=(cover, footer), content_padding=Insets.all(pad), radius=outer_r, elevation=1, theme=t, key=self.key).build()


@dataclass
class ProductCard(WidgetComponent):
    title: str = "Studio Display"
    price: str = "$1,599"
    subtitle: str | None = "5K Retina · Nano-texture"
    badge: str | None = "New"
    action_label: str = "Buy"
    on_action: Any = None

    def build(self):
        t = self.theme
        from .data_display import Badge
        from .display import Image
        pad = t.space_3
        outer_r = t.radius_large + 4
        inner_r = inner_radius(outer_r, pad, minimum=t.radius_small)
        preview = Image(modifier=Modifier().size(dp(220), dp(104)), alt=self.title, radius=inner_r, theme=t).build()
        header = [Text(self.title, role="title-medium", weight="semibold", wrap=False, theme=t).build()]
        header[0].weight = 1
        if self.badge:
            header.append(Badge(self.badge, variant="primary", theme=t).build())
        footer = _row(
            Text(self.price, role="title", weight="bold", color=t.foreground, wrap=False, theme=t).build(),
            LayoutNode.box(width=0, height=1, weight=1),
            _buttons.Button(
                lambda action=self.on_action: action(None) if action else None,
                self.action_label,
                content_padding=_buttons.PaddingValues.symmetric(horizontal=dp(12), vertical=dp(6)),
                theme=t,
            ),
            spacing=t.space_2,
        )
        items = [preview, _row(*header, spacing=t.space_2)]
        if self.subtitle:
            items.append(Text(self.subtitle, role="caption", color=t.muted, theme=t).build())
        items.append(footer)
        return Card(child=items, content_padding=Insets.all(pad), radius=outer_r, elevation=1, theme=t, key=self.key).build()


@dataclass
class ActionCard(WidgetComponent):
    title: str = "Quick Action"
    subtitle: str | None = "Configure workspace"
    icon: str = "settings"
    action_label: str = "Open"
    on_action: Any = None

    def build(self):
        t = self.theme
        from .display import Icon
        pad = t.space_3
        outer_r = t.radius_large + 4
        badge_r = inner_radius(outer_r, pad, minimum=t.radius_small)
        row = _row(
            LayoutNode.box(Icon(self.icon, size=dp(20), color=t.primary, theme=t).build(),
                           width=36, height=36, radius=badge_r, background=t.primary_soft, align=Alignment.CENTER),
            LayoutNode.column(
                Text(self.title, role="label", weight="semibold", wrap=False, theme=t).build(),
                *([Text(self.subtitle, role="caption", color=t.muted, wrap=False, theme=t).build()] if self.subtitle else []),
                spacing=2, weight=1,
            ),
            _buttons.FilledTonalButton(
                lambda action=self.on_action: action(None) if action else None,
                self.action_label,
                content_padding=_buttons.PaddingValues.symmetric(horizontal=dp(12), vertical=dp(6)),
                theme=t,
            ),
            spacing=t.space_3,
        )
        return Card(child=row, content_padding=Insets.all(pad), radius=outer_r, elevation=1, theme=t, key=self.key).build()


@dataclass
class ExpandableCard(WidgetComponent):
    title: str = "Details"
    subtitle: str | None = "Tap to expand"
    content: Any = None
    expanded: bool = False

    def build(self):
        t = self.theme
        from ._lucide import paint_lucide_icon
        chev = LayoutNode.box(width=20, height=20, accessibility_hidden=True)
        chev.paint_callback = lambda r, n: paint_lucide_icon(
            r, "chevron-up" if self.expanded else "chevron-down", n.bounds, t.muted, 18
        )
        head = _row(
            LayoutNode.column(
                Text(self.title, role="title-medium", weight="semibold", wrap=False, theme=t).build(),
                *([Text(self.subtitle, role="caption", color=t.muted, wrap=False, theme=t).build()] if self.subtitle else []),
                spacing=2, weight=1,
            ),
            chev,
            spacing=t.space_2,
            accessibility_role="button",
            accessibility_label=self.title,
            accessibility_expanded=self.expanded,
        )
        body = LayoutNode.column(_as_node(self.content) if self.content is not None else Text("Expanded details.", role="body-small", color=t.muted, theme=t).build()) if self.expanded else LayoutNode.column()
        def toggle(_e=None):
            self.expanded = not self.expanded
            head.accessibility_expanded = self.expanded
            body.children = [_as_node(self.content) if self.content is not None else Text("Expanded details.", role="body-small", color=t.muted, theme=t).build()] if self.expanded else []
        head.on_click = toggle
        return Card(child=(head, body), content_padding=Insets.all(t.space_3), elevation=1, theme=t, key=self.key).build()


@dataclass
class ChartCard(WidgetComponent):
    title: str = "Performance"
    value: str = "+24.8%"
    data: tuple[float, ...] = (28, 42, 36, 68, 54, 86)

    def build(self):
        t = self.theme
        from .charts import Sparkline
        top = _row(
            Text(self.title, role="label", color=t.muted, weight="medium", wrap=False, theme=t).build(),
            LayoutNode.box(width=0, height=1, weight=1),
            Text(self.value, role="title-medium", color=t.success, weight="bold", wrap=False, theme=t).build(),
            spacing=t.space_2,
        )
        spark = Sparkline(data=self.data, modifier=Modifier().size(dp(200), dp(44)), theme=t).build()
        return Card(child=(top, spark), content_padding=Insets.all(t.space_3), elevation=1, theme=t, key=self.key).build()


@dataclass
class DisclosureGroup(WidgetComponent):
    title: str = "Disclosure"
    subtitle: str | None = None
    content: Any = None
    expanded: bool = False
    badge: str | None = None
    on_toggle: Callable[[bool], None] | None = None

    def build(self):
        t = self.theme
        from ._lucide import paint_lucide_icon
        from .data_display import Badge
        chev = LayoutNode.box(width=18, height=18, accessibility_hidden=True)
        chev.paint_callback = lambda r, n: paint_lucide_icon(
            r, "chevron-down" if self.expanded else "chevron-right", n.bounds, t.muted, 16,
        )
        header_items = [
            chev,
            LayoutNode.column(
                Text(self.title, role="label", weight="semibold", wrap=False, theme=t).build(),
                *([Text(self.subtitle, role="caption", color=t.muted, wrap=False, theme=t).build()] if self.subtitle else []),
                spacing=2, weight=1,
            ),
        ]
        if self.badge:
            header_items.append(Badge(self.badge, variant="primary", theme=t).build())
        header = _row(*header_items, spacing=t.space_2, min_height=36)
        body_node = _as_node(self.content) if self.content is not None else Text(
            "Expanded section content.", role="body-small", color=t.muted, theme=t,
        ).build()
        body_wrap = LayoutNode.box(
            body_node,
            padding=Insets(left=26, top=t.space_2),
        )
        container = LayoutNode.column(
            header,
            *([body_wrap] if self.expanded else []),
            spacing=0,
            padding=Insets.symmetric(horizontal=t.space_3, vertical=t.space_2),
            background=t.surface,
            border_color=t.outline_variant,
            border_width=1,
            radius=t.radius_medium,
            key=self.key,
            accessibility_role="button",
            accessibility_label=self.title,
            accessibility_expanded=self.expanded,
        )

        def toggle(_e=None):
            self.expanded = not self.expanded
            container.accessibility_expanded = self.expanded
            container.children = [header, body_wrap] if self.expanded else [header]
            if self.on_toggle:
                self.on_toggle(self.expanded)

        header.on_click = toggle
        container.on_click = toggle
        return container


__all__ = ["ActionCard", "AppBar", "Card", "ChartCard", "DisclosureGroup", "ElevatedCard", "ExpandableCard", "GlassCard", "GroupBox", "ListTile", "MediaCard", "OutlinedCard", "ProductCard", "ProfileCard", "Surface"]
