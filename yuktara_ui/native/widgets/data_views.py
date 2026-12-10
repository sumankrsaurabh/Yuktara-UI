"""Data views: Table and TreeView."""
from __future__ import annotations

from ..composition_local import LocalTheme

from dataclasses import dataclass, field
from math import isfinite
from typing import Callable, Sequence

from ..design_rules import LayoutRules
from ..layout import Alignment, Insets, LayoutNode
from ..theme import NativeTheme
from ._base import _node, _text_node
from ._lucide import lucide_icon_node
from ._keycodes import (
    _ACTIVATE_KEYS,
    _KEY_DOWN,
    _KEY_LEFT,
    _KEY_RIGHT,
    _KEY_UP,
    _unmodified,
)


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


def _rules(theme: NativeTheme) -> LayoutRules:
    return getattr(theme, "rules", LayoutRules())


@dataclass
class Table:
    """Accessible table built from native rows and weighted cell containers."""
    rows: Sequence[Sequence[object]]
    headers: Sequence[object] | None = None
    column_widths: Sequence[float] | None = None
    row_height: float | None = None
    header_height: float | None = None
    compact: bool = False
    cell_padding: float = 8
    border_color: int | None = None
    striped: bool = True
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    accessibility_label: str = "Table"
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.compact, bool):
            raise TypeError("Table compact must be a boolean")
        if self.compact and self.row_height is None:
            object.__setattr__(self, "row_height", 32.0)
        if isinstance(self.rows, (str, bytes)):
            raise TypeError("Table rows must be a sequence of rows")
        normalized_rows = tuple(
            tuple(r) if not isinstance(r, (str, bytes)) else (_ for _ in ()).throw(
                TypeError("Each table row must be a sequence of cell values")
            )
            for r in self.rows
        )
        object.__setattr__(self, "rows", normalized_rows)

        if self.headers is not None:
            if isinstance(self.headers, (str, bytes)):
                raise TypeError("Table headers must be a sequence of header values")
            object.__setattr__(self, "headers", tuple(self.headers))

        if self.row_height is not None:
            object.__setattr__(self, "row_height", _positive_number(self.row_height, "row_height"))
        if self.header_height is not None:
            object.__setattr__(self, "header_height", _positive_number(self.header_height, "header_height"))
        object.__setattr__(self, "cell_padding", _nonnegative_number(self.cell_padding, "cell_padding"))

        if self.column_widths is not None:
            widths = tuple(_positive_number(w, "column_widths entry") for w in self.column_widths)
            if not widths:
                raise ValueError("column_widths must contain positive weights")
            object.__setattr__(self, "column_widths", widths)

        count = (
            len(self.headers) if self.headers is not None
            else (len(self.rows[0]) if self.rows else 0)
        )
        if count == 0:
            raise ValueError("Table needs at least one column")
        for r in self.rows:
            if len(r) != count:
                raise ValueError("Every table row must have the same number of cells")
        if self.column_widths is not None and len(self.column_widths) != count:
            raise ValueError("column_widths length must match the table column count")
        if not isinstance(self.striped, bool):
            raise TypeError("striped must be a boolean")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        t = self.theme
        rules = _rules(t)
        col_count = len(self.headers) if self.headers is not None else len(self.rows[0])
        weights = self.column_widths or (1.0,) * col_count
        border = self.border_color if self.border_color is not None else t.border
        row_nodes = []

        def make_row(values, *, header=False, index=0):
            cells = []
            for column_index, value in enumerate(values):
                if isinstance(value, str):
                    child = _text_node(
                        value,
                        color=t.foreground,
                        size=t.type_body_medium,
                        weight="semibold" if header else "normal",
                        font=t.font,
                        role="text",
                        label=value,
                    )
                    cell_label = value
                else:
                    child = _node(value)
                    cell_label = child.accessibility_label or child.text
                cell = LayoutNode.box(
                    child,
                    weight=weights[column_index],
                    padding=Insets.symmetric(
                        horizontal=self.cell_padding,
                        vertical=rules.space(2),
                    ),
                    background=(
                        t.surface_container if header else
                        (t.surface if not self.striped or index % 2 == 0 else t.surface_container_low)
                    ),
                    border_color=border,
                    border_width=0.5,
                    accessibility_role="columnheader" if header else "cell",
                    accessibility_label=cell_label,
                )
                cells.append(cell)
            row = LayoutNode.row(
                *cells,
                spacing=0,
                height=(self.header_height if header else self.row_height),
                cross_align=Alignment.STRETCH,
                accessibility_role="row",
            )
            minimum = self.header_height if header else self.row_height
            row.min_height = (
                minimum if minimum is not None else rules.control_height("large")
            )
            return row

        if self.headers is not None:
            row_nodes.append(make_row(self.headers, header=True))
        row_nodes.extend(make_row(values, index=index) for index, values in enumerate(self.rows))
        return LayoutNode.column(
            *row_nodes,
            spacing=0,
            background=t.surface_container_low,
            radius=t.radius_small,
            key=self.key,
            accessibility_role="table",
            accessibility_label=self.accessibility_label,
        )


@dataclass(frozen=True)
class TreeItem:
    label: str
    children: Sequence["TreeItem"] = ()
    key: str | None = None
    disabled: bool = False

    def __post_init__(self):
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("TreeItem label must be a non-empty string")
        if isinstance(self.children, (str, bytes)):
            raise TypeError("TreeItem children must be a sequence of TreeItem instances")
        normalized_children = tuple(self.children)
        if any(not isinstance(item, TreeItem) for item in normalized_children):
            raise TypeError("TreeItem children must be TreeItem instances")
        object.__setattr__(self, "children", normalized_children)
        if self.key is not None and (not isinstance(self.key, str) or not self.key):
            raise ValueError("TreeItem key must be a non-empty string or None")
        if not isinstance(self.disabled, bool):
            raise TypeError("TreeItem disabled must be a boolean")


@dataclass
class TreeView:
    """Expandable, selectable hierarchical tree with keyboard navigation."""
    items: Sequence[TreeItem]
    selected: str | None = None
    expanded: Sequence[str] = ()
    on_select: Callable[[TreeItem], None] | None = None
    width: float | None = None
    indent: float = 16
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    accessibility_label: str = "Tree view"
    key: str | None = None

    def __post_init__(self):
        object.__setattr__(self, "indent", _nonnegative_number(self.indent, "TreeView indent"))
        if isinstance(self.items, (str, bytes)):
            raise TypeError("TreeView items must be a sequence of TreeItem instances")
        normalized_items = tuple(self.items)
        if any(not isinstance(item, TreeItem) for item in normalized_items):
            raise TypeError("TreeView items must be TreeItem instances")
        object.__setattr__(self, "items", normalized_items)
        if self.on_select is not None and not callable(self.on_select):
            raise TypeError("on_select must be callable")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")

        keys: list[str] = []

        def collect(items: Sequence[TreeItem], path: str = "") -> None:
            for index, item in enumerate(items):
                item_path = f"{path}/{index}" if path else str(index)
                key = item.key or item_path
                keys.append(key)
                collect(item.children, item_path)

        collect(self.items)
        if len(keys) != len(set(keys)):
            raise ValueError("TreeItem keys must be unique")
        key_set = set(keys)
        self._expanded = set(self.expanded)
        if not self._expanded.issubset(key_set):
            raise ValueError("expanded contains an unknown TreeItem key")
        if self.selected is not None and self.selected not in key_set:
            raise ValueError("selected contains an unknown TreeItem key")
        self._root: LayoutNode | None = None

    @staticmethod
    def _item_key(item: TreeItem, path: str) -> str:
        return item.key or path

    def _activate(self, item: TreeItem, key: str) -> None:
        if item.disabled:
            return
        if item.children:
            if key in self._expanded:
                self._expanded.remove(key)
            else:
                self._expanded.add(key)
        self.selected = key
        self._sync()
        if self.on_select is not None:
            self.on_select(item)

    def _handle_key_down(
        self,
        event,
        *,
        item: TreeItem,
        key: str,
        parent_key: str | None,
        row_index: int,
    ) -> None:
        key_code = getattr(event, "key", None)
        mod = int(getattr(event, "mod", 0) or 0)
        if not _unmodified(mod):
            return
        if key_code in _ACTIVATE_KEYS:
            self._activate(item, key)
            return
        if self._root is None:
            return
        rows = self._root.children
        if key_code == _KEY_DOWN and row_index + 1 < len(rows):
            rows[row_index + 1].accessibility_focused = True
            rows[row_index].accessibility_focused = False
        elif key_code == _KEY_UP and row_index > 0:
            rows[row_index - 1].accessibility_focused = True
            rows[row_index].accessibility_focused = False
        elif key_code == _KEY_RIGHT and item.children and not item.disabled:
            if key not in self._expanded:
                self._expanded.add(key)
                self._sync()
            elif row_index + 1 < len(self._root.children):
                self._root.children[row_index + 1].accessibility_focused = True
                self._root.children[row_index].accessibility_focused = False
        elif key_code == _KEY_LEFT:
            if item.children and key in self._expanded and not item.disabled:
                self._expanded.remove(key)
                self._sync()
            elif parent_key is not None:
                for idx, candidate in enumerate(rows):
                    if candidate.key == parent_key:
                        rows[idx].accessibility_focused = True
                        rows[row_index].accessibility_focused = False
                        break

    def _flatten(
        self,
        items: Sequence[TreeItem],
        depth: int = 0,
        path: str = "",
        parent_key: str | None = None,
    ) -> list[LayoutNode]:
        entries: list[tuple[TreeItem, str, str | None, int]] = []

        def collect_visible(
            branch: Sequence[TreeItem],
            cur_depth: int,
            cur_path: str,
            cur_parent: str | None,
        ) -> None:
            for index, item in enumerate(branch):
                item_path = f"{cur_path}/{index}" if cur_path else str(index)
                key = self._item_key(item, item_path)
                entries.append((item, key, cur_parent, cur_depth))
                if item.children and key in self._expanded:
                    collect_visible(item.children, cur_depth + 1, item_path, key)

        collect_visible(items, depth, path, parent_key)
        nodes: list[LayoutNode] = []
        for row_index, (item, key, item_parent, item_depth) in enumerate(entries):
            has_children = bool(item.children)
            is_expanded = key in self._expanded
            selected = self.selected == key
            marker = (
                lucide_icon_node(
                    "chevron-down" if is_expanded else "chevron-right",
                    self.theme.type_label_large,
                    self.theme.muted,
                )
                if has_children
                else LayoutNode.box(
                    width=self.theme.type_label_large,
                    height=self.theme.type_label_large,
                )
            )
            marker.accessibility_hidden = True
            label = _text_node(
                item.label,
                color=(
                    self.theme.disabled_text if item.disabled else
                    self.theme.primary if selected else self.theme.foreground
                ),
                size=self.theme.type_body_medium,
                font=self.theme.font,
                wrap=False,
            )
            label.weight = 1.0
            row_node = LayoutNode.row(
                marker,
                label,
                spacing=self.theme.space_2,
                padding=Insets(
                    _rules(self.theme).space(2),
                    _rules(self.theme).space(2),
                    _rules(self.theme).space(2),
                    _rules(self.theme).space(2) + item_depth * self.indent,
                ),
                background=self.theme.primary_soft if selected else None,
                radius=self.theme.radius_small,
                cross_align=Alignment.CENTER,
                accessibility_role="treeitem",
                accessibility_label=item.label,
                accessibility_selected=selected,
                accessibility_disabled=item.disabled,
                key=key,
                on_click=(
                    None if item.disabled else
                    (lambda _event=None, value=item, item_key=key: self._activate(value, item_key))
                ),
            )
            row_node.min_height = self.theme.minimum_touch_target
            row_node.min_width = self.theme.minimum_touch_target
            row_node.accessibility_expanded = is_expanded if has_children else None
            row_node.focus_ring_color = None
            if not item.disabled:
                row_node.focus_ring_color = self.theme.focus
                row_node.focus_ring_width = 2.0

                def sync_row_surface(state="idle", target=row_node, item_key=key):
                    if self.selected == item_key:
                        target.background = self.theme.primary_soft
                    elif state == "hover":
                        target.background = self.theme.surface_container_low
                    elif state == "pressed":
                        target.background = self.theme.surface_container_high
                    else:
                        target.background = None

                row_node.on_pointer_enter = lambda _event=None, sync=sync_row_surface: sync("hover")
                row_node.on_pointer_down = lambda _event=None, sync=sync_row_surface: sync("pressed")
                row_node.on_pointer_up = lambda _event=None, sync=sync_row_surface: sync("hover")
                row_node.on_pointer_leave = lambda _event=None, sync=sync_row_surface: sync("idle")
                row_node.accessibility_actions = ("activate",)
                row_node.on_key_down = (
                    lambda event, value=item, item_key=key, p_key=item_parent, r_idx=row_index:
                    self._handle_key_down(
                        event, item=value, key=item_key, parent_key=p_key, row_index=r_idx
                    )
                )
            nodes.append(row_node)
        return nodes

    def _sync(self) -> None:
        if self._root is not None:
            self._root.children = self._flatten(self.items)

    def build(self) -> LayoutNode:
        rules = _rules(self.theme)
        self._root = LayoutNode.column(
            *self._flatten(self.items),
            spacing=rules.space(1),
            width=self.width,
            padding=Insets.all(rules.space(2)),
            background=self.theme.surface_container_low,
            radius=self.theme.radius_small,
            key=self.key,
            accessibility_role="tree",
            accessibility_label=self.accessibility_label,
        )
        return self._root