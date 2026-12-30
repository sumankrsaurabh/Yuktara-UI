"""Sparse sheets with a bounded arithmetic formula interpreter."""
from __future__ import annotations

from core.units import dp
from ._component_base import LayoutDimension
from compose.modifier import Modifier
import ast
from dataclasses import dataclass, field
import math
import operator
import re

from layout import LayoutNode
from ._component_base import WidgetComponent
from .office import FormulaBar, SpreadsheetGrid


def column_name(index):
    if index < 0:
        raise ValueError("Negative column")
    name = ""
    while index >= 0:
        index, digit = divmod(index, 26)
        name = chr(65+digit) + name
        index -= 1
    return name


def coordinates(address):
    match = re.fullmatch(r"([A-Z]{1,6})([1-9][0-9]{0,8})", address.strip().upper())
    if not match:
        raise ValueError("Expected an A1 address")
    column = 0
    for letter in match[1]:
        column = column*26 + ord(letter)-64
    return int(match[2])-1, column-1


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


@dataclass
class SheetModel:
    cells: dict[tuple[int, int], str] = field(default_factory=dict)
    _cache: dict = field(default_factory=dict, init=False, repr=False)

    def set(self, row, column, text):
        if row < 0 or column < 0:
            raise ValueError("Negative cell address")
        if text == "":
            self.cells.pop((row, column), None)
        else:
            self.cells[row, column] = str(text)
        self._cache.clear()

    def display(self, row, column):
        raw = str(self.cells.get((row, column), ""))
        if not raw.startswith("="):
            return raw
        try:
            return format(self._number((row, column), set(), [10000]), ".15g")
        except ZeroDivisionError:
            return "#DIV/0!"
        except RecursionError:
            return "#CYCLE!"
        except (ValueError, SyntaxError, OverflowError):
            return "#VALUE!"

    def _number(self, key, visiting, budget):
        budget[0] -= 1
        if budget[0] < 0:
            raise ValueError("Calculation limit")
        if key in self._cache:
            return self._cache[key]
        if key in visiting:
            raise RecursionError
        raw = str(self.cells.get(key, ""))
        if not raw.startswith("="):
            return float(raw or 0)
        if len(raw) > 1024:
            raise ValueError("Formula too long")
        visiting.add(key)
        def evaluate(node):
            if isinstance(node, ast.Constant) and type(node.value) in (int, float):
                return float(node.value)
            if isinstance(node, ast.Name):
                return self._number(coordinates(node.id), visiting, budget)
            if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
                return _OPS[type(node.op)](evaluate(node.left), evaluate(node.right))
            if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
                return evaluate(node.operand) * (-1 if isinstance(node.op, ast.USub) else 1)
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id == "SUM" and len(node.args) == 2 and not node.keywords
                    and all(isinstance(arg, ast.Name) for arg in node.args)):
                (r0, c0), (r1, c1) = [coordinates(arg.id) for arg in node.args]
                if r1 < r0 or c1 < c0:
                    raise ValueError("Reversed range")
                return sum(self._number((r, c), visiting, budget)
                           for r in range(r0, r1+1) for c in range(c0, c1+1))
            raise ValueError("Unsupported expression")
        expression = re.sub(r"SUM\(\s*([A-Z]+\d+)\s*:\s*([A-Z]+\d+)\s*\)",
                            r"SUM(\1,\2)", raw[1:].strip().upper())
        result = evaluate(ast.parse(expression, mode="eval").body)
        visiting.remove(key)
        if not math.isfinite(result):
            raise ValueError("Nonfinite result")
        self._cache[key] = result
        return result


@dataclass
class Spreadsheet(WidgetComponent):
    model: SheetModel = field(default_factory=SheetModel)
    rows: int = 10000
    columns: int = 26
    visible_columns: int = 8
    width = LayoutDimension(800)
    height = LayoutDimension(420)
    selected: tuple[int, int] = (0, 0)

    def build(self):
        if min(self.rows, self.columns, self.visible_columns) < 1:
            raise ValueError("Sheet dimensions must be positive")
        model = self.model
        class Row:
            def __init__(row, index):
                row.index = index

            def __len__(row):
                return self.columns

            def __getitem__(row, column):
                return model.display(row.index, column)

        def select(r, c, value=None):
            self.selected = r, c
            root.children[0] = bar()

        def refresh():
            scroll = root.children[1].children[-1].scroll_y
            grid.build()
            root.children[1].children[-1].scroll_y = scroll
            root.children[0] = bar()

        def edit(r, c, text):
            model.set(r, c, text)
            refresh()

        def jump(address):
            try:
                r, c = coordinates(address)
                if r >= self.rows or c >= self.columns:
                    raise ValueError
            except ValueError:
                root.children[0].accessibility_invalid = True
                return
            grid.anchor = None
            grid.selected = self.selected = r, c
            grid.first_column = min(c, max(0, self.columns-self.visible_columns))
            refresh()
            root.children[1].children[-1].scroll_y = r*grid.row_height

        def bar():
            r, c = self.selected
            return FormulaBar(column_name(c)+str(r+1), str(model.cells.get((r,c), "")),
                              on_submit=lambda text: edit(r, c, text), on_address_submit=jump,
                              modifier=Modifier().width(dp(self.width)), theme=self.theme).build()

        grid = SpreadsheetGrid(headers=tuple(map(column_name, range(self.columns))),
            item_count=self.rows, item_builder=Row, visible_columns=self.visible_columns,
            first_column=min(self.selected[1], max(0, self.columns-self.visible_columns)),
            selected=self.selected, modifier=Modifier().size(dp(self.width), dp(self.height)),
            on_select=select, on_edit=edit, theme=self.theme,
            edit_value=lambda r,c: str(model.cells.get((r,c), "")))
        root = LayoutNode.column(bar(), grid.build(), key=self.key)
        return root
