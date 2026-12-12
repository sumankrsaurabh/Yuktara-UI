"""Fresh layout containers using shared spacing and surface tokens."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from layout import Alignment, Insets, LayoutNode, MainAxisAlignment
from ._base import Component
from .display import AspectRatio, Text, _as_node


@dataclass
class Container(Component):
    child: Any = None
    padding: Insets = Insets.all(16)
    background: int | None = None
    radius: float | None = None
    width: float | str | None = None
    height: float | str | None = None
    border_color: int | None = None
    border_width: float = 1
    margin: Insets | float | None = None
    children: tuple[Any, ...] | None = None

    def __post_init__(self):
        super().__post_init__()
        if self.child is not None and self.children is not None:
            raise ValueError("Container cannot specify both child and children")
        if isinstance(self.margin, (int,float)):
            self.margin = Insets.all(float(self.margin))

    def build(self):
        if self.child is not None and self.children is not None:
            raise ValueError("Container cannot specify both child and children")
        children = (self.child,) if self.children is None and self.child is not None else tuple(self.children or ())
        content = children[0] if len(children)==1 else LayoutNode.column(*[_as_node(c) for c in children])
        if len(children)==1:
            content = _as_node(content)
        styled = LayoutNode.box(
            content,
            width=self.width,
            height=self.height,
            padding=self.padding,
            background=self.theme.surface if self.background is None else self.background,
            radius=self.theme.radius_large if self.radius is None else self.radius,
            border_color=self.border_color or self.theme.outline_variant,
            border_width=self.border_width,
            key=self.key,
            accessibility_role="group",
        )
        outer = styled if self.margin is None else LayoutNode.box(
            styled,
            padding=self.margin,
            accessibility_role="group",
            key=self.key,
        )
        return outer


@dataclass
class Spacer(Component):
    width: float = 0
    height: float = 0
    flex: float | None = None

    def __post_init__(self):
        super().__post_init__()
        if self.flex is not None:
            if isinstance(self.flex, bool) or not isinstance(self.flex, (int, float)) or self.flex < 0:
                raise ValueError("flex must be a non-negative number")

    def build(self):
        node = LayoutNode.box(width=self.width, height=self.height, key=self.key)
        if self.flex is not None:
            node.weight = self.flex
        elif self.width == 0 and self.height == 0:
            node.weight = 1
        return node


@dataclass
class FlowRow(Component):
    children: tuple[Any, ...] = ()
    spacing: float | None = None
    wrap_spacing: float | None = None
    align: Alignment = Alignment.CENTER

    def build(self):
        nodes = [_as_node(child) for child in self.children]
        return LayoutNode.row(
            *nodes,
            spacing=self.theme.space_2 if self.spacing is None else self.spacing,
            wrap_spacing=self.theme.space_2 if self.wrap_spacing is None else self.wrap_spacing,
            flex_wrap=True,
            cross_align=self.align,
            key=self.key,
        )


@dataclass
class FlowColumn(Component):
    children: tuple[Any, ...] = ()
    spacing: float | None = None

    def build(self):
        return LayoutNode.column(
            *[_as_node(child) for child in self.children],
            spacing=self.theme.space_3 if self.spacing is None else self.spacing,
            key=self.key,
        )


@dataclass
class Grid(Component):
    children: tuple[Any, ...] = ()
    columns: int = 2
    gap: float | None = None
    min_column_width: float | None = None
    column_gap: float | None = None
    row_gap: float | None = None

    def __post_init__(self):
        super().__post_init__()
        if isinstance(self.columns, bool) or not isinstance(self.columns,int) or self.columns<1:
            raise ValueError("columns must be a positive integer")
        if self.min_column_width is not None and (isinstance(self.min_column_width,bool) or not isinstance(self.min_column_width,(int,float)) or self.min_column_width<=0):
            raise ValueError("min_column_width must be positive")

    def build(self):
        return LayoutNode("grid", [_as_node(child) for child in self.children],
                          grid_columns=self.columns,
                          grid_min_column_width=self.min_column_width,
                          grid_column_gap=(self.column_gap if self.column_gap is not None else self.gap if self.gap is not None else self.theme.space_2),
                          grid_row_gap=(self.row_gap if self.row_gap is not None else self.gap if self.gap is not None else self.theme.space_2),
                          key=self.key)


@dataclass
class Row(Component):
    children: tuple[Any, ...] = ()
    spacing: float = 8
    align: Alignment = Alignment.CENTER

    def build(self):
        return LayoutNode.row(*[_as_node(c) for c in self.children], spacing=self.spacing,
                              cross_align=self.align, key=self.key)


@dataclass
class Column(Component):
    children: tuple[Any, ...] = ()
    spacing: float = 8

    def build(self):
        return LayoutNode.column(*[_as_node(c) for c in self.children], spacing=self.spacing,
                                 key=self.key)


@dataclass
class Stack(Component):
    children: tuple[Any, ...] = ()

    def build(self):
        return LayoutNode.stack(*[_as_node(c) for c in self.children], key=self.key)


GridItem = Container
Positioned = Container
GoldenSplit = FlowRow
ConstraintLayout = Grid
MasonryGrid = Grid


def row(*children, spacing: float = 8, **kwargs):
    return LayoutNode.row(*[_as_node(child) for child in children], spacing=spacing,
                           cross_align=Alignment.CENTER, **kwargs)


def column(*children, spacing: float = 8, **kwargs):
    return LayoutNode.column(*[_as_node(child) for child in children], spacing=spacing, **kwargs)


def stack(*children, **kwargs):
    return LayoutNode.stack(*[_as_node(child) for child in children], **kwargs)


__all__ = ["AspectRatio", "Column", "ConstraintLayout", "Container", "FlowColumn", "FlowRow", "GoldenSplit", "Grid", "GridItem", "MasonryGrid", "Positioned", "Row", "Spacer", "Stack", "column", "row", "stack"]
