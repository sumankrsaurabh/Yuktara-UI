"""Data display, feedback, disclosure, and scrollable container widgets."""
from __future__ import annotations

from ..composition_local import LocalTheme

from dataclasses import dataclass, field
from math import isfinite
from typing import Callable, Sequence

from ..design_rules import LayoutRules
from ..layout import Alignment, Insets, LayoutNode, Size
from ..theme import NativeTheme
from ..colors import Color, apply_state_layer
from ._base import _node, _text_node
from ._keycodes import _ACTIVATE_KEYS, _KEY_DOWN, _KEY_LEFT, _KEY_PAGE_DOWN, _KEY_PAGE_UP, _KEY_RIGHT, _KEY_UP, _unmodified
from ._lucide import lucide_icon_node


def _rules(theme: NativeTheme) -> LayoutRules:
    if not isinstance(theme, NativeTheme):
        raise TypeError("theme must be a NativeTheme instance")
    return getattr(theme, "rules", LayoutRules())


def _positive_number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite positive number")
    result = float(value)
    if not isfinite(result) or result <= 0:
        raise ValueError(f"{name} must be a finite positive number")
    return result


def _state_layer_argb(base: int, content: int, state: str) -> int:
    def color(value: int) -> Color:
        return Color(
            (value >> 16) & 0xFF,
            (value >> 8) & 0xFF,
            value & 0xFF,
            (value >> 24) & 0xFF,
        )

    return apply_state_layer(color(base), color(content), state).to_argb()


def _attach_activate_key(node: LayoutNode, callback: Callable[[], None] | None) -> None:
    if callback is None:
        return

    def key_down(event) -> bool:
        key = getattr(event, "key", None)
        code = getattr(key, "keycode", key)
        mod = int(getattr(key, "mod", getattr(event, "mod", 0)) or 0)
        if code in _ACTIVATE_KEYS and _unmodified(mod):
            callback()
            return True
        return False

    node.on_key_down = key_down


def _paint_table_edge(
    *,
    square_top: bool = False,
    square_bottom: bool = False,
    separator_color: int | None = None,
) -> Callable:
    def paint(renderer, node: LayoutNode) -> None:
        draw_rect = getattr(renderer, "draw_rect", None)
        if not callable(draw_rect) or node.bounds.width <= 0 or node.bounds.height <= 0:
            return

        radius = min(node.radius, node.bounds.height / 2)
        if square_top and radius > 0:
            draw_rect(
                node.bounds.x,
                node.bounds.y,
                node.bounds.width,
                radius,
                node.background,
            )
        if square_bottom and radius > 0:
            draw_rect(
                node.bounds.x,
                node.bounds.bottom - radius,
                node.bounds.width,
                radius,
                node.background,
            )
        if separator_color is not None:
            draw_rect(
                node.bounds.x,
                node.bounds.bottom - 1.0,
                node.bounds.width,
                1.0,
                separator_color,
            )

    return paint


@dataclass
class Badge:
    """Compact status pill or numeric counter."""
    text: str
    variant: str = "neutral"  # "neutral" | "primary" | "success" | "warning" | "danger"
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    VARIANTS = frozenset({"neutral", "primary", "success", "warning", "danger"})

    def __post_init__(self):
        if not isinstance(self.text, str) or not self.text.strip():
            raise ValueError("Badge text must be a non-empty string")
        if not isinstance(self.variant, str) or self.variant not in self.VARIANTS:
            raise ValueError(f"Unsupported badge variant: {self.variant}")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("Badge theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        t = self.theme
        r = _rules(t)
        palette = {
            "neutral": (t.surface_container_high, t.on_surface),
            "primary": (t.primary_soft, t.primary),
            "success": (t.success_soft, t.success),
            "warning": (t.warning_soft, t.warning_text),
            "danger": (t.danger_soft, t.danger),
        }
        bg, fg = palette[self.variant]
        return _text_node(
            self.text,
            color=fg,
            size=t.type_label_small,
            weight="semibold",
            font=t.font,
            padding=Insets.symmetric(horizontal=r.space(2), vertical=r.space(1)),
            background=bg,
            radius=t.radius_pill,
            wrap=False,
            role="status",
            label=self.text,
            key=self.key,
        )


@dataclass
class Chip:
    """Interactive filter or selection chip with optional removable action."""
    label: str
    selected: bool = False
    disabled: bool = False
    variant: str = "filled"
    on_click: Callable | None = None
    on_delete: Callable[[], None] | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    VARIANTS = frozenset({"filled", "outlined", "assist", "filter"})

    def __post_init__(self):
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Chip label must be a non-empty string")
        if not isinstance(self.selected, bool) or not isinstance(self.disabled, bool):
            raise TypeError("selected and disabled must be booleans")
        if self.variant not in self.VARIANTS:
            raise ValueError(f"Unsupported Chip variant: {self.variant}")
        if self.on_click is not None and not callable(self.on_click):
            raise TypeError("Chip on_click must be callable")
        if self.on_delete is not None and not callable(self.on_delete):
            raise TypeError("Chip on_delete must be callable")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("Chip theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        t = self.theme
        r = _rules(t)
        if self.variant == "filled":
            bg = t.primary if self.selected else t.surface_container_high
            fg = t.on_primary if self.selected else t.on_surface
            border = None
        elif self.variant == "outlined":
            bg = t.primary_soft if self.selected else t.surface
            fg = t.primary if self.selected else t.on_surface
            border = t.primary if self.selected else t.outline_variant
        elif self.variant == "filter":
            bg = t.primary_soft if self.selected else t.surface
            fg = t.primary if self.selected else t.on_surface
            border = None if self.selected else t.outline_variant
        else:
            bg = t.surface_container_low
            fg = t.on_surface
            border = None
        if self.disabled:
            bg = t.disabled_surface
            fg = t.disabled_text
            border = t.border if border is not None else None
        children = []
        if self.variant == "filter" and self.selected:
            check = lucide_icon_node("check", r.icon_md, fg)
            check.accessibility_hidden = True
            children.append(check)
        caption = _text_node(
            self.label,
            color=fg,
            size=t.type_label_large,
            weight="medium",
            font=t.font,
            letter_spacing=0.5,
            vertical_align="center",
            wrap=False,
        )
        caption.min_height = r.space(6)
        caption.accessibility_hidden = True
        children.append(caption)
        if self.on_delete is not None:
            close_btn = lucide_icon_node("x", r.icon_md, fg)
            close_btn.width = r.icon_md
            close_btn.height = r.icon_md
            close_btn.accessibility_role = "button"
            close_btn.accessibility_label = f"Remove {self.label}"
            close_btn.accessibility_disabled = self.disabled
            close_btn.on_click = (
                None if self.disabled else (lambda _e=None: self.on_delete())
            )
            children.append(close_btn)
        pill = LayoutNode.row(
            *children,
            spacing=r.space(2),
            height=t.minimum_touch_target,
            min_height=t.minimum_touch_target,
            padding=Insets.symmetric(horizontal=r.space(3), vertical=r.space(1)),
            background=bg,
            border_color=border,
            border_width=1 if border is not None else 0,
            radius=t.radius_pill,
            cross_align=Alignment.CENTER,
            key=self.key,
            accessibility_role="group" if self.on_delete is not None else "button",
            accessibility_label=self.label,
            accessibility_selected=self.selected,
            accessibility_disabled=self.disabled,
            on_click=(
                None
                if self.disabled or self.on_click is None
                else (lambda _event=None: self.on_click())
            ),
        )
        pill.fit_background_to_content = True
        if not self.disabled and self.on_click is not None:
            _attach_activate_key(pill, self.on_click)
            pill.focus_ring_color = t.focus
            pill.accessibility_actions = ("activate",)
            resting_background = bg
            def set_background(color: int) -> None:
                pill.background = color

            def attach_interaction(node: LayoutNode) -> None:
                if (
                    node is not pill
                    and node.on_click is None
                    and node.on_pointer_up is None
                    and node.accessibility_role != "button"
                ):
                    node.on_pointer_up = pill.on_click
                if node.on_pointer_enter is None:
                    node.on_pointer_enter = lambda _event=None: set_background(
                        _state_layer_argb(resting_background, fg, "hover")
                    )
                if node.on_pointer_down is None:
                    node.on_pointer_down = lambda _event=None: set_background(
                        _state_layer_argb(resting_background, fg, "pressed")
                    )
                if node.on_pointer_leave is None:
                    node.on_pointer_leave = lambda _event=None: set_background(
                        resting_background
                    )
                for child in node.children:
                    attach_interaction(child)

            attach_interaction(pill)
            pill.on_pointer_enter = lambda _event=None: setattr(
                pill,
                "background",
                _state_layer_argb(resting_background, fg, "hover"),
            )
            pill.on_pointer_down = lambda _event=None: setattr(
                pill, "background", _state_layer_argb(resting_background, fg, "pressed")
            )
            pill.on_pointer_up = lambda _event=None: setattr(
                pill, "background", resting_background
            )
            pill.on_pointer_leave = lambda _event=None: setattr(
                pill, "background", resting_background
            )
        return pill


@dataclass
class ProgressBar:
    """Determinate linear progress bar snapped to layout rules."""
    value: float = 0.0
    minimum: float = 0.0
    maximum: float = 100.0
    width: float | None = None
    height: float | None = None
    label: str = "Progress"
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        numeric = (self.value, self.minimum, self.maximum)
        if any(isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) for value in numeric):
            raise TypeError("ProgressBar value, minimum and maximum must be finite numbers")
        if self.maximum <= self.minimum:
            raise ValueError("ProgressBar maximum must exceed minimum")
        if not (self.minimum <= self.value <= self.maximum):
            raise ValueError("ProgressBar value must be within minimum and maximum")
        for name, dimension in (("width", self.width), ("height", self.height)):
            if dimension is not None and (
                isinstance(dimension, bool)
                or not isinstance(dimension, (int, float))
                or not isfinite(dimension)
                or dimension <= 0
            ):
                raise ValueError(f"ProgressBar {name} must be positive")
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("ProgressBar label must be a non-empty accessible name")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("ProgressBar theme must be a NativeTheme instance")
        self._node: LayoutNode | None = None

    @property
    def fraction(self) -> float:
        return (self.value - self.minimum) / (self.maximum - self.minimum)

    def set_value(self, value: float) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
            raise ValueError("ProgressBar value must be a finite number")
        clamped = min(self.maximum, max(self.minimum, float(value)))
        self.value = clamped
        if self._node is not None:
            self._node.accessibility_range_value = clamped
            self._node.accessibility_value = f"{round(self.fraction * 100)}%"

    def _paint(self, renderer, node: LayoutNode) -> None:
        if not hasattr(renderer, "draw_rect"):
            return
        b = node.bounds
        rad = b.height / 2.0
        renderer.draw_rect(b.x, b.y, b.width, b.height, self.theme.surface_container_highest, radius=rad)
        fill_w = b.width * self.fraction
        if fill_w > 0:
            renderer.draw_rect(b.x, b.y, fill_w, b.height, self.theme.primary, radius=rad)

    def build(self) -> LayoutNode:
        r = _rules(self.theme)
        bar_h = self.height if self.height is not None else r.space(2)
        track = LayoutNode.box(
            width=f"{(1.0 - self.fraction) * 100}%",
            height=bar_h,
            background=self.theme.surface_container_highest,
            radius=bar_h / 2.0,
        )
        fill = LayoutNode.box(
            width=f"{self.fraction * 100}%",
            height=bar_h,
            background=self.theme.primary,
            radius=bar_h / 2.0,
        )
        node = LayoutNode.row(
            fill,
            track,
            spacing=0,
            width=self.width,
            height=bar_h,
            cross_align=Alignment.STRETCH,
            key=self.key,
            accessibility_role="progressbar",
            accessibility_label=self.label,
            accessibility_value=f"{round(self.fraction * 100)}%",
            accessibility_range_min=self.minimum,
            accessibility_range_max=self.maximum,
            accessibility_range_value=self.value,
            accessibility_read_only=True,
        )
        if self.width is None:
            node.intrinsic_size = Size(240, bar_h)
        self._node = node
        return node


@dataclass
class AccordionItem:
    title: str
    content: object
    expanded: bool = False
    disabled: bool = False

    def __post_init__(self):
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("AccordionItem title must be a non-empty string")
        if self.content is None:
            raise ValueError("AccordionItem content cannot be None")
        if not isinstance(self.expanded, bool) or not isinstance(self.disabled, bool):
            raise TypeError("AccordionItem expanded and disabled must be booleans")


@dataclass
class Accordion:
    """Collapsible disclosure sections with single or multi-expand modes."""
    items: Sequence[AccordionItem]
    allow_multiple: bool = False
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if isinstance(self.items, (str, bytes)):
            raise TypeError("Accordion items must be AccordionItem instances")
        self.items = tuple(self.items)
        if not self.items or any(not isinstance(it, AccordionItem) for it in self.items):
            raise ValueError("Accordion requires at least one AccordionItem")
        if not isinstance(self.allow_multiple, bool):
            raise TypeError("Accordion allow_multiple must be a boolean")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("Accordion theme must be a NativeTheme instance")
        self._expanded = [it.expanded for it in self.items]
        if not self.allow_multiple and sum(self._expanded) > 1:
            first = self._expanded.index(True)
            self._expanded = [i == first for i in range(len(self.items))]
        self._root: LayoutNode | None = None

    def _toggle(self, index: int) -> None:
        if self.items[index].disabled:
            return
        if self.allow_multiple:
            self._expanded[index] = not self._expanded[index]
        else:
            target = not self._expanded[index]
            self._expanded = [i == index and target for i in range(len(self.items))]
        if self._root is not None:
            self._root.children = self._build_sections()

    def _build_sections(self) -> list[LayoutNode]:
        t = self.theme
        r = _rules(t)
        sections: list[LayoutNode] = []
        for idx, item in enumerate(self.items):
            is_open = self._expanded[idx]
            title_node = _text_node(
                item.title,
                color=t.disabled_text if item.disabled else t.on_surface,
                size=t.type_title_medium,
                weight="semibold",
                font=t.font,
                role="heading",
                label=item.title,
            )
            title_node.weight = 1.0
            glyph_node = lucide_icon_node(
                "chevron-down" if is_open else "chevron-right",
                t.type_label_large,
                t.disabled_text if item.disabled else t.muted,
            )
            glyph_node.accessibility_hidden = True
            action = None if item.disabled else (lambda i=idx: self._toggle(i))
            header = LayoutNode.row(
                title_node,
                glyph_node,
                spacing=r.space(2),
                height=r.control_height("large"),
                padding=Insets.symmetric(horizontal=r.space(4), vertical=r.space(2)),
                background=t.surface_container_low,
                cross_align=Alignment.CENTER,
                accessibility_role="button",
                accessibility_label=item.title,
                accessibility_expanded=is_open,
                accessibility_disabled=item.disabled,
                on_click=None if action is None else (lambda _e=None, fn=action: fn()),
            )
            _attach_activate_key(header, action)
            if action is not None:
                header.focus_ring_color = t.focus
                header.focus_ring_width = 2.0
                header.accessibility_actions = ("activate",)
                header.on_pointer_enter = lambda _event=None, node=header: setattr(
                    node, "background", t.surface_container
                )
                header.on_pointer_down = lambda _event=None, node=header: setattr(
                    node, "background", t.surface_container_high
                )
                header.on_pointer_up = lambda _event=None, node=header: setattr(
                    node, "background", t.surface_container
                )
                header.on_pointer_leave = lambda _event=None, node=header: setattr(
                    node, "background", t.surface_container_low
                )
            section_children = [header]
            if is_open:
                section_children.append(
                    LayoutNode.box(
                        _node(item.content),
                        padding=Insets.all(r.space(4)),
                        background=t.surface,
                        accessibility_role="region",
                        accessibility_label=item.title,
                    )
                )
            sections.append(
                LayoutNode.column(
                    *section_children,
                    spacing=0,
                    border_color=t.outline_variant,
                    border_width=1,
                    radius=t.radius_small,
                    cross_align=Alignment.STRETCH,
                    accessibility_role="group",
                )
            )
        return sections

    def build(self) -> LayoutNode:
        r = _rules(self.theme)
        self._root = LayoutNode.column(
            *self._build_sections(),
            spacing=r.space(2),
            cross_align=Alignment.STRETCH,
            key=self.key,
            accessibility_role="group",
            accessibility_label="Accordion",
        )
        return self._root


@dataclass
class DataTable:
    """Structured tabular data view with aligned columns and row selection."""
    columns: Sequence[str]
    rows: Sequence[Sequence[object]]
    selected_row: int | None = None
    on_row_select: Callable[[int], None] | None = None
    column_widths: Sequence[float] | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if isinstance(self.columns, (str, bytes)):
            raise TypeError("DataTable columns must be a sequence of column headers")
        self.columns = tuple(str(c) for c in self.columns)
        if not self.columns or any(not column.strip() for column in self.columns):
            raise ValueError("DataTable requires non-empty column headers")
        if isinstance(self.rows, (str, bytes)):
            raise TypeError("DataTable rows must be a sequence of row sequences")
        normalized_rows = []
        for row in self.rows:
            if isinstance(row, (str, bytes)):
                raise TypeError("Each DataTable row must be a sequence of cell values")
            normalized_rows.append(tuple(row))
        self.rows = tuple(normalized_rows)
        for row in self.rows:
            if len(row) != len(self.columns):
                raise ValueError("Every DataTable row must match the column count")
        if self.column_widths is not None:
            self.column_widths = tuple(
                _positive_number(width, "DataTable column width")
                for width in self.column_widths
            )
            if len(self.column_widths) != len(self.columns):
                raise ValueError("column_widths must match column count")
        if self.selected_row is not None and (
            isinstance(self.selected_row, bool)
            or not isinstance(self.selected_row, int)
            or not 0 <= self.selected_row < len(self.rows)
        ):
            raise ValueError("selected_row must identify an existing data row")
        if self.on_row_select is not None and not callable(self.on_row_select):
            raise TypeError("DataTable on_row_select must be callable")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("DataTable theme must be a NativeTheme instance")
        self._row_nodes: list[LayoutNode] = []

    def _select_row(self, index: int) -> None:
        self.selected_row = index
        t = self.theme
        for idx, row_node in enumerate(self._row_nodes):
            selected = idx == index
            row_node.background = t.primary_soft if selected else (
                t.surface if idx % 2 == 0 else t.surface_container_lowest
            )
            row_node.accessibility_selected = selected
        if self.on_row_select is not None:
            self.on_row_select(index)

    def build(self) -> LayoutNode:
        t = self.theme
        r = _rules(t)
        self._row_nodes = []

        def cell_node(value: object, col_idx: int, *, is_header: bool) -> LayoutNode:
            width = self.column_widths[col_idx] if self.column_widths is not None else None
            if isinstance(value, (str, int, float)) or value is None:
                text = "" if value is None else str(value)
                node = _text_node(
                    text,
                    color=t.muted if is_header else t.on_surface,
                    size=t.type_label_large if is_header else t.type_body_medium,
                    weight="medium" if is_header else "normal",
                    font=t.font,
                    wrap=False,
                    role="columnheader" if is_header else "cell",
                    label=text,
                )
            else:
                node = _node(value)
            # The column constraint belongs to this cell wrapper, not to a
            # caller-owned widget that might be reused in another part of the UI.
            if width is not None:
                return LayoutNode.box(node, width=width)
            return LayoutNode.box(node, weight=1.0)

        header_row = LayoutNode.row(
            *[cell_node(col, idx, is_header=True) for idx, col in enumerate(self.columns)],
            spacing=r.space(3),
            height=r.control_height("large"),
            padding=Insets.symmetric(horizontal=r.space(4), vertical=r.space(2)),
            background=t.surface_container_low,
            cross_align=Alignment.CENTER,
            accessibility_role="row",
            radius=max(0.0, t.radius_small - 1.0),
        )
        if self.rows:
            header_row.paint_callback = _paint_table_edge(
                square_bottom=True,
                separator_color=t.outline_variant,
            )

        body_rows: list[LayoutNode] = []
        for row_idx, row_values in enumerate(self.rows):
            selected = self.selected_row == row_idx
            row_bg = t.primary_soft if selected else (
                t.surface if row_idx % 2 == 0 else t.surface_container_lowest
            )
            action = (
                (lambda i=row_idx: self._select_row(i))
                if self.on_row_select is not None else None
            )
            row_node = LayoutNode.row(
                *[cell_node(val, c_idx, is_header=False) for c_idx, val in enumerate(row_values)],
                spacing=r.space(3),
                height=r.control_height("large"),
                padding=Insets.symmetric(horizontal=r.space(4), vertical=r.space(2)),
                background=row_bg,
                cross_align=Alignment.CENTER,
                accessibility_role="row",
                accessibility_selected=selected,
                on_click=None if action is None else (lambda _e=None, fn=action: fn()),
                radius=(
                    max(0.0, t.radius_small - 1.0)
                    if row_idx == len(self.rows) - 1 else 0.0
                ),
            )
            if row_idx < len(self.rows) - 1:
                row_node.paint_callback = _paint_table_edge(
                    separator_color=t.outline_variant,
                )
            elif row_idx == len(self.rows) - 1:
                row_node.paint_callback = _paint_table_edge(square_top=True)
            _attach_activate_key(row_node, action)
            if action is not None:
                row_node.focus_ring_color = t.focus
                row_node.focus_ring_width = 2.0
                row_node.accessibility_actions = ("activate",)

                def sync_row_surface(state="idle", node=row_node, index=row_idx):
                    if self.selected_row == index:
                        node.background = t.primary_soft
                    elif state == "hover":
                        node.background = t.surface_container_low
                    elif state == "pressed":
                        node.background = t.surface_container
                    else:
                        node.background = (
                            t.surface if index % 2 == 0 else t.surface_container_lowest
                        )

                row_node.on_pointer_enter = lambda _event=None, sync=sync_row_surface: sync("hover")
                row_node.on_pointer_down = lambda _event=None, sync=sync_row_surface: sync("pressed")
                row_node.on_pointer_up = lambda _event=None, sync=sync_row_surface: sync("hover")
                row_node.on_pointer_leave = lambda _event=None, sync=sync_row_surface: sync("idle")
            self._row_nodes.append(row_node)
            body_rows.append(row_node)

        return LayoutNode.column(
            header_row,
            *body_rows,
            spacing=0,
            padding=Insets.all(1),
            border_color=t.outline_variant,
            border_width=1,
            radius=t.radius_small,
            cross_align=Alignment.STRETCH,
            key=self.key,
            accessibility_role="table",
            accessibility_label="Data table",
        )


@dataclass
class ScrollView:
    """Scrollable viewport supporting mouse wheel and PageUp/PageDown keys."""
    child: object
    height: float | str = 320.0
    width: float | None = None
    step: float = 40.0
    axis: str = "vertical"
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if self.child is None:
            raise ValueError("ScrollView child cannot be None")
        height = self.height
        if isinstance(height, str):
            if not height.strip().endswith("%"):
                raise TypeError("ScrollView height must be a number or percentage")
            try:
                height = float(height.strip()[:-1].strip())
            except ValueError:
                raise ValueError("ScrollView height percentage must be numeric") from None
        elif isinstance(height, bool) or not isinstance(height, (int, float)):
            raise TypeError("ScrollView height must be a number or percentage")
        if not isfinite(height) or height <= 0:
            raise ValueError("ScrollView height must be positive")
        if self.axis not in {"vertical", "horizontal"}:
            raise ValueError("ScrollView axis must be vertical or horizontal")
        if isinstance(self.step, bool) or not isinstance(self.step, (int, float)):
            raise TypeError("ScrollView step must be a finite positive number")
        if not isfinite(self.step) or self.step <= 0:
            raise ValueError("ScrollView step must be a finite positive number")
        if self.width is not None and (
            isinstance(self.width, bool)
            or not isinstance(self.width, (int, float))
            or not isfinite(self.width)
            or self.width <= 0
        ):
            raise ValueError("ScrollView width must be a finite positive number")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("ScrollView theme must be a NativeTheme instance")
        self.scroll_x: float = 0.0
        self.scroll_y: float = 0.0
        self._viewport: LayoutNode | None = None

    def scroll_by(self, delta_y: float) -> None:
        vp = self._viewport
        if vp is None:
            return
        if isinstance(delta_y, bool) or not isinstance(delta_y, (int, float)) or not isfinite(delta_y):
            raise ValueError("ScrollView delta must be a finite number")
        if self.axis == "horizontal":
            self.scroll_x = max(0.0, min(vp.max_scroll_x, self.scroll_x + delta_y))
            vp.scroll_x = self.scroll_x
        else:
            self.scroll_y = max(0.0, min(vp.max_scroll_y, self.scroll_y + delta_y))
            vp.scroll_y = self.scroll_y

    def _on_key(self, event) -> bool:
        key = getattr(event, "key", None)
        code = getattr(key, "keycode", key)
        mod = int(getattr(key, "mod", getattr(event, "mod", 0)) or 0)
        if not _unmodified(mod):
            return False
        if self.axis == "horizontal":
            if code == _KEY_RIGHT:
                self.scroll_by(self.step)
                return True
            if code == _KEY_LEFT:
                self.scroll_by(-self.step)
                return True
            return False
        if code == _KEY_DOWN:
            self.scroll_by(self.step)
            return True
        if code == _KEY_UP:
            self.scroll_by(-self.step)
            return True
        if code == _KEY_PAGE_DOWN:
            viewport_height = (
                self._viewport.content_bounds.height
                if self._viewport is not None
                else float(self.height.rstrip("%"))
                if isinstance(self.height, str)
                else self.height
            )
            self.scroll_by(viewport_height * 0.85)
            return True
        if code == _KEY_PAGE_UP:
            viewport_height = (
                self._viewport.content_bounds.height
                if self._viewport is not None
                else float(self.height.rstrip("%"))
                if isinstance(self.height, str)
                else self.height
            )
            self.scroll_by(-viewport_height * 0.85)
            return True
        return False

    def build(self) -> LayoutNode:
        vp = LayoutNode.scroll(
            _node(self.child),
            width=self.width,
            height=self.height,
            scroll_axis=self.axis,
            key=self.key,
            accessibility_role="region",
            accessibility_label="Scrollable view",
            accessibility_hint="Use arrow keys to scroll" if self.axis == "horizontal" else "Use arrow keys or Page Up and Page Down to scroll",
            accessibility_orientation=self.axis,
            on_key_down=self._on_key,
        )
        self._viewport = vp
        return vp