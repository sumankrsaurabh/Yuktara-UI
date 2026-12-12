"""Data display primitives built from the shared surface and text system."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

from layout import Alignment, Insets, LayoutNode
from ._base import Component, _interactive, _row, _text_node
from ._catalog import component_type
from ._lucide import paint_lucide_icon
from .display import Text, _as_node


def _semantic_pair(t, variant: str):
    if variant in {"danger", "error"}:
        return t.danger, t.danger_soft
    if variant in {"success", "online"}:
        return t.success, t.success_soft
    if variant in {"warning", "pending", "away"}:
        return t.warning_text, t.warning_soft
    if variant in {"info"}:
        return t.info, t.info_soft
    if variant in {"neutral", "offline"}:
        return t.muted, t.surface_container
    return t.primary, t.primary_soft


@dataclass
class Badge(Component):
    title: str = ""
    variant: str = "primary"
    dot: bool = False
    label: str | None = None

    def build(self):
        t = self.theme
        text = self.label if self.label is not None else self.title
        fg, bg = _semantic_pair(t, self.variant)
        if not text:
            return self.apply_modifier(
                LayoutNode.box(
                    width=8, height=8, background=fg, radius=4,
                    key=self.key, accessibility_role="status", accessibility_label="Badge",
                )
            )
        items = []
        if self.dot:
            items.append(LayoutNode.box(width=6, height=6, background=fg, radius=3, accessibility_hidden=True))
        items.append(
            _text_node(
                str(text), color=fg, size=t.type_label_small,
                weight="semibold", font=t.font, wrap=False,
            )
        )
        node = _row(
            *items, spacing=5,
            padding=Insets.symmetric(vertical=3, horizontal=t.space_2),
            background=bg, radius=t.radius_pill, key=self.key,
            accessibility_role="status", accessibility_label=str(text),
        )
        return self.apply_modifier(node)


@dataclass
class StepProgress(Component):
    steps: Sequence[str] = ("Account", "Details", "Review")
    current: int = 1
    title: str | None = None

    def build(self):
        t = self.theme
        items = []
        for idx, step_label in enumerate(self.steps):
            done = idx < self.current
            active = idx == self.current
            if idx > 0:
                line = LayoutNode.box(
                    width=28, height=2, radius=1,
                    background=t.primary if done or active else t.outline_variant,
                )
                items.append(line)
            circle = LayoutNode.box(
                width=24, height=24, radius=12,
                background=t.primary if done else (t.primary_soft if active else t.surface),
                border_color=t.primary if (done or active) else t.outline_variant,
                border_width=0 if done else 1.5,
                accessibility_hidden=True,
            )
            if done:
                circle.paint_callback = lambda r, n: paint_lucide_icon(r, "check", n.bounds, t.on_primary, 14)
            else:
                num = _text_node(str(idx + 1), color=t.primary if active else t.muted,
                                 size=t.type_label_small, weight="semibold", font=t.font,
                                 align="center", vertical_align="center", wrap=False)
                circle.children.append(num)
                circle.align = Alignment.CENTER
            lbl = Text(str(step_label), role="label-small",
                       color=t.foreground if (done or active) else t.muted,
                       weight="semibold" if active else "normal", wrap=False, theme=t).build()
            items.append(_row(circle, lbl, spacing=6))
        return self.apply_modifier(
            _row(*items, spacing=8, key=self.key, accessibility_role="progressbar",
                 accessibility_label=self.title or "Progress steps",
                 accessibility_range_min=0, accessibility_range_max=len(self.steps),
                 accessibility_range_value=self.current)
        )


@dataclass
class DownloadProgress(Component):
    title: str = "package.zip"
    value: float = 64.0
    maximum: float = 100.0
    icon: str = "file-text"

    def build(self):
        t = self.theme
        pct = round(100 * max(0.0, min(1.0, self.value / max(1e-6, self.maximum))))
        ic = LayoutNode.box(width=24, height=24, accessibility_hidden=True)
        ic.paint_callback = lambda r, n: paint_lucide_icon(r, self.icon, n.bounds, t.primary, 18)
        top = _row(
            ic,
            Text(self.title, role="label", weight="semibold", wrap=False, theme=t).build(),
            LayoutNode.box(width=0, height=1, weight=1),
            Text(f"{pct}%", role="label-small", color=t.muted, weight="semibold", wrap=False, theme=t).build(),
            spacing=t.space_2,
        )
        bar = ProgressBar(value=self.value, maximum=self.maximum, label=self.title, theme=t).build()
        node = LayoutNode.column(
            top, bar, spacing=t.space_2, width=240,
            padding=Insets.all(t.space_3),
            background=t.surface, border_color=t.outline_variant, border_width=1,
            radius=t.radius_large, key=self.key,
            accessibility_role="progressbar", accessibility_label=self.title,
            accessibility_value=f"{pct}%",
        )
        node.shadow_elevation = 1
        return self.apply_modifier(node)


@dataclass
class UploadProgress(DownloadProgress):
    title: str = "assets.tar.gz"
    icon: str = "activity"


@dataclass
class DotBadge(Component):
    title: str = ""
    variant: str = "danger"
    size: float = 10.0

    def build(self):
        t = self.theme
        fg, _ = _semantic_pair(t, self.variant)
        node = LayoutNode.box(
            width=self.size, height=self.size, background=fg,
            border_color=t.surface, border_width=1.5,
            radius=self.size / 2, key=self.key,
            accessibility_role="status", accessibility_label=self.title or "Notification",
        )
        return self.apply_modifier(node)


@dataclass
class StepProgress(Component):
    steps: Sequence[str] = ("Account", "Details", "Review")
    current: int = 1
    title: str | None = None

    def build(self):
        t = self.theme
        items = []
        for idx, step_label in enumerate(self.steps):
            done = idx < self.current
            active = idx == self.current
            if idx > 0:
                line = LayoutNode.box(
                    width=28, height=2, radius=1,
                    background=t.primary if done or active else t.outline_variant,
                )
                items.append(line)
            circle = LayoutNode.box(
                width=24, height=24, radius=12,
                background=t.primary if done else (t.primary_soft if active else t.surface),
                border_color=t.primary if (done or active) else t.outline_variant,
                border_width=0 if done else 1.5,
                accessibility_hidden=True,
            )
            if done:
                circle.paint_callback = lambda r, n: paint_lucide_icon(r, "check", n.bounds, t.on_primary, 14)
            else:
                num = _text_node(str(idx + 1), color=t.primary if active else t.muted,
                                 size=t.type_label_small, weight="semibold", font=t.font,
                                 align="center", vertical_align="center", wrap=False)
                circle.children.append(num)
                circle.align = Alignment.CENTER
            lbl = Text(str(step_label), role="label-small",
                       color=t.foreground if (done or active) else t.muted,
                       weight="semibold" if active else "normal", wrap=False, theme=t).build()
            items.append(_row(circle, lbl, spacing=6))
        return self.apply_modifier(
            _row(*items, spacing=8, key=self.key, accessibility_role="progressbar",
                 accessibility_label=self.title or "Progress steps",
                 accessibility_range_min=0, accessibility_range_max=len(self.steps),
                 accessibility_range_value=self.current)
        )


@dataclass
class DownloadProgress(Component):
    title: str = "package.zip"
    value: float = 64.0
    maximum: float = 100.0
    icon: str = "file-text"

    def build(self):
        t = self.theme
        pct = round(100 * max(0.0, min(1.0, self.value / max(1e-6, self.maximum))))
        ic = LayoutNode.box(width=24, height=24, accessibility_hidden=True)
        ic.paint_callback = lambda r, n: paint_lucide_icon(r, self.icon, n.bounds, t.primary, 18)
        top = _row(
            ic,
            Text(self.title, role="label", weight="semibold", wrap=False, theme=t).build(),
            LayoutNode.box(width=0, height=1, weight=1),
            Text(f"{pct}%", role="label-small", color=t.muted, weight="semibold", wrap=False, theme=t).build(),
            spacing=t.space_2,
        )
        bar = ProgressBar(value=self.value, maximum=self.maximum, label=self.title, theme=t).build()
        node = LayoutNode.column(
            top, bar, spacing=t.space_2, width=240,
            padding=Insets.all(t.space_3),
            background=t.surface, border_color=t.outline_variant, border_width=1,
            radius=t.radius_large, key=self.key,
            accessibility_role="progressbar", accessibility_label=self.title,
            accessibility_value=f"{pct}%",
        )
        node.shadow_elevation = 1
        return self.apply_modifier(node)


@dataclass
class UploadProgress(DownloadProgress):
    title: str = "assets.tar.gz"
    icon: str = "activity"


@dataclass
class StatusIndicator(Badge):
    dot: bool = True


CountBadge = Badge
StatusBadge = StatusIndicator
NotificationIndicator = DotBadge
Tag = component_type("Tag", "chip", ("title", "variant"))
Pill = component_type("Pill", "chip", ("title", "variant"))
Ribbon = component_type("Ribbon", "status", ("title", "variant"))
TimelineIndicator = component_type("TimelineIndicator", "status", ("title", "variant"))
from .selection import Chip  # noqa: E402, F401


@dataclass
class CircularProgressIndicator(Component):
    value: float | None = None
    maximum: float = 100.0
    size: float = 36.0
    stroke_width: float = 3.5
    color: int | None = None
    label: str | None = None

    def build(self):
        t = self.theme
        fg = self.color or t.primary
        track_color = t.primary_soft
        fraction = None if self.value is None else max(0.0, min(1.0, self.value / max(1e-6, self.maximum)))
        node = LayoutNode.box(
            width=self.size, height=self.size, key=self.key,
            accessibility_role="progressbar",
            accessibility_label=self.label or "Loading",
            accessibility_value=f"{round(fraction * 100)}%" if fraction is not None else "Indeterminate",
        )
        if fraction is None:
            try:
                from compose.animations import LocalAnimationClock
                clock = LocalAnimationClock.current
                if not clock.reduced_motion:
                    def _spin(dt, target=node):
                        target._spinner_phase = (target._spinner_phase + dt * 1.1) % 1.0
                        return True
                    clock.register(_spin)
            except Exception:
                pass
        def paint(r, target):
            b = target.bounds
            cx, cy = b.x + b.width / 2, b.y + b.height / 2
            rad = max(2.0, min(b.width, b.height) / 2 - self.stroke_width)
            r.draw_circle(cx, cy, rad, track_color, stroke_width=self.stroke_width)
            sweep = 360.0 * fraction if fraction is not None else 240.0
            start = -90.0 if fraction is not None else (-90.0 + target._spinner_phase * 360.0)
            r.draw_arc(cx, cy, rad, start, sweep, fg, stroke_width=self.stroke_width)
        node.paint_callback = paint
        return self.apply_modifier(node)


@dataclass
class StepProgress(Component):
    steps: Sequence[str] = ("Account", "Details", "Review")
    current: int = 1
    title: str | None = None

    def build(self):
        t = self.theme
        items = []
        for idx, step_label in enumerate(self.steps):
            done = idx < self.current
            active = idx == self.current
            if idx > 0:
                line = LayoutNode.box(
                    width=28, height=2, radius=1,
                    background=t.primary if done or active else t.outline_variant,
                )
                items.append(line)
            circle = LayoutNode.box(
                width=24, height=24, radius=12,
                background=t.primary if done else (t.primary_soft if active else t.surface),
                border_color=t.primary if (done or active) else t.outline_variant,
                border_width=0 if done else 1.5,
                accessibility_hidden=True,
            )
            if done:
                circle.paint_callback = lambda r, n: paint_lucide_icon(r, "check", n.bounds, t.on_primary, 14)
            else:
                num = _text_node(str(idx + 1), color=t.primary if active else t.muted,
                                 size=t.type_label_small, weight="semibold", font=t.font,
                                 align="center", vertical_align="center", wrap=False)
                circle.children.append(num)
                circle.align = Alignment.CENTER
            lbl = Text(str(step_label), role="label-small",
                       color=t.foreground if (done or active) else t.muted,
                       weight="semibold" if active else "normal", wrap=False, theme=t).build()
            items.append(_row(circle, lbl, spacing=6))
        return self.apply_modifier(
            _row(*items, spacing=8, key=self.key, accessibility_role="progressbar",
                 accessibility_label=self.title or "Progress steps",
                 accessibility_range_min=0, accessibility_range_max=len(self.steps),
                 accessibility_range_value=self.current)
        )


@dataclass
class DownloadProgress(Component):
    title: str = "package.zip"
    value: float = 64.0
    maximum: float = 100.0
    icon: str = "file-text"

    def build(self):
        t = self.theme
        pct = round(100 * max(0.0, min(1.0, self.value / max(1e-6, self.maximum))))
        ic = LayoutNode.box(width=24, height=24, accessibility_hidden=True)
        ic.paint_callback = lambda r, n: paint_lucide_icon(r, self.icon, n.bounds, t.primary, 18)
        top = _row(
            ic,
            Text(self.title, role="label", weight="semibold", wrap=False, theme=t).build(),
            LayoutNode.box(width=0, height=1, weight=1),
            Text(f"{pct}%", role="label-small", color=t.muted, weight="semibold", wrap=False, theme=t).build(),
            spacing=t.space_2,
        )
        bar = ProgressBar(value=self.value, maximum=self.maximum, label=self.title, theme=t).build()
        node = LayoutNode.column(
            top, bar, spacing=t.space_2, width=240,
            padding=Insets.all(t.space_3),
            background=t.surface, border_color=t.outline_variant, border_width=1,
            radius=t.radius_large, key=self.key,
            accessibility_role="progressbar", accessibility_label=self.title,
            accessibility_value=f"{pct}%",
        )
        node.shadow_elevation = 1
        return self.apply_modifier(node)


@dataclass
class UploadProgress(DownloadProgress):
    title: str = "assets.tar.gz"
    icon: str = "activity"


ProgressRing = CircularProgressIndicator
Spinner = CircularProgressIndicator


@dataclass
class Skeleton(Component):
    width: float | str = 200
    height: float = 16
    radius: float | None = None
    title: str | None = None

    def build(self):
        t = self.theme
        node = LayoutNode.box(
            width=self.width, height=self.height,
            background=t.surface_container_high,
            radius=t.radius_small if self.radius is None else self.radius,
            key=self.key, accessibility_hidden=True,
        )
        return self.apply_modifier(node)


@dataclass
class StepProgress(Component):
    steps: Sequence[str] = ("Account", "Details", "Review")
    current: int = 1
    title: str | None = None

    def build(self):
        t = self.theme
        items = []
        for idx, step_label in enumerate(self.steps):
            done = idx < self.current
            active = idx == self.current
            if idx > 0:
                line = LayoutNode.box(
                    width=28, height=2, radius=1,
                    background=t.primary if done or active else t.outline_variant,
                )
                items.append(line)
            circle = LayoutNode.box(
                width=24, height=24, radius=12,
                background=t.primary if done else (t.primary_soft if active else t.surface),
                border_color=t.primary if (done or active) else t.outline_variant,
                border_width=0 if done else 1.5,
                accessibility_hidden=True,
            )
            if done:
                circle.paint_callback = lambda r, n: paint_lucide_icon(r, "check", n.bounds, t.on_primary, 14)
            else:
                num = _text_node(str(idx + 1), color=t.primary if active else t.muted,
                                 size=t.type_label_small, weight="semibold", font=t.font,
                                 align="center", vertical_align="center", wrap=False)
                circle.children.append(num)
                circle.align = Alignment.CENTER
            lbl = Text(str(step_label), role="label-small",
                       color=t.foreground if (done or active) else t.muted,
                       weight="semibold" if active else "normal", wrap=False, theme=t).build()
            items.append(_row(circle, lbl, spacing=6))
        return self.apply_modifier(
            _row(*items, spacing=8, key=self.key, accessibility_role="progressbar",
                 accessibility_label=self.title or "Progress steps",
                 accessibility_range_min=0, accessibility_range_max=len(self.steps),
                 accessibility_range_value=self.current)
        )


@dataclass
class DownloadProgress(Component):
    title: str = "package.zip"
    value: float = 64.0
    maximum: float = 100.0
    icon: str = "file-text"

    def build(self):
        t = self.theme
        pct = round(100 * max(0.0, min(1.0, self.value / max(1e-6, self.maximum))))
        ic = LayoutNode.box(width=24, height=24, accessibility_hidden=True)
        ic.paint_callback = lambda r, n: paint_lucide_icon(r, self.icon, n.bounds, t.primary, 18)
        top = _row(
            ic,
            Text(self.title, role="label", weight="semibold", wrap=False, theme=t).build(),
            LayoutNode.box(width=0, height=1, weight=1),
            Text(f"{pct}%", role="label-small", color=t.muted, weight="semibold", wrap=False, theme=t).build(),
            spacing=t.space_2,
        )
        bar = ProgressBar(value=self.value, maximum=self.maximum, label=self.title, theme=t).build()
        node = LayoutNode.column(
            top, bar, spacing=t.space_2, width=240,
            padding=Insets.all(t.space_3),
            background=t.surface, border_color=t.outline_variant, border_width=1,
            radius=t.radius_large, key=self.key,
            accessibility_role="progressbar", accessibility_label=self.title,
            accessibility_value=f"{pct}%",
        )
        node.shadow_elevation = 1
        return self.apply_modifier(node)


@dataclass
class UploadProgress(DownloadProgress):
    title: str = "assets.tar.gz"
    icon: str = "activity"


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
        fill = LayoutNode.box(width=f"{fraction * 100}%", height=8,
                              radius=4, background=self.color or t.primary)
        remainder = LayoutNode.box(width=f"{(1 - fraction) * 100}%", height=8,
                                   radius=4, background=None)
        track = LayoutNode.row(
            fill,
            remainder,
            height=8,
            radius=4,
            background=t.primary_soft,
            key=self.key,
            accessibility_role="progressbar",
            accessibility_label=self.label,
            accessibility_value=f"{round(fraction * 100)}%",
            accessibility_range_min=0,
            accessibility_range_max=self.maximum,
            accessibility_range_value=self.value,
        )
        return self.apply_modifier(track)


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
        t = self.theme
        chevron = LayoutNode.box(width=20, height=20, accessibility_hidden=True)
        chevron.paint_callback = lambda r, n: paint_lucide_icon(
            r, "chevron-up" if self.expanded else "chevron-down", n.bounds, t.muted, 18
        )
        label = Text(self.title, weight="medium", theme=t).build()
        label.weight = 1
        header = LayoutNode.row(
            label, chevron,
            spacing=t.space_2,
            padding=Insets.symmetric(horizontal=t.space_3, vertical=t.space_2),
            min_height=44,
            background=t.surface_container_low,
            border_color=t.outline_variant,
            border_width=1,
            radius=t.radius_medium,
            accessibility_role="button",
            accessibility_label=self.title,
            accessibility_expanded=self.expanded,
        )

        def toggle(_e=None):
            self.expanded = not self.expanded
            header.accessibility_expanded = self.expanded

        _interactive(header, t, on_click=toggle)
        body = (
            LayoutNode.column(_as_node(self.content), spacing=0, padding=Insets.all(t.space_3))
            if self.expanded else LayoutNode.column()
        )
        return self.apply_modifier(LayoutNode.column(header, body, spacing=t.space_1, key=self.key))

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
