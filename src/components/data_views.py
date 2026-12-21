"""Structured list and tree view components."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Any, Callable, Sequence

from layout import Alignment, Insets, LayoutNode
from ._base import WidgetComponent, _row
from .display import Text, _as_node
from .surfaces import ListTile
from ._lucide import paint_lucide_icon


@dataclass
class Table(WidgetComponent):
    rows: Sequence[Sequence[Any]] = ()
    headers: Sequence[str] = ()
    column_widths: Sequence[float] = ()
    striped: bool = False

    def __post_init__(self):
        super().__post_init__()
        width_count = len(self.column_widths)
        column_count = len(self.headers) or (len(self.rows[0]) if self.rows else width_count)
        if self.rows and any(len(row)!=column_count for row in self.rows):
            raise ValueError("Table row column counts must match")
        if self.column_widths:
            if len(self.column_widths)!=column_count:
                raise ValueError("column_widths length must match columns")
            if any(isinstance(w,bool) or not isinstance(w,(int,float)) or w<=0 for w in self.column_widths):
                raise ValueError("column widths must be positive")

    def build(self):
        t = self.theme
        content = []
        if self.headers:
            header_cells=[]
            for index,value in enumerate(self.headers):
                cell=Text(str(value), role="label", weight="semibold", theme=t).build()
                if self.column_widths:
                    cell.weight=float(self.column_widths[index])
                header_cells.append(cell)
            content.append(_row(*header_cells,
                                spacing=t.space_3,
                                padding=Insets.symmetric(horizontal=t.space_3, vertical=t.space_2),
                                background=t.surface_container, radius=0,
                                accessibility_role="row"))
            for cell in content[-1].children:
                cell.accessibility_role="columnheader"
                cell.background=t.surface_container
        for row_index,row in enumerate(self.rows):
            row_cells=[]
            for index,value in enumerate(row):
                cell=Text(str(value), theme=t).build()
                if self.column_widths:
                    cell.weight=float(self.column_widths[index])
                row_cells.append(cell)
            content.append(_row(*row_cells,
                                spacing=t.space_3,
                                padding=Insets.symmetric(horizontal=t.space_3, vertical=t.space_2),
                                background=(t.surface if self.striped and row_index%2==0 else t.surface_container_low if self.striped else t.surface),
                                border_color=t.outline_variant, border_width=0,
                                accessibility_role="row"))
            for cell in content[-1].children:
                cell.accessibility_role="cell"
                cell.background=content[-1].background
        table = LayoutNode.column(*content, spacing=1, key=self.key,
                                  accessibility_role="table",
                                  background=t.outline_variant,
                                  border_color=t.outline_variant,
                                  border_width=1,
                                  radius=t.radius_large)
        table.shadow_elevation = 1
        return self.apply_modifier(table)


@dataclass
class TreeItem(WidgetComponent):
    label: str
    children: Sequence[Any] = ()
    expanded: bool = False
    on_click: Any = None
    disabled: bool = False

    def build(self):
        t = self.theme
        chevron = LayoutNode.box(width=18, height=18, accessibility_hidden=True)
        chevron.paint_callback = lambda r, n: paint_lucide_icon(
            r, "chevron-down" if self.expanded else "chevron-right", n.bounds, t.muted, 16
        )
        row = ListTile(self.label, leading=chevron,
                       on_click=self.on_click, theme=t).build()
        descendants = [_as_node(child) for child in self.children] if self.expanded else []
        return LayoutNode.column(row, *descendants, spacing=t.space_1,
                                 key=self.key, accessibility_role="treeitem",
                                 accessibility_label=self.label,
                                 accessibility_expanded=self.expanded)


@dataclass
class TreeView(WidgetComponent):
    items: Sequence[Any] = ()
    on_select: Callable[[Any],None] | None = None
    selected: str | None = None

    def __post_init__(self):
        super().__post_init__()
        keys=set()
        for item in self.items:
            key=getattr(item,"key",None)
            if key is not None:
                if key in keys:
                    raise ValueError("TreeView item keys must be unique")
                keys.add(key)

    def build(self):
        rows=[]
        for item in self.items:
            if isinstance(item,TreeItem):
                row=self._build_item(item,depth=0)
                rows.append(row)
            else:
                rows.append(_as_node(item))
        root=LayoutNode.column(*rows, spacing=self.theme.space_1,
                               padding=Insets.all(self.theme.space_1),
                               key=self.key, accessibility_role="tree",
                               background=self.theme.surface_container_low,
                               border_color=self.theme.outline_variant,
                               border_width=1,
                               radius=self.theme.radius_large)
        self._root=root
        return self.apply_modifier(root)

    def _build_item(self,item,depth):
        t=self.theme
        chevron=LayoutNode.box(width=16,height=16,
                               paint_callback=lambda r,n: paint_lucide_icon(r,
                                   "chevron-down" if item.expanded else "chevron-right",
                                   n.bounds,t.foreground,14),
                               accessibility_hidden=True)
        label=Text(item.label,theme=t).build()
        row=LayoutNode.row(chevron,label,spacing=t.space_2,
                           padding=Insets.symmetric(horizontal=t.space_3,vertical=t.space_2),
                           min_height=48,background=None,radius=t.radius_small,
                           accessibility_role="treeitem",accessibility_label=item.label,
                           accessibility_expanded=bool(item.children),
                           accessibility_actions=("activate",),
                           key=item.key)
        if item.disabled:
            row.accessibility_disabled=True
            row.accessibility_actions=()
            row.focus_ring_color=None
        else:
            row.focus_ring_color=t.focus
            row.focus_ring_width=2
            def activate(_e=None,tree_item=item):
                if tree_item.children:
                    tree_item.expanded=not tree_item.expanded
                    row.accessibility_expanded=tree_item.expanded
                    chevron.paint_callback=lambda r,n: paint_lucide_icon(r,
                        "chevron-down" if tree_item.expanded else "chevron-right",
                        n.bounds,t.foreground,14)
                    self._refresh()
                else:
                    self.selected=tree_item.key or tree_item.label
                    if self.on_select:
                        self.on_select(tree_item)
            row.on_click=activate
            row.on_pointer_enter=lambda _e=None: setattr(row,"background",t.surface_container_low)
            row.on_pointer_down=lambda _e=None: setattr(row,"background",t.surface_container_high)
            row.on_pointer_up=lambda _e=None: setattr(row,"background",t.surface_container_low)
            row.on_pointer_leave=lambda _e=None:setattr(row,"background",None)
        self._item_rows=getattr(self,"_item_rows",{})
        self._item_rows[item.key or item.label]=row
        return row

    def _refresh(self):
        if not hasattr(self,"_root"):
            return
        rows=[]
        def flatten(items,depth=0):
            for item in items:
                if isinstance(item,TreeItem):
                    row=self._build_item(item,depth)
                    rows.append(row)
                    if item.expanded:
                        flatten(item.children,depth+1)
        flatten(self.items)
        self._root.children=rows


@dataclass
class GroupedList(WidgetComponent):
    items: Sequence[Any] = ()
    title: str | None = None

    def build(self):
        t = self.theme
        rows = [_as_node(it) for it in self.items]
        if not rows:
            rows = [
                ListTile("Wi-Fi", subtitle="Connected", theme=t).build(),
                ListTile("Bluetooth", subtitle="On", theme=t).build(),
            ]
        card = LayoutNode.column(
            *rows, spacing=1,
            background=t.outline_variant,
            border_color=t.outline_variant,
            border_width=1,
            radius=t.radius_large,
            accessibility_role="list",
        )
        for row in rows:
            if row.background is None:
                row.background = t.surface
        if not self.title:
            return self.apply_modifier(card)
        return self.apply_modifier(
            LayoutNode.column(
                Text(self.title, role="overline", color=t.muted, weight="semibold", theme=t).build(),
                card, spacing=t.space_1 + 2, key=self.key,
            )
        )


@dataclass
class Carousel(WidgetComponent):
    items: Sequence[Any] = ()
    active: int = 0
    title: str | None = None

    def build(self):
        t = self.theme
        cards = [_as_node(it) for it in self.items]
        if not cards:
            from .surfaces import Card
            cards = [
                Card(title="Card 1", subtitle="First slide", theme=t).build(),
                Card(title="Card 2", subtitle="Second slide", theme=t).build(),
            ]
        strip = _row(*cards, spacing=t.space_3)
        dots = _row(
            *[
                LayoutNode.box(
                    width=16 if idx == self.active else 6, height=6, radius=3,
                    background=t.primary if idx == self.active else t.outline_variant,
                )
                for idx in range(len(cards))
            ],
            spacing=6,
        )
        return self.apply_modifier(
            LayoutNode.column(strip, LayoutNode.box(dots, align=Alignment.CENTER),
                              spacing=t.space_2, key=self.key, accessibility_role="group",
                              accessibility_label=self.title or "Carousel")
        )


class TableCell(WidgetComponent):
    """Table cell that retains node content and exposes cell semantics."""

    def __init__(self, content=None, *, text=None, title=None, width=None,
                 header=False, theme=None, key=None, modifier=None, **kwargs):
        super().__init__(theme=theme, key=key, modifier=modifier)
        self.content = content if content is not None else text if text is not None else title
        self.width = width
        self.header = bool(header)
        self.__dict__.update(kwargs)

    def build(self):
        node = _as_node(self.content) if self.content is not None else LayoutNode.box()
        node.accessibility_role = "columnheader" if self.header else "cell"
        if self.width is not None:
            node.width = self.width
        return self.apply_modifier(node)


class TableRow(WidgetComponent):
    """Semantic table row accepting cells as positional or keyword content."""

    def __init__(self, *cells, children=None, theme=None, key=None,
                 modifier=None, spacing=None, **kwargs):
        super().__init__(theme=theme, key=key, modifier=modifier)
        self.cells = tuple(children if children is not None else cells)
        self.spacing = spacing
        self.__dict__.update(kwargs)

    def build(self):
        nodes = [_as_node(cell) for cell in self.cells]
        row = _row(
            *nodes, spacing=self.theme.space_3 if self.spacing is None else self.spacing,
            key=self.key, accessibility_role="row",
        )
        for node in nodes:
            if node.accessibility_role not in {"columnheader", "cell"}:
                node.accessibility_role = "cell"
        return self.apply_modifier(row)


class TableHeader(TableRow):
    """Header row; child cells expose the columnheader role."""

    def build(self):
        nodes = [_as_node(cell) for cell in self.cells]
        for node in nodes:
            node.accessibility_role = "columnheader"
        row = _row(
            *nodes, spacing=self.theme.space_3 if self.spacing is None else self.spacing,
            padding=Insets.symmetric(horizontal=self.theme.space_3,
                                     vertical=self.theme.space_2),
            background=self.theme.surface_container, key=self.key,
            accessibility_role="row",
        )
        return self.apply_modifier(row)


class TableFooter(TableRow):
    """Footer row with tablefooter semantics."""

    def build(self):
        row = super().build()
        row.accessibility_role = "rowgroup"
        row.accessibility_role_description = "table footer"
        return row
@dataclass
class TreeTable(Table):
    """Rows use zero-based parent indices. Parents must precede their children."""
    parents: Sequence[int | None] = ()
    expanded: Sequence[int] = ()
    on_expand: Callable[[int, bool], None] | None = None

    def build(self):
        if not self.parents:
            return super().build()
        if len(self.parents) != len(self.rows):
            raise ValueError("Each row needs a parent index or None")
        branches = set()
        depths = []
        for i, parent in enumerate(self.parents):
            if parent is not None and (type(parent) is not int or not 0 <= parent < i):
                raise ValueError("Parent must precede its child")
            depths.append(0 if parent is None else depths[parent]+1)
            if parent is not None:
                branches.add(parent)
        expanded = set(self.expanded)
        root = LayoutNode.column(key=self.key, accessibility_role="treegrid")
        def toggle(index):
            expanded.symmetric_difference_update((index,))
            self.expanded = tuple(sorted(expanded))
            refresh()
            if self.on_expand:
                self.on_expand(index, index in expanded)
        def refresh():
            visible = {}
            for i, parent in enumerate(self.parents):
                if parent is None or parent in visible and parent in expanded:
                    visible[i] = self.rows[i]
            table = Table(tuple(visible.values()), self.headers, self.column_widths,
                          self.striped, theme=self.theme).build()
            for i, row in zip(visible, table.children[int(bool(self.headers)):]):
                if row.children:
                    first = row.children[0]
                    prefix = ("- " if i in expanded else "+ ") if i in branches else "  "
                    first.text = "    "*depths[i] + prefix + first.text
                if i in branches:
                    row.accessibility_expanded = i in expanded
                    row.on_click = lambda e=None, index=i: toggle(index)
            root.children[:] = [table]
        refresh()
        return root


@dataclass
class DataGrid(Table):
    """Sortable grid with a fixed header and source-index row selection."""

    width: float = 480
    body_height: float = 264
    row_height: float = 44
    selected_index: int | None = None
    on_select: Callable[[int], None] | None = None
    sort_column: int | None = None
    descending: bool = False

    def __post_init__(self):
        super().__post_init__()
        for value in (self.width, self.body_height, self.row_height, *self.column_widths):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or value <= 0:
                raise ValueError("Grid dimensions must be finite and positive")
        for index, limit in ((self.selected_index, len(self.rows)), (self.sort_column, len(self.headers))):
            if index is not None and (type(index) is not int or not 0 <= index < limit):
                raise ValueError("Grid index out of range")
        if self.on_select is not None and not callable(self.on_select):
            raise TypeError("on_select must be callable")

    def build(self):
        from .lazy import LazyColumn

        t = self.theme
        grid = LayoutNode.column(width=self.width, key=self.key, accessibility_role="grid",
                                 background=t.surface, border_color=t.outline_variant, border_width=1)
        headers = []
        order = range(len(self.rows))

        def cell(value, column, header=False):
            node = Text(str(value), role="label" if header else "body", wrap=False, theme=t).build()
            node.weight = self.column_widths[column] if self.column_widths else 1
            node.accessibility_role = "columnheader" if header else "gridcell"
            node.accessibility_label = str(value)
            return node

        def make_row(cells, background):
            return _row(*cells, width="100%", height=self.row_height, spacing=t.space_2,
                        padding=Insets.symmetric(horizontal=t.space_3),
                        accessibility_role="row", background=background)

        def update_selection(node, position):
            selected = order[position] == self.selected_index
            node.accessibility_selected = selected
            node.background = (t.primary_soft if selected else
                               t.surface_container_low if self.striped and position % 2 else t.surface)

        def select(index):
            self.selected_index = index
            body = grid.children[-1]
            for position, node in enumerate(body.children, body._lazy_start_index):
                update_selection(node, position)
            if self.on_select:
                self.on_select(index)

        def build_row(position):
            index = order[position]
            row = make_row([cell(value, col) for col, value in enumerate(self.rows[index])], t.surface)
            row.on_click = lambda _event: select(index)
            row.focus_ring_color = t.focus
            update_selection(row, position)
            return row

        def refresh_body():
            nonlocal order
            column = self.sort_column
            if column is not None:
                def sort_key(index):
                    value = self.rows[index][column]
                    if isinstance(value, (int, float)):
                        return (0, value)
                    return (1, str(value).casefold())

                order = sorted(range(len(self.rows)), key=sort_key, reverse=self.descending)
            for col, header in enumerate(headers):
                active = col == column
                arrow = " ↓" if self.descending else " ↑"
                header.text = str(self.headers[col]) + (arrow if active else "")
                header.accessibility_value = ("descending" if self.descending else "ascending") if active else None
            body = LazyColumn(item_count=len(order), item_builder=build_row,
                              item_extent=self.row_height, spacing=0, width=self.width,
                              height=min(self.body_height, max(1, len(order)) * self.row_height),
                              theme=t).build()
            body_start = 1 if headers else 0
            grid.children[body_start:] = [body]

        def sort(column):
            self.descending = not self.descending if column == self.sort_column else False
            self.sort_column = column
            refresh_body()

        for column, label in enumerate(self.headers):
            header = cell(label, column, True)
            header.on_click = lambda _event, col=column: sort(col)
            header.focus_ring_color = t.focus
            headers.append(header)
        if headers:
            grid.children.append(make_row(headers, t.surface_container))
        refresh_body()
        return self.apply_modifier(grid)


__all__ = ["Carousel", "DataGrid", "GroupedList", "Table", "TableCell", "TableFooter", "TableHeader", "TableRow", "TreeItem", "TreeTable", "TreeView"]
