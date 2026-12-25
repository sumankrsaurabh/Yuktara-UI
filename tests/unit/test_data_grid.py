import pytest

from components.data_views import DataGrid
from integrations.dispatcher import InputDispatcher, SDLK_TAB, SDLK_RETURN
from integrations.events import EventType, InputEvent, KeyEvent
from layout import LayoutEngine, Rect


def test_grid_virtualizes_sorts_and_selects_by_source_index():
    selected = []
    rows = [(f"Item {i}", 1000 - i) for i in range(1000)]
    grid = DataGrid(rows=rows, headers=("Item", "Count"), on_select=selected.append).build()
    engine = LayoutEngine()
    bounds = Rect(0, 0, 480, 308)
    engine.layout(grid, bounds)
    header, body = grid.children
    assert len(body.children) == 8
    assert header.children[1].bounds.x == body.children[0].children[1].bounds.x
    dispatcher = InputDispatcher(grid)

    def press(code):
        dispatcher.dispatch(InputEvent(EventType.KEY_DOWN, key=KeyEvent(code, code, 0)))

    press(SDLK_TAB)
    press(SDLK_TAB)
    press(SDLK_RETURN)
    engine.layout(grid, bounds)
    assert header.children[1].accessibility_value == "ascending"
    assert grid.children[1].children[0].children[1].text == "1"
    press(SDLK_TAB)
    press(SDLK_RETURN)
    assert selected == [999]
    assert grid.children[1].children[0].accessibility_selected
    header.children[1].on_click(None)
    engine.layout(grid, bounds)
    assert grid.children[1].children[0].children[1].text == "1000"
    assert not grid.children[1].children[0].accessibility_selected
    body = grid.children[1]
    body.scroll_y = body.max_scroll_y
    engine.layout(grid, bounds)
    assert body.children[-1].accessibility_selected
    assert rows[0][1] == 1000


def test_grid_validates_dimensions_and_indices():
    with pytest.raises(ValueError):
        DataGrid(row_height=float("nan"))
    with pytest.raises(ValueError):
        DataGrid(rows=[("x",)], selected_index=1)
    with pytest.raises(ValueError):
        DataGrid(headers=("x",), sort_column=1)
