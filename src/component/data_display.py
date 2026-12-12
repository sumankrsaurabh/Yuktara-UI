"""Data display primitives built from the shared surface and text system."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from layout import Insets, LayoutNode
from ._base import Component
from ._catalog import component_type
from ._base import _row
from .display import Text, _as_node

Badge = component_type("Badge", "badge", ("title", "variant"))
Chip = component_type("Chip", "chip", ("title", "variant"))
StatusIndicator = component_type("StatusIndicator", "status", ("title", "variant"))
DotBadge = component_type("DotBadge", "dot_badge", ("title", "variant"))
CountBadge = component_type("CountBadge", "badge", ("title", "variant"))
StatusBadge = component_type("StatusBadge", "status", ("title", "variant"))
NotificationIndicator = component_type("NotificationIndicator", "dot_badge", ("title", "variant"))
Tag = component_type("Tag", "chip", ("title", "variant"))
Pill = component_type("Pill", "chip", ("title", "variant"))
Ribbon = component_type("Ribbon", "status", ("title", "variant"))
TimelineIndicator = component_type("TimelineIndicator", "status", ("title", "variant"))


@dataclass
class ProgressBar(Component):
    value: float = 0
    maximum: float = 100
    label: str | None = None
    color: int | None = None

    def __post_init__(self):
        super().__post_init__()
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float)):
            raise TypeError("value must be a number")
        if isinstance(self.maximum, bool) or not isinstance(self.maximum, (int, float)) or self.maximum <= 0:
            raise ValueError("maximum must be a positive number")
        if self.value < 0 or self.value > self.maximum:
            raise ValueError("value must be within 0 and maximum")

    def build(self):
        t = self.theme
        if isinstance(self.maximum, bool) or not isinstance(self.maximum, (int, float)) or self.maximum <= 0:
            raise ValueError("maximum must be a positive number")
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float)):
            raise ValueError("value must be a number")
        fraction = 0 if self.maximum <= 0 else max(0, min(1, self.value / self.maximum))
        fill = LayoutNode.box(width=f"{fraction * 100}%", height=6,
                              radius=3, background=self.color or t.primary)
        remainder = LayoutNode.box(width=f"{(1 - fraction) * 100}%", height=6,
                                   radius=3, background=None)
        track = LayoutNode.row(
            fill,
            remainder,
            height=6,
            radius=3,
            background=t.primary_soft,
            key=self.key,
            accessibility_role="progressbar",
            accessibility_label=self.label,
            accessibility_value=f"{round(fraction * 100)}%",
            accessibility_range_min=0,
            accessibility_range_max=self.maximum,
            accessibility_range_value=self.value,
        )
        return track


@dataclass
class ScrollView(Component):
    child: Any = None
    axis: str = "vertical"
    height: float | None = None

    def __post_init__(self):
        super().__post_init__()
        if self.axis not in {"vertical","horizontal"}:
            raise ValueError("axis must be vertical or horizontal")

    def build(self):
        if self.axis not in {"vertical","horizontal"}:
            raise ValueError("axis must be vertical or horizontal")
        return LayoutNode.scroll(_as_node(self.child), scroll_axis=self.axis, height=self.height, key=self.key)


@dataclass
class AccordionItem(Component):
    title: str
    content: Any = None
    expanded: bool = False

    def build(self):
        t=self.theme
        chevron=LayoutNode.box(width=16,height=16,
                               paint_callback=lambda r,n: r.draw_text("v",n.bounds.x,n.bounds.y+t.type_body_medium,
                                                                       color=t.foreground,font=t.font))
        label=Text(self.title,theme=t).build()
        header=LayoutNode.row(label,chevron,spacing=t.space_2,padding=Insets.all(t.space_2),
                              background=t.surface_container,radius=t.radius_small,
                              accessibility_role="button",accessibility_label=self.title)
        header.paint_callback=None
        header.children[0].paint_callback=lambda r,n: r.draw_svg(
            '<svg viewBox="0 0 24 24"><path d="M6 9l6 6 6-6"/></svg>',
            n.bounds.x,n.bounds.y,n.bounds.width,n.bounds.height,color=t.foreground)
        def toggle(_e=None):
            self.expanded=not self.expanded
            chevron.paint_callback=lambda r,n: r.draw_svg(
                '<svg viewBox="0 0 24 24"><path d="M6 9l6 6 6-6"/></svg>',
                n.bounds.x,n.bounds.y,n.bounds.width,n.bounds.height,color=t.foreground)
        header.on_click=toggle
        body=LayoutNode.column(_as_node(self.content),spacing=0,padding=Insets.all(t.space_2)) if self.expanded else LayoutNode.column()
        return LayoutNode.column(header,body,spacing=0)

@dataclass
class Accordion(Component):
    items: Sequence[Any]=()

    def build(self):
        return LayoutNode.column(*[_as_node(item) for item in self.items],
                                 spacing=self.theme.space_2, key=self.key,
                                 accessibility_role="group")

@dataclass
class DataTable(Component):
    columns: tuple[str,...] = ()
    rows: tuple[tuple[Any,...],...] = ()

    def build(self):
        t=self.theme
        header=LayoutNode.row(*[
            Text(str(col), role="label", weight="semibold", theme=t).build()
            for col in self.columns
        ], spacing=0, padding=Insets.all(8), background=t.surface_container,
           radius=t.radius_small-1, weight=1)
        body=[]
        for index,row in enumerate(self.rows):
            body_row=LayoutNode.row(*[
                Text(str(value), theme=t).build()
                for value in row
            ], spacing=0, padding=Insets.all(8),
               radius=0, weight=1,
               border_width=0,
               background=t.surface_container_low if index%2 else t.surface)
            body_row.radius=t.radius_small-1 if index in {0,len(self.rows)-1} else 0
            body_row.border_width=0
            for cell in body_row.children:
                cell.background=body_row.background
            if index < len(self.rows)-1:
                body_row.paint_callback=lambda renderer,target: renderer.draw_rect(
                    target.bounds.x,target.bounds.bottom-1,target.bounds.width-2,1,t.outline_variant
                )
            body.append(body_row)
        table=LayoutNode.column(header,*body, spacing=0, padding=Insets.all(1),
                                background=t.surface_container_low,
                                border_color=t.outline_variant,border_width=1,
                                radius=t.radius_small,
                                key=self.key, accessibility_role="table")
        return table

__all__ = ["Accordion", "AccordionItem", "Badge", "Chip", "CountBadge", "DataTable", "DotBadge", "NotificationIndicator", "Pill", "ProgressBar", "Ribbon", "ScrollView", "StatusBadge", "StatusIndicator", "Tag", "TimelineIndicator"]
