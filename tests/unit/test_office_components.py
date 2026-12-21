from types import SimpleNamespace

import pytest

from components import (
    OfficeRibbon, RibbonCommand, RibbonGroup, RichTextEditor, SheetModel,
    Spreadsheet, SpreadsheetGrid, MultiSelect, MonthPicker, TextScale, ErrorBoundary,
)
from components._keys import _KEY_RIGHT
from components.sheet import coordinates, column_name
from layout import LayoutEngine, Rect
from text.measure import TextMeasurer, TextStyleSpan


def test_ribbon_switches_content_and_selection_repeatedly():
    group = RibbonGroup("Tools", (RibbonCommand("Chart"),))
    root = OfficeRibbon(tab_groups={"Insert": (group,)}).build()
    for index in (2, 1, 2):
        root.children[0].children[index].on_click(None)
        assert root.children[0].children[index].accessibility_selected
        assert len(root.children[1].children) == int(index == 2)


def test_grid_windows_rows_and_columns_and_tracks_selection():
    reads = []
    def load(i):
        reads.append(i)
        return range(1000)
    grid = SpreadsheetGrid(item_count=1000000, item_builder=load, visible_columns=3,
                           headers=tuple(map(str, range(1000))))
    root = grid.build()
    assert not reads
    engine = LayoutEngine()
    engine.layout(root, Rect(0, 0, 720, 420))
    assert len(reads) < 25
    cells = root.children[-1].children[0].children
    assert len(cells) == 3
    cells[1].on_click(None)
    cells[2].on_click(None)
    assert not cells[1].accessibility_selected and cells[2].accessibility_selected
    for column in (3, 4):
        root.on_key_down(SimpleNamespace(key=SimpleNamespace(keycode=_KEY_RIGHT)))
        engine.layout(root, Rect(0, 0, 720, 420))
        assert grid.selected == (0, column)
        assert root.children[-1].children[0].children[-1].accessibility_selected


def test_sheet_dependencies_and_invalid_expressions():
    model = SheetModel()
    model.set(0, 0, "4")
    model.set(1, 0, "3")
    model.set(0, 1, "=SUM(A1:A2)*2")
    assert model.display(0, 1) == "14"
    model.set(1, 0, "5")
    assert model.display(0, 1) == "18"
    model.set(1, 0, "=B1")
    assert model.display(0, 1) == "#CYCLE!"
    for text, expected in (("=1/0", "#DIV/0!"), ("=open('file')", "#VALUE!")):
        model.set(0, 0, text)
        assert model.display(0, 0) == expected
    assert coordinates(column_name(702)+"42") == (41, 702)
    with pytest.raises(ValueError):
        coordinates("A0")


def test_sheet_select_and_double_click():
    sheet = Spreadsheet()
    root = sheet.build()
    LayoutEngine().layout(root, Rect(0, 0, 800, 520))
    row = root.children[1].children[-1].children[0]
    original = row.children[1]
    original.on_double_click(None)
    assert sheet.selected == (0, 1)
    assert row.children[1] is not original


def test_paginate_after_styled_deletion():
    editor = RichTextEditor(value="abcdef\nnext", spans=(TextStyleSpan(0, 6, italic=True),))
    editor._text_changed("abef\nnext")
    assert editor.spans[-1].start == 2
    assert editor.paginate(TextMeasurer()).page_count == 1
    assert editor.preview(TextMeasurer())._lazy_collection[0] == 1


def test_controls_update_without_recomposition():
    values = []
    choices = MultiSelect(items=("a", "b"), on_change=values.append).build()
    choices.children[1].on_click(None)
    assert values == [("b",)]
    month = MonthPicker(value=12)
    month.build().children[-1].on_click(None)
    assert month.value == 12
    assert ErrorBoundary(child=TextScale(child="Text", scale=-1), fallback="Error").build().text == "Error"


def test_tree_table_collapses_descendants_and_checkbox_cycles():
    from components import TreeTable, TriStateCheckbox
    tree = TreeTable(rows=(("Root",), ("Leaf",)), parents=(None, 0)).build()
    assert len(tree.children[0].children) == 1
    tree.children[0].children[0].on_click(None)
    assert len(tree.children[0].children) == 2
    values = []
    box = TriStateCheckbox("All", on_change=values.append).build()
    for _ in range(3):
        box.on_click(None)
    assert values == [True, None, False]


def test_shift_selection_keeps_grid_focus_and_reuses_viewport():
    from integrations.dispatcher import InputDispatcher, SDLK_TAB
    from integrations.events import EventType, InputEvent, KeyEvent
    grid = SpreadsheetGrid(rows=[("a", "b", "c")], selected=(0, 0))
    root = grid.build()
    LayoutEngine().layout(root, Rect(0, 0, 720, 420))
    body = root.children[-1]
    dispatcher = InputDispatcher(root)
    for key, modifiers in [(SDLK_TAB, 0), (_KEY_RIGHT, 1), (_KEY_RIGHT, 1)]:
        dispatcher.dispatch(InputEvent(EventType.KEY_DOWN, key=KeyEvent(key, key, modifiers)))
    assert root.children[-1] is body
    assert grid.selection_range == (0, 0, 0, 2)
    assert all(cell.accessibility_selected for cell in body.children[0].children)
