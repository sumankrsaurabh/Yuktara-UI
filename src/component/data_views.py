"""Structured list and tree view components."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

from layout import Alignment, Insets, LayoutNode
from ._base import Component, _row
from .display import Text, _as_node
from .surfaces import ListTile
from ._lucide import paint_lucide_icon
from ._catalog import component_type


@dataclass
class Table(Component):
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
class TreeItem(Component):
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
class TreeView(Component):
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
class GroupedList(Component):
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
class Carousel(Component):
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


TableRow = component_type("TableRow", "row")
TableCell = component_type("TableCell", "text")
TableHeader = component_type("TableHeader", "row")
TableFooter = component_type("TableFooter", "row")
TreeTable = Table
DataGrid = Table


__all__ = ["Carousel", "DataGrid", "GroupedList", "Table", "TableCell", "TableFooter", "TableHeader", "TableRow", "TreeItem", "TreeTable", "TreeView"]
