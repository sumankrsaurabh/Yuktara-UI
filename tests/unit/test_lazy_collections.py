from yuktara.theme import dp
from yuktara.ui import Modifier
import pytest

from compose.composition_local import CompositionLocal

from components.lazy import LazyColumn, LazyHorizontalGrid, LazyRow, LazyVerticalGrid
from layout import Constraints, LayoutEngine, LayoutNode, Rect


def test_lazy_column_builds_only_visible_items_plus_overscan():
    built = []

    def item_builder(index):
        built.append(index)
        return LayoutNode.box(width=160, height=24, key=f"item-{index}")

    root = LazyColumn(
        item_count=500,
        item_builder=item_builder,
        item_extent=24,
        spacing=4,
        modifier=Modifier().size(dp(160), dp(120)),
        overscan=2,
    ).build()
    engine = LayoutEngine()

    engine.layout(root, Rect(0, 0, 160, 120))

    assert len(built) == 7
    assert [node.key for node in root.children] == [f"item-{i}" for i in range(7)]
    assert root.max_scroll_y == 500 * 24 + 499 * 4 - 120

    root.scroll_y = 280
    engine.layout(root, Rect(0, 0, 160, 120))

    assert [node.key for node in root.children] == [f"item-{i}" for i in range(8, 17)]
    assert len(built) == 16


def test_lazy_row_virtualizes_horizontal_items():
    built = []
    root = LazyRow(
        item_count=100,
        item_builder=lambda index: built.append(index) or LayoutNode.box(height=40),
        item_extent=50,
        spacing=10,
        modifier=Modifier().size(dp(180), dp(40)),
    ).build()

    LayoutEngine().layout(root, Rect(0, 0, 180, 40))

    assert len(built) == 5
    assert root.max_scroll_x == 100 * 50 + 99 * 10 - 180


def test_lazy_grids_build_only_items_in_visible_rows_or_columns():
    vertical_built = []
    vertical = LazyVerticalGrid(
        item_count=900,
        item_builder=lambda index: vertical_built.append(index)
        or LayoutNode.box(height=20),
        columns=3,
        item_extent=50,
        overscan=1,
        modifier=Modifier().size(dp(300), dp(100)),
    ).build()
    LayoutEngine().layout(vertical, Rect(0, 0, 300, 100))
    assert len(vertical_built) == 9

    horizontal_built = []
    horizontal = LazyHorizontalGrid(
        item_count=900,
        item_builder=lambda index: horizontal_built.append(index)
        or LayoutNode.box(height=20),
        rows=2,
        item_extent=80,
        overscan=1,
        modifier=Modifier().size(dp(200), dp(100)),
    ).build()
    LayoutEngine().layout(horizontal, Rect(0, 0, 200, 100))
    assert len(horizontal_built) == 8


def test_lazy_collection_requires_bounded_viewport_and_valid_provider():
    root = LazyColumn(item_count=2, item_builder=lambda _index: LayoutNode.box()).build()
    with pytest.raises(ValueError, match="finite viewport"):
        LayoutEngine().measure(root, Constraints(0, 100, 0, float("inf")))

    with pytest.raises(ValueError, match="item_count"):
        LazyColumn(item_count=1).build()


def test_deferred_items_retain_scoped_values_and_measure_intrinsic_width():
    local = CompositionLocal(lambda: 0)
    with local.provides(75):
        root = LazyColumn(
            item_count=200, modifier=Modifier().height(dp(90)), item_extent=30, spacing=0,
            item_builder=lambda index: LayoutNode.box(width=local.current + index),
            overscan=0,
        ).build()
    engine = LayoutEngine()
    with local.provides(1000):
        assert engine.measure(root).width == 77
        root.scroll_y = 300
        assert engine.measure(root).width == 87
        assert local.current == 1000
    assert local.current == 0


def test_lazy_row_measures_finite_intrinsic_height():
    root = LazyRow(modifier=Modifier().width(dp(100)), item_count=5, item_builder=lambda _: LayoutNode.box(height=42)).build()
    assert LayoutEngine().measure(root).height == 42
