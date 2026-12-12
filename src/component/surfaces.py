"""Surface family: quiet cards, list rows, and app bars with shared geometry."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from layout import Alignment, Insets, LayoutNode
from ._base import Component, _interactive, _row, _text_node
from .display import Label, Text, _as_node


@dataclass
class Surface(Component):
    child: Any = None
    padding: Insets = Insets.all(16)
    color: int | None = None
    radius: float | None = None
    outlined: bool = False

    def build(self):
        return LayoutNode.box(
            _as_node(self.child),
            padding=self.padding,
            background=self.theme.surface if self.color is None else self.color,
            radius=self.theme.radius_large if self.radius is None else self.radius,
            border_color=self.theme.outline_variant if self.outlined else None,
            border_width=1 if self.outlined else 0,
            key=self.key,
        )


@dataclass
class Card(Surface):
    title: str | None = None
    subtitle: str | None = None
    on_click: Any = None
    selected: bool = False
    disabled: bool = False
    accessibility_label: str | None = None

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.selected, bool) or not isinstance(self.disabled, bool):
            raise TypeError("selected and disabled must be booleans")
        if self.on_click is not None and not callable(self.on_click):
            raise TypeError("on_click must be callable or None")
        if self.on_click is not None and not self.accessibility_label and not self.title:
            raise ValueError("Clickable Card requires an accessibility label")

    def build(self):
        children = []
        if self.title:
            children.append(Text(self.title, role="title", weight="semibold", theme=self.theme).build())
        if self.subtitle:
            children.append(Text(self.subtitle, role="body", color=self.theme.muted, theme=self.theme).build())
        if self.child is not None:
            if isinstance(self.child, (tuple, list)):
                children.extend(_as_node(item) for item in self.child)
            else:
                children.append(_as_node(self.child))
        node = super().build() if not children else LayoutNode.column(
            *children,
            spacing=self.theme.space_2,
            padding=self.padding,
            background=self.theme.surface if self.color is None else self.color,
            radius=self.theme.radius_large if self.radius is None else self.radius,
            border_color=self.theme.outline_variant,
            border_width=1,
            key=self.key,
        )
        if self.selected:
            node.border_color = self.theme.primary
            node.border_width = 2
            node.background = self.theme.primary_soft
            marker = _text_node("✓", color=self.theme.on_primary, size=10, weight="bold",
                                font=self.theme.font, align="center", vertical_align="center",
                                width=16, height=16, background=self.theme.primary, radius=8)
            marker.accessibility_hidden = True
            node.children.append(marker)
        node.accessibility_role = "button" if self.on_click else "group"
        node.accessibility_label = self.accessibility_label or self.title
        node.accessibility_selected = self.selected
        node.accessibility_disabled = self.disabled
        if self.on_click:
            if not self.accessibility_label and not self.title:
                raise ValueError("Clickable Card requires an accessibility label")
            stack = list(getattr(node, "children", ()) )
            while stack:
                child = stack.pop()
                if getattr(child, "on_click", None) is not None or getattr(child, "accessibility_role", None) in {"button","checkbox","switch","radio","slider","textbox","combobox"}:
                    raise ValueError("Card cannot contain nested interactive controls")
                stack.extend(getattr(child, "children", ()) )
            _interactive(node, self.theme, disabled=self.disabled, on_click=self.on_click)
            resting_border = node.border_color
            if self.disabled:
                node.on_pointer_enter = None
                node.on_pointer_leave = None
                node.on_pointer_down = None
            else:
                node.on_pointer_enter = lambda _e=None: setattr(node, "border_color", self.theme.primary)
                node.on_pointer_leave = lambda _e=None: setattr(node, "border_color", resting_border)
                node.on_pointer_down = lambda _e=None: setattr(node, "background", self.theme.surface_container_high)
                node.on_pointer_up = lambda _e=None: setattr(node, "background", self.theme.surface)
                for child in getattr(node, "children", ()):
                    if getattr(child, "accessibility_hidden", False):
                        continue
                    child.on_click = self.on_click
                    child._card_action_parent = node
        return node


@dataclass
class ListTile(Component):
    title: str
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
        labels = [Text(self.title, role="body", weight="medium", theme=t).build()]
        if self.subtitle:
            labels.append(Text(self.subtitle, role="caption", color=t.muted, theme=t).build())
        children.append(LayoutNode.column(*labels, spacing=2, weight=1))
        if self.trailing is not None:
            children.append(_as_node(self.trailing))
        node = _row(*children, spacing=t.space_3, padding=Insets.symmetric(vertical=t.space_2, horizontal=t.space_3),
                    min_height=48, background=t.primary_soft if self.selected else None,
                    radius=t.radius_medium, key=self.key, accessibility_role="listitem",
                    accessibility_label=self.title, accessibility_selected=self.selected)
        return _interactive(node, t, disabled=self.disabled, on_click=self.on_click)


@dataclass
class AppBar(Component):
    title: str
    leading: Any = None
    actions: tuple[Any, ...] = ()
    prominent: bool = False

    def build(self):
        left = [] if self.leading is None else [_as_node(self.leading)]
        left.append(Text(self.title, role="title", weight="semibold", theme=self.theme).build())
        return _row(*left, *[_as_node(a) for a in self.actions], spacing=self.theme.space_3,
                    padding=Insets.symmetric(vertical=self.theme.space_2, horizontal=self.theme.space_4),
                    min_height=88 if self.prominent else 56,
                    background=self.theme.surface, key=self.key,
                    accessibility_role="toolbar", accessibility_label=self.title)


ElevatedCard = Card
OutlinedCard = Card
GlassCard = Card
InteractiveCard = Card
ExpandableCard = Card
ProfileCard = Card
MediaCard = Card
ProductCard = Card
StatisticsCard = Card
ChartCard = Card
ListCard = Card
ActionCard = Card
Panel = Surface
Well = Surface


__all__ = ["ActionCard", "AppBar", "Card", "ChartCard", "ElevatedCard", "ExpandableCard", "GlassCard", "InteractiveCard", "ListCard", "ListTile", "MediaCard", "OutlinedCard", "Panel", "ProductCard", "ProfileCard", "StatisticsCard", "Surface", "Well"]
