"""Reusable activity and notification components."""
from __future__ import annotations
from core.units import dp
from . import button as _buttons

from dataclasses import dataclass
from math import isfinite
from typing import Callable, Sequence

from layout import Alignment, Insets, LayoutNode
from ._component_base import LayoutDimension
from ._base import WidgetComponent, _interactive, _row
from ._lucide import canonical_icon_name, paint_lucide_icon
from .data_display import Badge, _semantic_pair
from .display import Text


@dataclass(frozen=True)
class TimelineEvent:
    title: str
    timestamp: str | None = None
    description: str | None = None
    status: str = "primary"

    def __post_init__(self) -> None:
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("TimelineEvent title must be a non-empty string")
        if any(
            value is not None and not isinstance(value, str)
            for value in (self.timestamp, self.description)
        ):
            raise TypeError("TimelineEvent timestamp and description must be strings or None")
        if not isinstance(self.status, str) or self.status not in {
            "primary",
            "success",
            "warning",
            "danger",
            "info",
            "neutral",
        }:
            raise ValueError("TimelineEvent status must be primary, success, warning, danger, info, or neutral")


@dataclass
class Timeline(WidgetComponent):
    """A vertical activity timeline with optional event selection."""

    events: Sequence[TimelineEvent] = ()
    on_select: Callable[[TimelineEvent], None] | None = None

    def build(self):
        t = self.theme
        if not self.events:
            empty = Text("No activity yet", role="body", color=t.muted, theme=t).build()
            empty.accessibility_role = "list"
            empty.accessibility_label = "Activity timeline"
            empty.key = self.key
            return empty
        rows = []
        markers = []
        for event in self.events:
            if not isinstance(event, TimelineEvent):
                raise TypeError("events must contain TimelineEvent instances")
            color, _ = _semantic_pair(t, event.status)
            marker = LayoutNode.box(width=16, height=16, accessibility_hidden=True)
            marker.paint_callback = lambda renderer, node, color=color: renderer.draw_circle(
                node.bounds.x + node.bounds.width / 2,
                node.bounds.y + node.bounds.height / 2,
                4,
                color,
            )
            markers.append(marker)

            details = []
            title = Text(event.title, role="label", weight="semibold", theme=t).build()
            title.weight = 1
            heading_items = [title]
            if event.timestamp:
                heading_items.append(Text(event.timestamp, role="caption", color=t.muted, theme=t).build())
            heading = LayoutNode.row(
                *heading_items,
                spacing=t.space_2,
                cross_align=Alignment.CENTER,
            )
            details.append(heading)
            if event.description:
                details.append(Text(event.description, role="body-small", color=t.muted, theme=t).build())

            row = _row(
                marker,
                LayoutNode.column(*details, spacing=t.space_1, weight=1),
                spacing=t.space_3,
                padding=Insets.symmetric(vertical=t.space_2, horizontal=t.space_1),
                accessibility_role="listitem",
                accessibility_label=event.title,
            )
            if self.on_select:
                _interactive(row, t, on_click=lambda _e=None, selected=event: self.on_select(selected))
            rows.append(row)

        node = LayoutNode.column(
            *rows,
            spacing=0,
            key=self.key,
            accessibility_role="list",
            accessibility_label="Activity timeline",
        )

        def paint_connectors(renderer, _node):
            for current, following in zip(markers, markers[1:]):
                renderer.draw_line(
                    current.bounds.x + current.bounds.width / 2,
                    current.bounds.y + current.bounds.height / 2,
                    following.bounds.x + following.bounds.width / 2,
                    following.bounds.y + following.bounds.height / 2,
                    t.outline_variant,
                    stroke_width=2,
                )

        if len(markers) > 1:
            node.paint_callback = paint_connectors
        return node


@dataclass(frozen=True)
class NotificationItem:
    title: str
    message: str
    timestamp: str
    read: bool = False
    icon: str = "bell"

    def __post_init__(self) -> None:
        for field_name in ("title", "message", "timestamp"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"NotificationItem {field_name} must be a non-empty string")
        if not isinstance(self.read, bool):
            raise TypeError("NotificationItem read must be a bool")
        if not isinstance(self.icon, str) or not self.icon.strip():
            raise ValueError("NotificationItem icon must be a non-empty string")
        canonical_icon_name(self.icon)


@dataclass
class NotificationCenter(WidgetComponent):
    """A controlled notification list with selection and dismissal callbacks."""

    notifications: Sequence[NotificationItem] = ()
    title: str = "Notifications"
    height = LayoutDimension(320)
    on_select: Callable[[NotificationItem], None] | None = None
    on_dismiss: Callable[[NotificationItem], None] | None = None
    on_clear: Callable[[], None] | None = None

    def build(self):
        t = self.theme
        if (
            isinstance(self.height, bool)
            or not isinstance(self.height, (int, float))
            or not isfinite(self.height)
            or self.height <= 0
        ):
            raise ValueError("height must be a positive number")
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("title must be a non-empty string")
        if any(not isinstance(item, NotificationItem) for item in self.notifications):
            raise TypeError("notifications must contain NotificationItem instances")

        unread_count = sum(not item.read for item in self.notifications)
        header_items = [Text(self.title, role="title-small", weight="semibold", theme=t).build()]
        header_items[0].weight = 1
        if unread_count:
            header_items.append(Badge(str(unread_count), variant="primary", theme=t).build())
        if self.on_clear:
            header_items.append(
                _buttons.FilledTonalButton(
                    lambda: self.on_clear(),
                    'Clear',
                    content_padding=_buttons.PaddingValues.symmetric(horizontal=dp(12), vertical=dp(6)),
                    theme=t,
                )
            )
        header = _row(
            *header_items,
            spacing=t.space_2,
            padding=Insets.symmetric(horizontal=t.space_4, vertical=t.space_3),
            border_color=t.outline_variant,
            border_width=1,
        )

        rows = []
        for item in self.notifications:
            icon = LayoutNode.box(width=32, height=32, radius=16, background=t.primary_soft, accessibility_hidden=True)
            icon.paint_callback = lambda renderer, node, name=item.icon: paint_lucide_icon(
                renderer, name, node.bounds, t.primary, 17
            )
            content = LayoutNode.column(
                _row(
                    Text(item.title, role="label", weight="semibold" if not item.read else "medium", theme=t).build(),
                    Text(item.timestamp, role="caption", color=t.muted, theme=t).build(),
                    spacing=t.space_2,
                    cross_align=Alignment.CENTER,
                ),
                Text(item.message, role="body-small", color=t.muted, theme=t).build(),
                spacing=t.space_1,
                weight=1,
            )
            if self.on_select:
                _interactive(content, t, on_click=lambda _e=None, selected=item: self.on_select(selected))

            row_items = []
            if not item.read:
                dot = LayoutNode.box(width=7, height=7, radius=4, background=t.primary, accessibility_hidden=True)
                row_items.append(dot)
            else:
                row_items.append(LayoutNode.box(width=7, height=7, accessibility_hidden=True))
            row_items.extend((icon, content))
            if self.on_dismiss:
                dismiss = LayoutNode.box(
                    width=28,
                    height=28,
                    radius=14,
                    accessibility_role="button",
                    accessibility_label=f"Dismiss {item.title}",
                )
                dismiss.paint_callback = lambda renderer, node: paint_lucide_icon(
                    renderer, "x", node.bounds, t.muted, 16
                )
                _interactive(
                    dismiss,
                    t,
                    on_click=lambda _e=None, selected=item: self.on_dismiss(selected),
                )
                row_items.append(dismiss)

            rows.append(
                _row(
                    *row_items,
                    spacing=t.space_2,
                    padding=Insets.symmetric(horizontal=t.space_3, vertical=t.space_2),
                    background=t.surface_container_low if not item.read else t.surface,
                    border_color=t.outline_variant,
                    border_width=1,
                    radius=t.radius_medium,
                    accessibility_role="listitem",
                    accessibility_label=f"{item.title}: {item.message}",
                )
            )

        if not rows:
            rows.append(
                Text("You're all caught up", role="body", color=t.muted, align="center", theme=t).build()
            )
        list_node = LayoutNode.scroll(
            LayoutNode.column(*rows, spacing=t.space_2, padding=Insets.all(t.space_2)),
            scroll_axis="vertical",
            height=self.height,
            accessibility_role="list",
            accessibility_label="Notifications",
        )
        node = LayoutNode.column(
            header,
            list_node,
            spacing=0,
            background=t.surface,
            border_color=t.outline_variant,
            border_width=1,
            radius=t.radius_large,
            key=self.key,
            accessibility_role="region",
            accessibility_label=self.title,
        )
        return node


__all__ = ["NotificationCenter", "NotificationItem", "Timeline", "TimelineEvent"]
