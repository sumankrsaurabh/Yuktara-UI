"""Adaptive multi-pane compositions: AdaptiveWorkspace and ListDetailPane."""
from __future__ import annotations

from ..composition_local import LocalTheme

from dataclasses import dataclass, field
from math import isfinite
from typing import Callable, Sequence

from ..design_rules import LayoutRules
from ..layout import Alignment, Insets, LayoutNode
from ..theme import NativeTheme
from ._base import _node, _text_node
from ._keycodes import _ACTIVATE_KEYS, _unmodified
from .adaptive import AdaptiveLayout, AdaptiveVariant


def _rules(theme: NativeTheme) -> LayoutRules:
    return getattr(theme, "rules", LayoutRules())


def _positive_number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite positive number")
    result = float(value)
    if not isfinite(result) or result <= 0.0:
        raise ValueError(f"{name} must be a finite positive number")
    return result


def _nonnegative_number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite non-negative number")
    result = float(value)
    if not isfinite(result) or result < 0.0:
        raise ValueError(f"{name} must be a finite non-negative number")
    return result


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


@dataclass
class AdaptiveWorkspace:
    """Compose a retained workspace as one, two or three visible panes."""

    content: object
    sidebar: object | None = None
    inspector: object | None = None
    min_two_pane_width: float | None = None
    min_three_pane_width: float | None = None
    min_three_pane_height: float | None = None
    sidebar_width: float | None = None
    inspector_width: float | None = None
    pane_spacing: float = 0
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if self.content is None:
            raise ValueError("AdaptiveWorkspace content cannot be None")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        r = _rules(self.theme)
        defaults = {
            "min_two_pane_width": 760.0,
            "min_three_pane_width": r.expanded_min_width,
            "min_three_pane_height": r.expanded_min_height,
            "sidebar_width": r.sidebar_width,
            "inspector_width": r.inspector_width,
        }
        for field_name, default_val in defaults.items():
            raw = getattr(self, field_name)
            object.__setattr__(
                self,
                field_name,
                _positive_number(default_val if raw is None else raw, f"AdaptiveWorkspace {field_name}"),
            )
        if self.min_three_pane_width <= self.min_two_pane_width:
            raise ValueError("min_three_pane_width must exceed min_two_pane_width")
        object.__setattr__(
            self,
            "pane_spacing",
            _nonnegative_number(self.pane_spacing, "AdaptiveWorkspace pane_spacing"),
        )
        self._content_node: LayoutNode | None = None
        self._sidebar_node: LayoutNode | None = None
        self._inspector_node: LayoutNode | None = None
        self._root: LayoutNode | None = None

    def _content_slot(self, inner: LayoutNode) -> LayoutNode:
        r = _rules(self.theme)
        return LayoutNode.box(
            inner,
            weight=1,
            padding=Insets.all(r.space(4)),
            background=self.theme.background,
            accessibility_role="main",
            accessibility_label="Workspace content",
        )

    def _sidebar_slot(self, inner: LayoutNode) -> LayoutNode:
        r = _rules(self.theme)
        return LayoutNode.box(
            inner,
            width=self.sidebar_width,
            padding=Insets.all(r.space(3)),
            background=self.theme.surface,
            border_color=self.theme.border,
            border_width=1,
            accessibility_role="complementary",
            accessibility_label="Workspace sidebar",
        )

    def _inspector_slot(self, inner: LayoutNode) -> LayoutNode:
        r = _rules(self.theme)
        return LayoutNode.box(
            inner,
            width=self.inspector_width,
            padding=Insets.all(r.space(3)),
            background=self.theme.surface,
            border_color=self.theme.border,
            border_width=1,
            accessibility_role="complementary",
            accessibility_label="Workspace inspector",
        )

    def build(self) -> LayoutNode:
        content_inner = _node(self.content)
        sidebar_inner = _node(self.sidebar) if self.sidebar is not None else None
        inspector_inner = _node(self.inspector) if self.inspector is not None else None

        self._content_node = self._content_slot(content_inner)
        self._sidebar_node = self._sidebar_slot(sidebar_inner) if sidebar_inner is not None else None
        self._inspector_node = (
            self._inspector_slot(inspector_inner) if inspector_inner is not None else None
        )

        compact = LayoutNode.row(
            self._content_node,
            cross_align=Alignment.STRETCH,
            accessibility_role="group",
            accessibility_label="Compact workspace",
        )
        variants = [AdaptiveVariant(0, 0, compact)]

        if sidebar_inner is not None:
            medium = LayoutNode.row(
                self._sidebar_node,
                self._content_slot(content_inner),
                spacing=self.pane_spacing,
                cross_align=Alignment.STRETCH,
                accessibility_role="group",
                accessibility_label="Two-pane workspace",
            )
            variants.append(AdaptiveVariant(self.min_two_pane_width, 0, medium))
        elif inspector_inner is not None:
            medium = LayoutNode.row(
                self._content_slot(content_inner),
                self._inspector_node,
                spacing=self.pane_spacing,
                cross_align=Alignment.STRETCH,
                accessibility_role="group",
                accessibility_label="Two-pane workspace",
            )
            variants.append(AdaptiveVariant(self.min_two_pane_width, 0, medium))

        if sidebar_inner is not None and inspector_inner is not None:
            expanded = LayoutNode.row(
                self._sidebar_slot(sidebar_inner),
                self._content_slot(content_inner),
                self._inspector_node,
                spacing=self.pane_spacing,
                cross_align=Alignment.STRETCH,
                accessibility_role="group",
                accessibility_label="Three-pane workspace",
            )
            variants.append(
                AdaptiveVariant(self.min_three_pane_width, self.min_three_pane_height, expanded)
            )

        self._root = AdaptiveLayout(variants=tuple(variants), key=self.key).build()
        return self._root


@dataclass(frozen=True)
class ListDetailItem:
    """A selectable list entry paired with its detail content."""

    label: str
    content: object
    key: str | None = None
    subtitle: str | None = None
    disabled: bool = False

    def __post_init__(self):
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("ListDetailItem label must be a non-empty string")
        if self.subtitle is not None and not isinstance(self.subtitle, str):
            raise TypeError("ListDetailItem subtitle must be a string or None")
        if not isinstance(self.disabled, bool):
            raise TypeError("ListDetailItem disabled must be a bool")
        if self.content is None:
            raise ValueError("ListDetailItem content cannot be None")
        if self.key is not None and (not isinstance(self.key, str) or not self.key):
            raise ValueError("ListDetailItem key must be a non-empty string or None")


@dataclass
class ListDetailPane:
    """Responsive master-detail view with a compact back-to-list flow."""

    items: Sequence[ListDetailItem]
    selected: str | None = None
    on_select: Callable[[ListDetailItem], None] | None = None
    min_expanded_width: float | None = None
    list_width: float | None = None
    detail_placeholder: object | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        r = _rules(self.theme)
        if isinstance(self.items, (str, bytes)):
            raise TypeError("items must contain ListDetailItem instances")
        normalized_items = tuple(self.items)
        if not normalized_items:
            raise ValueError("ListDetailPane needs at least one item")
        if any(not isinstance(item, ListDetailItem) for item in normalized_items):
            raise TypeError("items must contain ListDetailItem instances")
        object.__setattr__(self, "items", normalized_items)

        if self.on_select is not None and not callable(self.on_select):
            raise TypeError("on_select must be callable")
        keys = [item.key or item.label for item in self.items]
        if len(keys) != len(set(keys)):
            raise ValueError("list-detail item keys must be unique")
        valid_targets = set(keys) | {item.label for item in self.items}
        if self.selected is not None and self.selected not in valid_targets:
            raise ValueError("selected must match an item key or label")
        object.__setattr__(
            self,
            "min_expanded_width",
            _positive_number(
                840.0 if self.min_expanded_width is None else self.min_expanded_width,
                "ListDetailPane min_expanded_width",
            ),
        )
        object.__setattr__(
            self,
            "list_width",
            _positive_number(
                r.list_pane_width if self.list_width is None else self.list_width,
                "ListDetailPane list_width",
            ),
        )

        self._item_nodes: dict[str, list[LayoutNode]] = {}
        self._wide_item_nodes: dict[str, LayoutNode] = {}
        self._content_nodes: dict[str, LayoutNode] = {}
        self._detail_bodies: list[LayoutNode] = []
        self._detail_body: LayoutNode | None = None
        self._compact_root: LayoutNode | None = None
        self._compact_detail_header: LayoutNode | None = None
        self._wide_detail_header: LayoutNode | None = None
        self._list_pane: LayoutNode | None = None
        self._compact_detail_view: LayoutNode | None = None
        self._show_detail = self.selected is not None

    def _key(self, item: ListDetailItem) -> str:
        return item.key or item.label

    def _selected_item(self) -> ListDetailItem | None:
        return next(
            (item for item in self.items
             if self.selected in {self._key(item), item.label}),
            None,
        )

    def _sync_selection(self) -> None:
        t = self.theme
        for item in self.items:
            key = self._key(item)
            selected = self.selected in {key, item.label}
            nodes = self._item_nodes.get(key, ())
            if isinstance(nodes, LayoutNode):
                nodes = (nodes,)
            elif not isinstance(nodes, (tuple, list)):
                nodes = (nodes,)
            wide_node = self._wide_item_nodes.get(key)
            if wide_node is not None:
                nodes = (*nodes, wide_node)
            for node in nodes:
                node.background = t.primary_soft if selected else None
                node.text_color = (
                    t.disabled_text if item.disabled else
                    t.primary if selected else t.foreground
                )
                node.accessibility_selected = selected

    def _show_selected_detail(self) -> None:
        item = self._selected_item()
        if item is None:
            return
        content_node = self._content_nodes.get(self._key(item))
        if content_node is not None:
            for body in self._detail_bodies:
                body.children = [content_node]
        self._show_detail = True
        self._sync_detail_headers()
        if self._compact_root is not None and self._compact_detail_view is not None:
            self._compact_root.children = [self._compact_detail_view]

    def _sync_detail_headers(self) -> None:
        item = self._selected_item()
        label = item.label if item is not None else "Details"
        if self._compact_detail_header is not None:
            title_node = self._compact_detail_header.children[-1]
            title_node.text = label
            title_node.accessibility_label = label
            title_node.text_layout = None
        if self._wide_detail_header is not None:
            title_node = self._wide_detail_header.children[0]
            title_node.text = label
            title_node.accessibility_label = label
            title_node.text_layout = None

    def _select(self, item: ListDetailItem) -> None:
        if item.disabled:
            return
        self.selected = self._key(item)
        self._sync_selection()
        self._show_selected_detail()
        if self.on_select is not None:
            self.on_select(item)

    def _back_to_list(self, _event=None) -> None:
        self._show_detail = False
        if self._compact_root is not None and self._list_pane is not None:
            self._compact_root.children = [self._list_pane]

    def _build_list_column(self) -> LayoutNode:
        t = self.theme
        r = _rules(t)
        list_items: list[LayoutNode] = []
        for item in self.items:
            key = self._key(item)
            selected = self.selected in {key, item.label}
            label = item.label
            if item.subtitle:
                label += "\n" + item.subtitle
            action = None if item.disabled else (lambda value=item: self._select(value))
            node = LayoutNode(
                "text",
                text=label,
                font_family=t.font.family,
                font_size=t.type_body_medium,
                text_color=(
                    t.disabled_text if item.disabled else
                    (t.primary if selected else t.foreground)
                ),
                padding=Insets.symmetric(vertical=r.space(2), horizontal=r.space(3)),
                background=t.primary_soft if selected else None,
                radius=t.radius_small,
                accessibility_role="listitem",
                accessibility_label=item.label,
                accessibility_disabled=item.disabled,
                accessibility_selected=selected,
                on_click=None if action is None else (lambda _event=None, fn=action: fn()),
            )
            node.min_width = t.minimum_touch_target
            node.min_height = t.minimum_touch_target
            _attach_activate_key(node, action)
            node.focus_ring_color = None
            if action is not None:
                node.focus_ring_color = t.focus
                node.focus_ring_width = 2.0
                node.accessibility_actions = ("activate",)

                def sync_item_surface(state="idle", target=node, value=item):
                    selected_now = self.selected in {
                        self._key(value), value.label
                    }
                    if selected_now:
                        target.background = t.primary_soft
                    elif state == "hover":
                        target.background = t.surface_container_low
                    elif state == "pressed":
                        target.background = t.surface_container_high
                    else:
                        target.background = None

                node.on_pointer_enter = lambda _event=None, sync=sync_item_surface: sync("hover")
                node.on_pointer_down = lambda _event=None, sync=sync_item_surface: sync("pressed")
                node.on_pointer_up = lambda _event=None, sync=sync_item_surface: sync("hover")
                node.on_pointer_leave = lambda _event=None, sync=sync_item_surface: sync("idle")
            if key not in self._item_nodes:
                self._item_nodes[key] = node
            else:
                self._wide_item_nodes[key] = node
            list_items.append(node)
        return LayoutNode.column(
            *list_items,
            spacing=r.space(1),
            padding=Insets.all(r.space(2)),
            background=t.surface_container_low,
            border_color=t.outline_variant,
            border_width=1,
            accessibility_role="list",
            accessibility_label="Items",
        )

    def _build_detail_box(self, initial_child: LayoutNode) -> LayoutNode:
        r = _rules(self.theme)
        box = LayoutNode.box(
            initial_child,
            weight=1,
            padding=Insets.all(r.space(4)),
            accessibility_role="region",
            accessibility_label="Item details",
        )
        self._detail_bodies.append(box)
        return box

    def build(self) -> LayoutNode:
        t = self.theme
        r = _rules(t)
        self._item_nodes = {}
        self._wide_item_nodes = {}
        self._detail_bodies = []
        self._content_nodes = {
            self._key(item): _node(item.content) for item in self.items
        }
        self._list_pane = self._build_list_column()
        wide_list_pane = self._list_pane

        placeholder = self.detail_placeholder
        if placeholder is None:
            placeholder = _text_node(
                "Select an item to view its details",
                color=t.muted,
                size=t.type_body_medium,
                font=t.font,
                role="status",
                label="No item selected",
            )
        selected_item = self._selected_item()
        initial_detail = (
            self._content_nodes[self._key(selected_item)]
            if selected_item is not None else _node(placeholder)
        )
        compact_detail_body = self._build_detail_box(initial_detail)
        wide_detail_body = self._build_detail_box(initial_detail)
        self._detail_body = wide_detail_body

        back_button = _text_node(
            "‹  Back",
            color=t.primary,
            size=t.type_body_medium,
            weight="semibold",
            font=t.font,
            padding=Insets.symmetric(vertical=r.space(2), horizontal=r.space(2)),
            role="button",
            label="Back to list",
            on_click=self._back_to_list,
        )
        back_button.min_width = t.minimum_touch_target
        back_button.min_height = t.minimum_touch_target
        _attach_activate_key(back_button, self._back_to_list)
        compact_title = _text_node(
            selected_item.label if selected_item else "Details",
            color=t.foreground,
            size=t.type_title_medium,
            weight="semibold",
            font=t.font,
            role="heading",
            label=selected_item.label if selected_item else "Details",
        )
        self._compact_detail_header = LayoutNode.row(
            back_button,
            compact_title,
            spacing=r.space(3),
            cross_align=Alignment.CENTER,
            accessibility_role="toolbar",
        )
        self._wide_detail_header = LayoutNode.row(
            _text_node(
                selected_item.label if selected_item else "Details",
                color=t.foreground,
                size=t.type_title_large,
                weight="semibold",
                font=t.font,
                role="heading",
                label=selected_item.label if selected_item else "Details",
            ),
            padding=Insets.symmetric(horizontal=r.space(4), vertical=r.space(3)),
            accessibility_role="toolbar",
        )
        compact_detail = LayoutNode.column(
            self._compact_detail_header,
            compact_detail_body,
            cross_align=Alignment.STRETCH,
            accessibility_role="group",
        )
        self._compact_root = LayoutNode.column(
            compact_detail if self._show_detail else self._list_pane,
            cross_align=Alignment.STRETCH,
            accessibility_role="group",
        )
        wide_detail = LayoutNode.column(
            self._wide_detail_header,
            wide_detail_body,
            cross_align=Alignment.STRETCH,
            accessibility_role="group",
        )
        wide_list = LayoutNode.box(
            wide_list_pane,
            width=self.list_width,
            accessibility_role="group",
            accessibility_label="Master list",
        )
        wide = LayoutNode.row(
            wide_list,
            wide_detail,
            cross_align=Alignment.STRETCH,
            accessibility_role="group",
        )
        self._compact_detail_view = compact_detail
        self._root = AdaptiveLayout(
            variants=(
                AdaptiveVariant(0, 0, self._compact_root),
                AdaptiveVariant(self.min_expanded_width, 0, wide),
            ),
            key=self.key,
        ).build()
        self._sync_selection()
        return self._root