"""Collection components and adapters over the retained layout engine."""
from __future__ import annotations

from dataclasses import dataclass
from math import ceil, isfinite
from typing import Any, Callable, Sequence

from compose.composition_local import CompositionLocalProvider, LocalTheme, capture_locals
from layout import LayoutNode
from ._base import WidgetComponent
from .display import Text, _as_node
from ._catalog import component_type
from ._catalog import CatalogComponent

def _native_box_source(colors):
    from layout._rust_accel import create_native_lazy_boxes

    return create_native_lazy_boxes(colors)


def _deferred_builder(builder, theme):
    providers = {**capture_locals(), LocalTheme: theme}

    def build(index):
        with CompositionLocalProvider(providers):
            return _as_node(builder(index))

    return build


@dataclass
class LazyColumn(WidgetComponent):
    items: Sequence[Any] = ()
    spacing: float | None = None
    item_count: int | None = None
    item_builder: Callable[[int], Any] | None = None
    item_extent: float = 48
    overscan: int = 2
    width: float | None = None
    height: float | None = None
    native_colors: Sequence[int] | None = None

    def build(self):
        spacing = self.theme.space_2 if self.spacing is None else self.spacing
        _validate_spacing(spacing)
        viewport = LayoutNode.scroll(
            None, width=self.width, height=self.height, scroll_axis="vertical",
            key=self.key, accessibility_role="list",
        )
        if self.native_colors is not None:
            if self.item_builder is not None or self.item_count is not None or self.items:
                raise ValueError(
                    "native_colors cannot be combined with items, item_count, or item_builder"
                )
            _validate_native_colors(self.native_colors)
            _validate_lazy_source(
                len(self.native_colors), lambda _index: None, self.item_extent, self.overscan
            )
            source = _native_box_source([int(color) for color in self.native_colors])
            if source is None:
                raise RuntimeError(
                    "native_colors requires the optional Rust layout extension"
                )
            viewport._lazy_collection = (
                len(self.native_colors), None, float(self.item_extent), spacing, "vertical",
                self.overscan,
            )
            viewport._native_lazy_boxes = source
            viewport.accessibility_label = "List"
            return self.apply_modifier(viewport)
        if self.item_builder is not None:
            _validate_lazy_source(self.item_count, self.item_builder, self.item_extent, self.overscan)
            viewport._lazy_collection = (
                self.item_count,
                _deferred_builder(self.item_builder, self.theme),
                float(self.item_extent),
                spacing,
                "vertical",
                self.overscan,
            )
            viewport.accessibility_label = "List"
            return self.apply_modifier(viewport)
        if self.item_count is not None:
            raise ValueError("item_count requires item_builder")
        content = LayoutNode.column(
            *[_as_node(item) for item in self.items],
            spacing=spacing,
        )
        viewport.children = [content]
        return self.apply_modifier(viewport)


@dataclass
class LazyRow(WidgetComponent):
    items: Sequence[Any] = ()
    spacing: float | None = None
    item_count: int | None = None
    item_builder: Callable[[int], Any] | None = None
    item_extent: float = 120
    overscan: int = 2
    width: float | None = None
    height: float | None = None
    native_colors: Sequence[int] | None = None

    def build(self):
        spacing = self.theme.space_2 if self.spacing is None else self.spacing
        _validate_spacing(spacing)
        viewport = LayoutNode.scroll(
            None, width=self.width, height=self.height, scroll_axis="horizontal",
            key=self.key, accessibility_role="list",
        )
        if self.native_colors is not None:
            if self.item_builder is not None or self.item_count is not None or self.items:
                raise ValueError(
                    "native_colors cannot be combined with items, item_count, or item_builder"
                )
            _validate_native_colors(self.native_colors)
            _validate_lazy_source(
                len(self.native_colors), lambda _index: None, self.item_extent, self.overscan
            )
            source = _native_box_source([int(color) for color in self.native_colors])
            if source is None:
                raise RuntimeError(
                    "native_colors requires the optional Rust layout extension"
                )
            viewport._lazy_collection = (
                len(self.native_colors), None, float(self.item_extent), spacing, "horizontal",
                self.overscan,
            )
            viewport._native_lazy_boxes = source
            viewport.accessibility_label = "Horizontal list"
            return self.apply_modifier(viewport)
        if self.item_builder is not None:
            _validate_lazy_source(self.item_count, self.item_builder, self.item_extent, self.overscan)
            viewport._lazy_collection = (
                self.item_count,
                _deferred_builder(self.item_builder, self.theme),
                float(self.item_extent),
                spacing,
                "horizontal",
                self.overscan,
            )
            viewport.accessibility_label = "Horizontal list"
            return self.apply_modifier(viewport)
        if self.item_count is not None:
            raise ValueError("item_count requires item_builder")
        content = LayoutNode.row(
            *[_as_node(item) for item in self.items],
            spacing=spacing,
        )
        viewport.children = [content]
        return self.apply_modifier(viewport)


def _validate_lazy_source(item_count, item_builder, item_extent, overscan):
    if isinstance(item_count, bool) or not isinstance(item_count, int) or item_count < 0:
        raise ValueError("item_count must be a non-negative integer")
    if not callable(item_builder):
        raise TypeError("item_builder must be callable")
    if (isinstance(item_extent, bool) or not isinstance(item_extent, (int, float))
            or not isfinite(float(item_extent)) or item_extent <= 0):
        raise ValueError("item_extent must be a positive number")
    if isinstance(overscan, bool) or not isinstance(overscan, int) or overscan < 0:
        raise ValueError("overscan must be a non-negative integer")


def _validate_native_colors(colors):
    if isinstance(colors, (str, bytes)) or not isinstance(colors, Sequence):
        raise TypeError("native_colors must be a sequence of ARGB integers")
    for color in colors:
        if isinstance(color, bool) or not isinstance(color, int):
            raise TypeError("native_colors entries must be ARGB integers")
        if not 0 <= color <= 0xFFFFFFFF:
            raise ValueError("native_colors entries must be between 0 and 0xFFFFFFFF")


def _validate_spacing(spacing):
    if (isinstance(spacing, bool) or not isinstance(spacing, (int, float))
            or not isfinite(float(spacing)) or spacing < 0):
        raise ValueError("spacing must be a finite non-negative number")


class LazyVerticalGrid(CatalogComponent):
    """Responsive grid; item-builder mode materializes visible rows only."""

    role = "row"

    def build(self):
        item_builder = getattr(self, "item_builder", None)
        if item_builder is not None:
            item_count = getattr(self, "item_count", None)
            columns = getattr(self, "columns", 2)
            if isinstance(columns, bool) or not isinstance(columns, int) or columns < 1:
                raise ValueError("columns must be a positive integer")
            item_extent = getattr(self, "item_extent", 160)
            overscan = getattr(self, "overscan", 1)
            _validate_lazy_source(item_count, item_builder, item_extent, overscan)
            gap = getattr(self, "gap", self.theme.space_2)
            _validate_spacing(gap)
            row_count = ceil(item_count / columns)

            def build_row(row_index):
                start = row_index * columns
                cells = [
                    _as_node(item_builder(index))
                    for index in range(start, min(item_count, start + columns))
                ]
                return LayoutNode(
                    "grid", cells, grid_columns=columns,
                    grid_column_gap=gap, height=item_extent,
                    accessibility_role="group",
                )

            result = LazyColumn(
                item_count=row_count,
                item_builder=build_row,
                item_extent=item_extent,
                overscan=overscan,
                spacing=gap,
                width=getattr(self, "width", None),
                height=getattr(self, "height", None),
                theme=self.theme,
                key=self.key,
            ).build()
            result.accessibility_label = getattr(self, "title", None) or "Grid"
            return self.apply_modifier(result)
        items = getattr(self, "items", None)
        if items is None:
            items = getattr(self, "children", ())
        nodes = [_as_node(item) for item in (items or ())]
        columns = getattr(self, "columns", 2)
        if isinstance(columns, bool) or not isinstance(columns, int) or columns < 1:
            raise ValueError("columns must be a positive integer")
        gap = getattr(self, "gap", self.theme.space_2)
        grid = LayoutNode(
            "grid", nodes, grid_columns=columns,
            grid_min_column_width=getattr(self, "min_column_width", None),
            grid_column_gap=gap, grid_row_gap=gap,
            width=getattr(self, "width", None), key=self.key,
            accessibility_role="list",
            accessibility_label=getattr(self, "title", None) or "Grid",
        )
        title = getattr(self, "title", None)
        if title:
            grid = LayoutNode.column(
                Text(str(title), role="title-small", theme=self.theme).build(),
                grid, spacing=self.theme.space_2, key=self.key,
                accessibility_role="group",
            )
        return self.apply_modifier(grid)


class LazyHorizontalGrid(CatalogComponent):
    """Horizontally scrolling grid; item-builder mode materializes visible columns."""

    role = "row"

    def build(self):
        item_builder = getattr(self, "item_builder", None)
        if item_builder is not None:
            item_count = getattr(self, "item_count", None)
            rows = getattr(self, "rows", 2)
            if isinstance(rows, bool) or not isinstance(rows, int) or rows < 1:
                raise ValueError("rows must be a positive integer")
            item_extent = getattr(self, "item_extent", 160)
            overscan = getattr(self, "overscan", 1)
            _validate_lazy_source(item_count, item_builder, item_extent, overscan)
            gap = getattr(self, "gap", self.theme.space_2)
            _validate_spacing(gap)
            column_count = ceil(item_count / rows)

            def build_column(column_index):
                start = column_index * rows
                cells = [
                    _as_node(item_builder(index))
                    for index in range(start, min(item_count, start + rows))
                ]
                return LayoutNode.column(
                    *cells, spacing=gap, width=item_extent,
                    accessibility_role="group",
                )

            result = LazyRow(
                item_count=column_count,
                item_builder=build_column,
                item_extent=item_extent,
                overscan=overscan,
                spacing=gap,
                width=getattr(self, "width", None),
                height=getattr(self, "height", None),
                theme=self.theme,
                key=self.key,
            ).build()
            result.accessibility_label = getattr(self, "title", None) or "Horizontal grid"
            return self.apply_modifier(result)
        items = getattr(self, "items", None)
        if items is None:
            items = getattr(self, "children", ())
        nodes = [_as_node(item) for item in (items or ())]
        rows = getattr(self, "rows", 2)
        if isinstance(rows, bool) or not isinstance(rows, int) or rows < 1:
            raise ValueError("rows must be a positive integer")
        gap = getattr(self, "gap", self.theme.space_2)
        # A fixed row count is represented by a grid whose column count grows
        # with the supplied content, then clipped and scrolled horizontally.
        columns = max(1, (len(nodes) + rows - 1) // rows)
        grid = LayoutNode(
            "grid", nodes, grid_columns=columns,
            grid_column_gap=gap, grid_row_gap=gap,
            key=self.key, accessibility_role="list",
            accessibility_label=getattr(self, "title", None) or "Horizontal grid",
        )
        viewport = LayoutNode.scroll(
            grid, width=getattr(self, "width", None),
            height=getattr(self, "height", None), scroll_axis="horizontal",
            key=self.key,
        )
        return self.apply_modifier(viewport)


class Gallery(LazyVerticalGrid):
    """Simple eager gallery layout with a three-column default."""

    def build(self):
        if not hasattr(self, "columns"):
            self.columns = 3
        return super().build()


class BoxWithConstraints(CatalogComponent):
    def build(self):
        from layout import Constraints
        width, height = getattr(self, "width", None), getattr(self, "height", None)
        constraints = Constraints(max_width=width if width is not None else float("inf"),
                                  max_height=height if height is not None else float("inf"))
        child = self.builder(constraints) if hasattr(self, "builder") else getattr(self, "child", "")
        return LayoutNode.column(_as_node(child), width=width, height=height, key=self.key)


class MasonryGrid(CatalogComponent):
    def build(self):
        count = getattr(self, "columns", 2)
        if type(count) is not int or count <= 0:
            raise ValueError("Columns must be positive")
        spacing = getattr(self, "spacing", self.theme.space_2)
        lanes = [LayoutNode.column(weight=1, spacing=spacing) for _ in range(count)]
        heights = [0.0]*count
        for item in getattr(self, "items", getattr(self, "children", ())):
            node = _as_node(item)
            lane = min(range(count), key=heights.__getitem__)
            lanes[lane].children.append(node)
            heights[lane] += (node.height if isinstance(node.height, (int, float)) else 48) + spacing
        return LayoutNode.row(*lanes, spacing=spacing, key=self.key)


class LazyStaggeredGrid(CatalogComponent):
    def build(self):
        columns = getattr(self, "columns", 2)
        if type(columns) is not int or columns < 1:
            raise ValueError("Columns must be positive")
        items = getattr(self, "items", ())
        count = getattr(self, "item_count", len(items))
        builder = getattr(self, "item_builder", items.__getitem__)
        batch = columns*getattr(self, "rows_per_batch", 3)
        if batch <= 0:
            raise ValueError("Batch size must be positive")
        def build_batch(i):
            return MasonryGrid(columns=columns, theme=self.theme,
                items=[builder(j) for j in range(i*batch, min(count, (i+1)*batch))])
        return LazyColumn(item_count=ceil(count/batch), item_builder=build_batch,
            item_extent=getattr(self, "batch_extent", 240), height=getattr(self, "height", 480),
            width=getattr(self, "width", None), theme=self.theme, key=self.key).build()


class StickyHeader(CatalogComponent):
    footer = False

    def build(self):
        bar = _as_node(getattr(self, "child", getattr(self, "title", "")))
        content = _as_node(getattr(self, "content", ""))
        body = LayoutNode.scroll(content, height=getattr(self, "height", 320), scroll_axis="vertical")
        return LayoutNode.column(*( [body, bar] if self.footer else [bar, body]), key=self.key)


class StickyFooter(StickyHeader):
    footer = True
from .media import Carousel

__all__ = ["BoxWithConstraints", "Carousel", "Gallery", "LazyColumn", "LazyHorizontalGrid", "LazyRow", "LazyStaggeredGrid", "LazyVerticalGrid", "MasonryGrid", "StickyFooter", "StickyHeader"]
