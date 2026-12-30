"""Fast, backend-neutral building blocks for document and spreadsheet apps."""
from __future__ import annotations
from core.units import dp
from . import button as _buttons
from .display import Icon
from ._component_base import LayoutDimension
from compose.modifier import Modifier

from dataclasses import dataclass
from math import isfinite
from typing import Any, Callable, Sequence

from layout import Alignment, Insets, LayoutNode
from ._base import WidgetComponent, _row
from .display import Text
from .lazy import LazyColumn
from .text_input import TextField


@dataclass(frozen=True)
class RibbonCommand:
    """One action shown in an :class:`OfficeRibbon` group."""

    label: str
    on_click: Callable[..., Any] | None = None
    icon: str | None = None
    disabled: bool = False


@dataclass(frozen=True)
class RibbonGroup:
    """A labeled set of related ribbon commands."""

    label: str
    commands: Sequence[RibbonCommand]


@dataclass
class OfficeRibbon(WidgetComponent):
    """Compact tabbed command surface for office-style application shells."""

    groups: Sequence[RibbonGroup] = ()
    active_tab: str = "Home"
    tabs: Sequence[str] = ("File", "Home", "Insert", "Layout", "Review", "View")
    on_tab_change: Callable[[str], None] | None = None
    tab_groups: dict[str, Sequence[RibbonGroup]] | None = None

    def __post_init__(self):
        super().__post_init__()
        if not self.tabs or any(not isinstance(tab, str) or not tab.strip() for tab in self.tabs):
            raise ValueError("tabs must contain non-empty labels")
        if self.active_tab not in self.tabs:
            raise ValueError("active_tab must be present in tabs")
        if self.on_tab_change is not None and not callable(self.on_tab_change):
            raise TypeError("on_tab_change must be callable or None")

    def build(self):
        t = self.theme
        tabs = []
        for label in self.tabs:
            def activate(_event=None, value=label):
                self.active_tab = value
                self.build()
                if self.on_tab_change:
                    self.on_tab_change(value)
            node = (_buttons.Button if label == self.active_tab else _buttons.TextButton)(
                activate,
                label,
                content_padding=_buttons.PaddingValues.symmetric(horizontal=dp(12), vertical=dp(6)),
                theme=t,
            )
            node.accessibility_role = "tab"
            node.accessibility_selected = label == self.active_tab
            tabs.append(node)
        groups = []
        for group in (self.tab_groups or {}).get(self.active_tab, self.groups):
            commands = [_buttons.OutlinedButton(
                lambda action=command.on_click: action(None) if action else None,
                content=lambda: (Icon(command.icon, size=dp(18), theme=t).build() if command.icon else None, Text(command.label, theme=t).build()),
                content_padding=_buttons.PaddingValues.symmetric(horizontal=dp(12), vertical=dp(6)),
                enabled=not (command.disabled),
                theme=t,
            ) for command in group.commands]
            group_node = LayoutNode.column(
                LayoutNode.row(*commands, spacing=t.space_1, cross_align=Alignment.CENTER),
                Text(group.label, role="caption", align="center", theme=t).build(),
                spacing=t.space_1, padding=Insets.symmetric(horizontal=t.space_2, vertical=t.space_1),
                accessibility_role="group", accessibility_label=group.label,
            )
            groups.append(group_node)
        root = LayoutNode.column(
            _row(*tabs, spacing=t.space_1, padding=Insets.symmetric(horizontal=t.space_2, vertical=t.space_1),
                 background=t.surface_container_low, accessibility_role="tablist"),
            _row(*groups, spacing=t.space_2, padding=Insets.all(t.space_2),
                 background=t.surface, border_color=t.outline_variant, border_width=1),
            spacing=0, key=self.key, accessibility_role="toolbar", accessibility_label="Application ribbon",
        )
        if hasattr(self, "_root"):
            self._root.children[:] = root.children
            root = self._root
        self._root = root
        return root


@dataclass
class FormulaBar(WidgetComponent):
    """Spreadsheet name box and formula input, controlled by application state."""

    address: str = "A1"
    formula: str = ""
    on_address_change: Callable[[str], None] | None = None
    on_formula_change: Callable[[str], None] | None = None
    width = LayoutDimension(720)
    on_submit: Callable[[str], None] | None = None
    on_address_submit: Callable[[str], None] | None = None

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.address, str) or not self.address:
            raise ValueError("address must be a non-empty string")
        if not isinstance(self.formula, str):
            raise TypeError("formula must be a string")
        if isinstance(self.width, bool) or not isinstance(self.width, (int, float)) or not isfinite(self.width) or self.width <= 0:
            raise ValueError("width must be finite and positive")

    def build(self):
        t = self.theme
        name = TextField(value=self.address, label="Cell", modifier=Modifier().width(dp(96)), on_change=self.on_address_change,
                         on_submit=self.on_address_submit, theme=t).build()
        formula = TextField(value=self.formula, label="Formula", modifier=Modifier().width(dp(max(160, self.width - 150))),
                            on_change=self.on_formula_change, on_submit=self.on_submit, theme=t).build()
        root = _row(name, formula, spacing=t.space_2, width=self.width,
                    cross_align=Alignment.CENTER, accessibility_role="group",
                    accessibility_label="Spreadsheet formula bar", key=self.key)
        return root


@dataclass
class SpreadsheetGrid(WidgetComponent):
    """Virtualized grid with optional editing and a movable column window."""

    rows: Sequence[Sequence[Any]] = ()
    headers: Sequence[str] = ()
    width = LayoutDimension(720)
    height = LayoutDimension(420)
    row_height: float = 28
    column_widths: Sequence[float] = ()
    item_count: int | None = None
    item_builder: Callable[[int], Sequence[Any]] | None = None
    selected: tuple[int, int] | None = None
    on_select: Callable[[int, int, Any], None] | None = None
    on_edit: Callable[[int, int, str], None] | None = None
    edit_value: Callable[[int, int], str] | None = None
    visible_columns: int | None = None
    first_column: int = 0
    anchor: tuple[int, int] | None = None

    @property
    def selection_range(self):
        if self.selected is None:
            return None
        r, c = self.selected
        a, b = self.anchor or self.selected
        return (min(a, r), min(b, c), max(a, r), max(b, c))

    def __post_init__(self):
        super().__post_init__()
        for name, value in (("width", self.width), ("height", self.height), ("row_height", self.row_height)):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be finite and positive")
        if self.item_builder is not None:
            if not callable(self.item_builder):
                raise TypeError("item_builder must be callable")
            if type(self.item_count) is not int or self.item_count < 0:
                raise ValueError("item_builder requires a non-negative item_count")
        elif self.item_count is not None:
            raise ValueError("item_count requires item_builder")
        if self.on_select is not None and not callable(self.on_select):
            raise TypeError("on_select must be callable or None")

    def _row_data(self, index: int):
        return self.item_builder(index) if self.item_builder else self.rows[index]

    def build(self):
        t = self.theme
        count = self.item_count if self.item_builder else len(self.rows)
        columns = len(self.headers) or (len(self._row_data(0)) if count else len(self.column_widths))
        if self.column_widths and len(self.column_widths) != columns:
            raise ValueError("column_widths length must match grid columns")
        if any(not isfinite(w) or w <= 0 for w in self.column_widths):
            raise ValueError("Column weights must be finite and positive")
        if self.visible_columns is not None and (type(self.visible_columns) is not int or self.visible_columns < 1):
            raise ValueError("visible_columns must be positive")
        if not 0 <= self.first_column < max(1, columns):
            raise ValueError("first_column outside sheet")
        window = min(columns, self.visible_columns or columns)
        visible = range(self.first_column, min(columns, self.first_column + window))
        active = None

        def mark(node, selected):
            node.accessibility_selected = selected
            node.background = t.primary_soft if selected else t.surface
            node.border_color = t.primary if selected else t.outline_variant

        def select(index, column, node):
            nonlocal active
            had_range = self.anchor is not None
            self.anchor = None
            if active is not None:
                mark(active, False)
            active = node
            mark(node, True)
            self._select(index, column, self._row_data(index)[column])
            if had_range:
                for row in body.children:
                    for cell in row.children:
                        mark(cell, cell is node)

        def navigate(event):
            nonlocal active
            moves = {"left": (0,-1), "right": (0,1), "up": (-1,0), "down": (1,0)}
            from ._keys import _KEY_LEFT, _KEY_RIGHT, _KEY_UP, _KEY_DOWN
            codes = {_KEY_LEFT: "left", _KEY_RIGHT: "right", _KEY_UP: "up", _KEY_DOWN: "down"}
            key = codes.get(getattr(event.key, "keycode", None), str(event.key).lower().removeprefix("arrow"))
            if key not in moves or not count or not columns:
                return False
            r, c = self.selected or (0, self.first_column)
            from ._keys import _MOD_SHIFT
            if getattr(event.key, "modifiers", 0) & _MOD_SHIFT:
                self.anchor = self.anchor or (r, c)
            else:
                self.anchor = None
            dr, dc = moves[key]
            r = max(0, min(count-1, r+dr))
            c = max(0, min(columns-1, c+dc))
            self.selected = r, c
            if c not in visible:
                self.first_column = max(0, min(c, c-window+1 if dc > 0 else c))
                self.build()
            else:
                bounds = self.selection_range
                for i, row in enumerate(body.children, getattr(body, "_lazy_start_index", 0)):
                    for j, cell in enumerate(row.children, visible.start):
                        selected = bounds[0] <= i <= bounds[2] and bounds[1] <= j <= bounds[3]
                        if bool(cell.accessibility_selected) != selected:
                            mark(cell, selected)
                        if i == r and j == c:
                            active = cell
            viewport = root.children[-1]
            viewport.scroll_y = max(0, min(r*self.row_height, max(body.scroll_y, (r+1)*self.row_height-body.height)))
            if self.on_select:
                self.on_select(r, c, self._row_data(r)[c])
            return True

        def make_row(index):
            nonlocal active
            values = self._row_data(index)
            if len(values) != columns:
                raise ValueError(f"Unexpected column count at row {index}")
            cells = []
            for column in visible:
                value = values[column]
                node = Text(str(value), wrap=False, truncate=True, theme=t).build()
                node.weight = self.column_widths[column] if self.column_widths else 1
                node.height = self.row_height
                node.padding = Insets.symmetric(horizontal=t.space_2, vertical=t.space_1)
                node.border_color = t.outline_variant
                node.border_width = 0.5
                node.accessibility_role = "gridcell"
                node._grid_roving = True
                node.accessibility_label = str(value)
                bounds = self.selection_range
                mark(node, bool(bounds and bounds[0] <= index <= bounds[2]
                                and bounds[1] <= column <= bounds[3]))
                if self.selected == (index, column):
                    active = node
                node.on_click = lambda _event=None, c=column, n=node: select(index, c, n)
                node.on_key_down = navigate
                if self.on_edit:
                    def edit(_event=None, c=column, n=node):
                        select(index, c, n)
                        def commit(text):
                            self.on_edit(index, c, text)
                            n.text = n.accessibility_label = str(self._row_data(index)[c])
                            row.children[c-visible.start] = n
                        raw = self.edit_value(index, c) if self.edit_value else n.text
                        field = TextField(value=raw, on_submit=commit, theme=t).build()
                        field.weight = n.weight
                        row.children[c-visible.start] = field
                    node.on_double_click = edit
                cells.append(node)
            row = _row(*cells, height=self.row_height, spacing=0, accessibility_role="row")
            return row

        header = None
        if self.headers:
            header_cells = []
            for index in visible:
                value = self.headers[index]
                node = Text(str(value), role="label", wrap=False, theme=t).build()
                node.weight = self.column_widths[index] if self.column_widths else 1
                node.height = self.row_height
                node.padding = Insets.symmetric(horizontal=t.space_2, vertical=t.space_1)
                node.background = t.surface_container
                node.accessibility_role = "columnheader"
                header_cells.append(node)
            header = _row(*header_cells, height=self.row_height, spacing=0, accessibility_role="row")
        body = LazyColumn(item_count=count, item_builder=make_row, item_extent=self.row_height,
                          spacing=0, modifier=Modifier().size(dp(self.width), dp(max(1, self.height - (self.row_height if header else 0)))),
                          theme=t).build()
        children = ([header] if header else []) + [body]
        root = LayoutNode.column(*children, width=self.width, height=self.height, key=self.key,
                                 spacing=0, background=t.surface, border_color=t.outline_variant,
                                 border_width=1, accessibility_role="grid", accessibility_label="Spreadsheet",
                                 on_key_down=navigate)
        if hasattr(self, "_root"):
            self._root.children[:] = root.children
            self._root.on_key_down = navigate
            root = self._root
        self._root = root
        return root

    def _select(self, row: int, column: int, value: Any):
        self.selected = (row, column)
        if self.on_select:
            self.on_select(row, column, value)


__all__ = ["FormulaBar", "OfficeRibbon", "RibbonCommand", "RibbonGroup", "SpreadsheetGrid"]
