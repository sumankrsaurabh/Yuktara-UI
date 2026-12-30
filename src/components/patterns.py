"""Common content patterns composed from core surfaces and type."""
from __future__ import annotations
from core.units import dp
from . import button as _buttons

from dataclasses import dataclass
from typing import Any, Callable, Sequence

from layout import Alignment, Insets, LayoutNode, MainAxisAlignment
from ._base import WidgetComponent, _interactive, _row, _text_node
from ._catalog import component_type
from ._lucide import paint_lucide_icon
from .data_display import Badge, Skeleton, StatusIndicator, StepProgress, _semantic_pair
from .display import Text, _as_node


@dataclass
class Breadcrumbs(WidgetComponent):
    items: Sequence[str] = ()
    on_select: Callable[[int, str], None] | None = None

    def build(self):
        t = self.theme
        nodes = []
        for idx, item in enumerate(self.items):
            if idx > 0:
                sep = LayoutNode.box(width=16, height=16, accessibility_hidden=True)
                sep.paint_callback = lambda r, n: paint_lucide_icon(r, "chevron-right", n.bounds, t.muted, 14)
                nodes.append(sep)
            is_last = idx == len(self.items) - 1
            lbl = _text_node(
                str(item),
                color=t.foreground if is_last else t.muted,
                size=t.type_label_large,
                weight="semibold" if is_last else "medium",
                font=t.font,
                padding=Insets.symmetric(horizontal=t.space_2, vertical=t.space_1),
                radius=t.radius_small,
                wrap=False,
                role="link" if not is_last else "text",
            )
            if not is_last and self.on_select:
                _interactive(lbl, t, on_click=lambda _e=None, i=idx, v=str(item): self.on_select(i, v))
            nodes.append(lbl)
        return (
            _row(*nodes, spacing=2, key=self.key, accessibility_role="navigation", accessibility_label="Breadcrumbs")
        )


@dataclass
class Pagination(WidgetComponent):
    current: int = 1
    total: int = 5
    on_change: Callable[[int], None] | None = None

    def build(self):
        t = self.theme
        nodes = []
        for page in range(1, max(1, self.total) + 1):
            selected = page == self.current
            btn = _text_node(
                str(page),
                color=t.on_primary if selected else t.foreground,
                size=t.type_label_large,
                weight="semibold",
                font=t.font,
                align="center",
                vertical_align="center",
                width=36,
                height=36,
                background=t.primary if selected else t.surface,
                border_color=None if selected else t.outline_variant,
                border_width=0 if selected else 1,
                radius=18,
                wrap=False,
                role="button",
                selected=selected,
            )
            _interactive(btn, t, on_click=lambda _e=None, p=page: self.on_change(p) if self.on_change else None)
            nodes.append(btn)
        return (
            _row(*nodes, spacing=t.space_1, key=self.key, accessibility_role="navigation", accessibility_label="Pagination")
        )


@dataclass
class Banner(WidgetComponent):
    title: str = ""
    subtitle: str | None = None
    variant: str = "info"
    icon: str | None = "info"
    action_label: str | None = None
    on_action: Callable | None = None

    def build(self):
        t = self.theme
        fg, bg = _semantic_pair(t, self.variant)
        items = []
        if self.icon:
            ic = LayoutNode.box(width=20, height=20, accessibility_hidden=True)
            ic.paint_callback = lambda r, n: paint_lucide_icon(r, self.icon, n.bounds, fg, 18)
            items.append(ic)
        text_col = [Text(self.title, role="label", weight="semibold", color=t.foreground, theme=t).build()]
        if self.subtitle:
            text_col.append(Text(self.subtitle, role="body-small", color=t.muted, theme=t).build())
        col = LayoutNode.column(*text_col, spacing=2, weight=1)
        items.append(col)
        if self.action_label:
            items.append(_buttons.FilledTonalButton(
                lambda action=self.on_action: action(None) if action else None,
                self.action_label,
                content_padding=_buttons.PaddingValues.symmetric(horizontal=dp(12), vertical=dp(6)),
                theme=t,
            ))
        node = _row(
            *items, spacing=t.space_3,
            padding=Insets.symmetric(horizontal=t.space_4, vertical=t.space_3),
            background=bg, border_color=fg, border_width=1,
            radius=t.radius_large, key=self.key,
            accessibility_role="status", accessibility_label=self.title,
        )
        return node


@dataclass
class EmptyState(WidgetComponent):
    title: str = "Nothing here yet"
    subtitle: str | None = None
    icon: str = "folder"
    action_label: str | None = None
    on_action: Callable | None = None

    def build(self):
        t = self.theme
        badge = LayoutNode.box(width=48, height=48, radius=24, background=t.primary_soft, accessibility_hidden=True)
        badge.paint_callback = lambda r, n: paint_lucide_icon(r, self.icon, n.bounds, t.primary, 22)
        items = [
            badge,
            Text(self.title, role="title", weight="semibold", align="center", theme=t).build(),
        ]
        if self.subtitle:
            items.append(Text(self.subtitle, role="body", color=t.muted, align="center", theme=t).build())
        if self.action_label:
            items.append(_buttons.Button(
                lambda action=self.on_action: action(None) if action else None,
                self.action_label,
                theme=t,
            ))
        node = LayoutNode.column(
            *items, spacing=t.space_3, cross_align=Alignment.CENTER,
            padding=Insets.all(t.space_5),
            background=t.surface, border_color=t.outline_variant, border_width=1,
            radius=t.radius_large, key=self.key,
            accessibility_role="group", accessibility_label=self.title,
        )
        return node


@dataclass
class ErrorState(EmptyState):
    title: str = "Something went wrong"
    icon: str = "triangle-alert"


@dataclass
class MetricCard(WidgetComponent):
    title: str = "Metric"
    value: str | int | float = "0"
    delta: str | None = None
    delta_variant: str = "success"
    subtitle: str | None = None

    def build(self):
        t = self.theme
        header = [Text(self.title, role="label", color=t.muted, weight="medium", theme=t).build()]
        header[0].weight = 1
        if self.delta:
            header.append(Badge(self.delta, variant=self.delta_variant, theme=t).build())
        items = [
            _row(*header, spacing=t.space_2),
            Text(str(self.value), role="h2", weight="bold", theme=t).build(),
        ]
        if self.subtitle:
            items.append(Text(self.subtitle, role="caption", color=t.muted, theme=t).build())
        node = LayoutNode.column(
            *items, spacing=t.space_2,
            padding=Insets.all(t.space_4),
            background=t.surface, border_color=t.outline_variant, border_width=1,
            radius=t.radius_large, key=self.key,
            accessibility_role="group", accessibility_label=f"{self.title}: {self.value}",
        )
        node.shadow_elevation = 1
        return node


Stat = MetricCard


@dataclass
class StatGroup(WidgetComponent):
    stats: Sequence[Any] = ()

    def build(self):
        return (
            _row(*[_as_node(s) for s in self.stats], spacing=self.theme.space_3,
                 flex_wrap=True, wrap_spacing=self.theme.space_3, key=self.key)
        )


@dataclass
class KeyValueList(WidgetComponent):
    items: Sequence[tuple[str, Any]] = ()

    def build(self):
        t = self.theme
        rows = []
        for k, v in self.items:
            k_node = Text(str(k), role="label", color=t.muted, theme=t).build()
            k_node.weight = 1
            v_node = Text(str(v), role="body", weight="medium", align="end", theme=t).build()
            rows.append(_row(k_node, v_node, spacing=t.space_3, padding=Insets.symmetric(vertical=t.space_2, horizontal=t.space_3), background=t.surface))
        node = LayoutNode.column(
            *rows, spacing=1, background=t.outline_variant,
            border_color=t.outline_variant, border_width=1,
            radius=t.radius_large, key=self.key,
        )
        return node


@dataclass
class SortControl(WidgetComponent):
    title: str = "Sort"
    descending: bool = False
    on_change: Callable | None = None

    def build(self):
        def toggle(e=None):
            self.descending = not self.descending
            update()
            if self.on_change:
                self.on_change(self.descending)
        def update():
            direction = "descending" if self.descending else "ascending"
            root.accessibility_value = direction
            root.children[:] = [_buttons.Button(toggle, f'{self.title} ({direction})', theme=self.theme)]
        root = LayoutNode.column(key=self.key)
        update()
        return root


@dataclass
class FilterControl(WidgetComponent):
    title: str = "Filter"
    value: str = ""
    on_change: Callable | None = None

    def build(self):
        from .text_input import TextField
        def update(value):
            self.value = value
            if self.on_change:
                self.on_change(value)
        return TextField(label=self.title, value=self.value, on_change=update, theme=self.theme, key=self.key).build()

    def filter(self, items, key=str):
        query = self.value.casefold()
        return [item for item in items if query in key(item).casefold()]

__all__ = [
    "Banner", "Breadcrumbs", "EmptyState", "ErrorState", "FilterControl",
    "KeyValueList", "MetricCard", "Pagination", "Skeleton", "SortControl",
    "Stat", "StatGroup", "StatusIndicator",
]
