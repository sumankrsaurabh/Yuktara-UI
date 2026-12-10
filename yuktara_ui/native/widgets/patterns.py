"""Reusable interface patterns built from Yuktara's native primitives."""
from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite
from typing import Callable, Sequence

from ..composition_local import LocalTheme
from ..layout import Alignment, Insets, LayoutNode, MainAxisAlignment, Size
from ..theme import NativeTheme
from ._base import _node, _text_node
from ._lucide import canonical_icon_name, lucide_icon_node, lucide_svg
from .buttons import Button, IconButton


def _check_theme(theme: NativeTheme) -> None:
    if not isinstance(theme, NativeTheme):
        raise TypeError("theme must be a NativeTheme instance")


@dataclass
class Breadcrumbs:
    """Accessible hierarchical navigation with an optional current page."""
    items: Sequence[str]
    on_navigate: Callable[[int], None] | None = None
    separator: str = "chevron-right"
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        self.items = tuple(self.items)
        if not self.items or any(not isinstance(item, str) or not item.strip() for item in self.items):
            raise ValueError("Breadcrumbs items must contain non-empty labels")
        if self.on_navigate is not None and not callable(self.on_navigate):
            raise TypeError("on_navigate must be callable or None")
        canonical_icon_name(self.separator)
        _check_theme(self.theme)

    def build(self) -> LayoutNode:
        children = []
        last_index = len(self.items) - 1
        for index, item in enumerate(self.items):
            current = index == last_index
            crumb = _text_node(
                item,
                color=self.theme.on_surface if current else self.theme.primary,
                size=self.theme.type_label_large,
                weight="medium" if current else "normal",
                font=self.theme.font,
                padding=Insets.symmetric(vertical=self.theme.space_3),
                vertical_align="center",
                wrap=False,
                role="text" if current or self.on_navigate is None else "link",
                label=item,
                selected=current,
                on_click=(
                    None if current or self.on_navigate is None
                    else lambda _event=None, page=index: self.on_navigate(page)
                ),
            )
            if not current and self.on_navigate is not None:
                crumb.min_height = self.theme.minimum_touch_target
                crumb.min_width = self.theme.minimum_touch_target
            children.append(crumb)
            if not current:
                children.append(lucide_icon_node(
                    self.separator, self.theme.rules.icon_sm, self.theme.muted
                ))
        node = LayoutNode.row(
            *children,
            spacing=self.theme.space_2,
            cross_align=Alignment.CENTER,
            key=self.key,
            accessibility_role="navigation",
            accessibility_label="Breadcrumb",
        )
        return node


@dataclass
class Pagination:
    """Compact page navigation with bounded page buttons and change callbacks."""
    page: int
    page_count: int
    on_change: Callable[[int], None] | None = None
    visible_pages: int = 5
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        for name, value in (("page", self.page), ("page_count", self.page_count),
                            ("visible_pages", self.visible_pages)):
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError(f"{name} must be an integer")
        if self.page_count < 1 or not 1 <= self.page <= self.page_count:
            raise ValueError("page must be between 1 and page_count")
        if self.visible_pages < 1:
            raise ValueError("visible_pages must be positive")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("on_change must be callable or None")
        _check_theme(self.theme)

    def _select(self, page: int) -> None:
        if page != self.page and self.on_change is not None:
            self.on_change(page)

    def build(self) -> LayoutNode:
        half = self.visible_pages // 2
        start = max(1, self.page - half)
        end = min(self.page_count, start + self.visible_pages - 1)
        start = max(1, end - self.visible_pages + 1)
        buttons = [
            Button(
                "Previous",
                variant="outline",
                size="small",
                disabled=self.page == 1,
                on_click=lambda _event=None: self._select(self.page - 1),
                theme=self.theme,
            ).build()
        ]
        for page in range(start, end + 1):
            buttons.append(Button(
                str(page),
                variant="primary" if page == self.page else "ghost",
                size="small",
                accessibility_hint=f"Page {page} of {self.page_count}",
                on_click=lambda _event=None, selected=page: self._select(selected),
                theme=self.theme,
            ).build())
        buttons.append(Button(
            "Next",
            variant="outline",
            size="small",
            disabled=self.page == self.page_count,
            on_click=lambda _event=None: self._select(self.page + 1),
            theme=self.theme,
        ).build())
        return LayoutNode.row(
            *buttons,
            spacing=self.theme.space_1,
            cross_align=Alignment.CENTER,
            key=self.key,
            accessibility_role="navigation",
            accessibility_label=f"Pagination, page {self.page} of {self.page_count}",
        )


@dataclass
class Skeleton:
    """Non-interactive loading placeholder with a stable reserved size."""
    width: float
    height: float
    radius: float | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        for name, value in (("width", self.width), ("height", self.height)):
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError(f"Skeleton {name} must be a finite positive number")
            if not isfinite(float(value)) or value <= 0:
                raise ValueError(f"Skeleton {name} must be a finite positive number")
        if self.radius is not None and (
            isinstance(self.radius, bool) or not isinstance(self.radius, (int, float))
            or not isfinite(float(self.radius)) or self.radius < 0
        ):
            raise ValueError("Skeleton radius must be finite and non-negative")
        _check_theme(self.theme)

    def build(self) -> LayoutNode:
        return LayoutNode.box(
            width=self.width,
            height=self.height,
            min_width=self.width,
            min_height=self.height,
            intrinsic_size=Size(self.width, self.height),
            background=self.theme.surface_container_high,
            radius=self.theme.radius_small if self.radius is None else self.radius,
            key=self.key,
            accessibility_hidden=True,
        )


@dataclass
class EmptyState:
    """Helpful no-content state with optional vector icon and primary action."""
    title: str
    description: str | None = None
    icon: str | None = None
    action: object | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("EmptyState title must be a non-empty string")
        if self.description is not None and not isinstance(self.description, str):
            raise TypeError("EmptyState description must be a string or None")
        if self.icon is not None and (not isinstance(self.icon, str) or not self.icon):
            raise ValueError("EmptyState icon must be a non-empty string or None")
        if self.icon is not None:
            canonical_icon_name(self.icon)
        if self.action is not None and not (
            isinstance(self.action, LayoutNode)
            or callable(getattr(self.action, "build", None))
        ):
            raise TypeError("EmptyState action must be a widget or LayoutNode")
        _check_theme(self.theme)

    def build(self) -> LayoutNode:
        children = []
        if self.icon is not None:
            children.append(lucide_icon_node(
                self.icon, self.theme.rules.icon_xl, self.theme.primary
            ))
        children.append(_text_node(
            self.title,
            color=self.theme.on_surface,
            size=self.theme.type_title_large,
            weight="semibold",
            font=self.theme.font,
            align="center",
            role="heading",
        ))
        if self.description:
            children.append(_text_node(
                self.description,
                color=self.theme.muted,
                size=self.theme.type_body_medium,
                font=self.theme.font,
                align="center",
                role="text",
            ))
        if self.action is not None:
            children.append(_node(self.action))
        return LayoutNode.column(
            *children,
            spacing=self.theme.space_3,
            padding=Insets.symmetric(horizontal=self.theme.space_5, vertical=self.theme.space_4),
            cross_align=Alignment.CENTER,
            main_align=MainAxisAlignment.CENTER,
            key=self.key,
            accessibility_role="status",
            accessibility_label=self.title,
        )


@dataclass
class MetricCard:
    """Compact KPI surface showing a label, prominent value and optional context."""
    label: str
    value: str | int | float
    supporting_text: str | None = None
    icon: str | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("MetricCard label must be a non-empty string")
        if isinstance(self.value, bool) or not isinstance(self.value, (str, int, float)):
            raise TypeError("MetricCard value must be text or a number")
        if isinstance(self.value, float) and not isfinite(self.value):
            raise ValueError("MetricCard value must be finite")
        if self.supporting_text is not None and not isinstance(self.supporting_text, str):
            raise TypeError("supporting_text must be a string or None")
        if self.icon is not None and (not isinstance(self.icon, str) or not self.icon):
            raise ValueError("MetricCard icon must be a non-empty string or None")
        if self.icon is not None:
            canonical_icon_name(self.icon)
        _check_theme(self.theme)

    def build(self) -> LayoutNode:
        header = [_text_node(
            self.label,
            color=self.theme.muted,
            size=self.theme.type_label_large,
            font=self.theme.font,
            role="text",
        )]
        if self.icon:
            header.append(lucide_icon_node(
                self.icon, self.theme.rules.icon_md, self.theme.primary
            ))
        children = [LayoutNode.row(
            *header,
            main_align=MainAxisAlignment.SPACE_BETWEEN,
            cross_align=Alignment.CENTER,
        ), _text_node(
            str(self.value),
            color=self.theme.on_surface,
            size=self.theme.type_headline_medium,
            weight="semibold",
            font=self.theme.font,
            role="text",
            value=str(self.value),
        )]
        if self.supporting_text:
            children.append(_text_node(
                self.supporting_text,
                color=self.theme.muted,
                size=self.theme.type_label_medium,
                font=self.theme.font,
                role="text",
            ))
        return LayoutNode.column(
            *children,
            spacing=self.theme.space_2,
            padding=self.theme.space_4,
            background=self.theme.surface_container_low,
            radius=self.theme.radius_medium,
            border_color=self.theme.outline_variant,
            border_width=1,
            key=self.key,
            accessibility_role="group",
            accessibility_label=f"{self.label}: {self.value}",
        )


@dataclass
class StatusIndicator:
    """Textual status with a semantic color and optional descriptive label."""
    label: str
    status: str = "neutral"
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    COLORS = frozenset({"success", "warning", "danger", "info", "neutral"})

    def __post_init__(self):
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("StatusIndicator label must be a non-empty string")
        if self.status not in self.COLORS:
            raise ValueError(f"Unsupported status: {self.status}")
        _check_theme(self.theme)

    def build(self) -> LayoutNode:
        color = {
            "success": self.theme.success,
            "warning": self.theme.warning,
            "danger": self.theme.danger,
            "info": self.theme.info,
            "neutral": self.theme.muted,
        }[self.status]

        def paint(renderer, node):
            draw_circle = getattr(renderer, "draw_circle", None)
            if callable(draw_circle):
                draw_circle(
                    node.bounds.x + 5,
                    node.bounds.y + node.bounds.height / 2,
                    4,
                    color,
                )

        node = _text_node(
            self.label,
            color=self.theme.on_surface,
            size=self.theme.type_label_large,
            font=self.theme.font,
            padding=Insets(left=self.theme.space_4),
            role="status",
            label=self.label,
            value=self.status,
            key=self.key,
        )
        node.paint_callback = paint
        return node


@dataclass
class Callout:
    """Persistent semantic message surface with optional dismissal."""
    title: str
    description: str | None = None
    intent: str = "info"
    on_dismiss: Callable[[], None] | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    INTENTS = frozenset({"info", "success", "warning", "danger"})

    def __post_init__(self):
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("Callout title must be a non-empty string")
        if self.description is not None and not isinstance(self.description, str):
            raise TypeError("Callout description must be a string or None")
        if self.intent not in self.INTENTS:
            raise ValueError(f"Unsupported Callout intent: {self.intent}")
        if self.on_dismiss is not None and not callable(self.on_dismiss):
            raise TypeError("on_dismiss must be callable or None")
        _check_theme(self.theme)

    def build(self) -> LayoutNode:
        t = self.theme
        colors = {
            "info": (t.info, t.info_soft, "info", "status"),
            "success": (t.success, t.success_soft, "circle-check", "status"),
            "warning": (t.warning_text, t.warning_soft, "triangle-alert", "status"),
            "danger": (t.danger, t.danger_soft, "circle-x", "alert"),
        }
        accent, background, icon, role = colors[self.intent]
        content = [_text_node(
            self.title,
            color=accent,
            size=t.type_label_large,
            weight="semibold",
            font=t.font,
            role="heading",
        )]
        if self.description:
            content.append(_text_node(
                self.description,
                color=t.on_surface,
                size=t.type_body_small,
                font=t.font,
                role="text",
            ))
        children = [
            lucide_icon_node(icon, t.rules.icon_md, accent),
            LayoutNode.column(*content, spacing=t.space_1, weight=1),
        ]
        if self.on_dismiss is not None:
            children.append(IconButton(
                "x", "Dismiss message", on_click=lambda _event=None: self.on_dismiss(),
                theme=t,
            ).build())
        return LayoutNode.row(
            *children,
            spacing=t.space_3,
            padding=Insets.symmetric(horizontal=t.space_4, vertical=t.space_3),
            background=background,
            radius=t.radius_medium,
            key=self.key,
            accessibility_role=role,
            accessibility_label=self.title,
        )


@dataclass
class ProgressSteps:
    """Horizontal multi-step progress indicator with selectable step labels."""
    steps: Sequence[str]
    current: int = 0
    on_change: Callable[[int], None] | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        self.steps = tuple(self.steps)
        if not self.steps or any(not isinstance(step, str) or not step.strip() for step in self.steps):
            raise ValueError("ProgressSteps requires non-empty step labels")
        if isinstance(self.current, bool) or not isinstance(self.current, int):
            raise TypeError("ProgressSteps current must be an integer")
        if not 0 <= self.current < len(self.steps):
            raise ValueError("ProgressSteps current must identify an existing step")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("on_change must be callable or None")
        _check_theme(self.theme)

    def build(self) -> LayoutNode:
        t = self.theme
        step_nodes = []
        for index, label in enumerate(self.steps):
            complete = index < self.current
            active = index == self.current
            color = t.primary if complete or active else t.outline_variant
            visual_indicator = LayoutNode.box(
                _text_node(
                    str(index + 1),
                    color=t.on_primary if complete or active else t.muted,
                    size=t.type_label_medium,
                    weight="medium",
                    font=t.font,
                    align="center",
                    vertical_align="center",
                ),
                width=32,
                height=32,
                min_width=32,
                min_height=32,
                background=color,
                radius=t.radius_pill,
                align=Alignment.CENTER,
            )
            indicator = LayoutNode.box(
                visual_indicator,
                width=t.minimum_touch_target,
                height=t.minimum_touch_target,
                min_width=t.minimum_touch_target,
                min_height=t.minimum_touch_target,
                align=Alignment.CENTER,
                accessibility_role="button" if self.on_change is not None else "image",
                accessibility_label=label,
                accessibility_value="complete" if complete else (
                    "current" if active else "upcoming"
                ),
                accessibility_selected=active,
                on_click=(
                    None if self.on_change is None
                    else lambda _event=None, selected=index: self.on_change(selected)
                ),
            )

            def paint_indicator(renderer, node, done=complete, fg=t.on_primary):
                if done:
                    renderer.draw_svg(
                        lucide_svg("check"), node.bounds.x + 8, node.bounds.y + 8,
                        16, 16, color=fg,
                    )

            visual_indicator.paint_callback = paint_indicator
            caption = _text_node(
                label,
                color=t.on_surface if active else t.muted,
                size=t.type_label_medium,
                weight="medium" if active else "normal",
                font=t.font,
                align="center",
                role="text",
                selected=active,
            )
            step_nodes.append(LayoutNode.column(
                indicator,
                caption,
                spacing=t.space_1,
                cross_align=Alignment.CENTER,
                weight=1,
                accessibility_role="group",
                accessibility_label=label,
            ))
        root = LayoutNode.row(
            *step_nodes,
            spacing=t.space_2,
            cross_align=Alignment.START,
            key=self.key,
            accessibility_role="group",
            accessibility_label=f"Step {self.current + 1} of {len(self.steps)}",
        )

        def paint_connectors(renderer, node):
            draw_line = getattr(renderer, "draw_line", None)
            if not callable(draw_line):
                return
            for left, right in zip(node.children, node.children[1:]):
                first = left.children[0].children[0].bounds
                second = right.children[0].children[0].bounds
                draw_line(
                    first.right,
                    first.y + first.height / 2,
                    second.x,
                    second.y + second.height / 2,
                    t.primary if left.children[0].accessibility_value == "complete"
                    else t.outline_variant,
                    stroke_width=2,
                )

        root.paint_callback = paint_connectors
        return root


@dataclass
class KeyValueList:
    """Aligned definition list for concise metadata and read-only details."""
    items: Sequence[tuple[str, object]]
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        self.items = tuple(self.items)
        if not self.items:
            raise ValueError("KeyValueList requires at least one item")
        for item in self.items:
            if not isinstance(item, (tuple, list)) or len(item) != 2:
                raise ValueError("KeyValueList items must be (label, value) pairs")
            label, value = item
            if not isinstance(label, str) or not label.strip():
                raise ValueError("KeyValueList labels must be non-empty strings")
            if not isinstance(value, (str, int, float)) or isinstance(value, bool):
                raise TypeError("KeyValueList values must be text or numbers")
            if isinstance(value, float) and not isfinite(value):
                raise ValueError("KeyValueList values must be finite")
        _check_theme(self.theme)

    def build(self) -> LayoutNode:
        t = self.theme
        rows = []
        for label, value in self.items:
            value_text = str(value)
            rows.append(LayoutNode.row(
                _text_node(
                    label, color=t.muted, size=t.type_body_small,
                    font=t.font, role="term", label=label,
                ),
                _text_node(
                    value_text, color=t.on_surface, size=t.type_body_small,
                    weight="medium", font=t.font, role="definition",
                    value=value_text,
                ),
                spacing=t.space_3,
                cross_align=Alignment.CENTER,
                main_align=MainAxisAlignment.SPACE_BETWEEN,
            ))
        return LayoutNode.column(
            *rows,
            spacing=t.space_2,
            key=self.key,
            accessibility_role="list",
            accessibility_label="Details",
        )
