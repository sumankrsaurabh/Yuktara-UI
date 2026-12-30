"""Fresh layout containers using shared spacing and surface tokens."""
from __future__ import annotations

from ._component_base import LayoutDimension
from dataclasses import KW_ONLY, dataclass
from typing import Any

from layout import Alignment, Insets, LayoutNode, MainAxisAlignment
from ._base import WidgetComponent
from .display import AspectRatio, Text, _as_node


@dataclass
class Container(WidgetComponent):
    child: Any = None
    padding: Insets = Insets.all(16)
    background: int | None = None
    radius: float | None = None
    width = LayoutDimension(None)
    height = LayoutDimension(None)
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
class Spacer(WidgetComponent):
    def build(self):
        fixed = self.modifier is not None and self.modifier.content_size() != (None, None)
        return LayoutNode.box(width=0, height=0, weight=0 if fixed else 1, key=self.key)


@dataclass
class FlowRow(WidgetComponent):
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
class FlowColumn(WidgetComponent):
    children: tuple[Any, ...] = ()
    spacing: float | None = None

    def build(self):
        return LayoutNode.column(
            *[_as_node(child) for child in self.children],
            spacing=self.theme.space_3 if self.spacing is None else self.spacing,
            key=self.key,
        )


@dataclass
class Grid(WidgetComponent):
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
class Row(WidgetComponent):
    children: tuple[Any, ...] = ()
    _: KW_ONLY
    spacing: float = 8
    align: Alignment = Alignment.CENTER
    horizontal_arrangement: MainAxisAlignment = MainAxisAlignment.START
    vertical_alignment: Alignment | None = None
    flex_wrap: bool = False
    wrap_spacing: float = 0

    def build(self):
        return LayoutNode.row(*[_as_node(c) for c in self.children], spacing=self.spacing,
                              cross_align=self.vertical_alignment or self.align,
                              main_align=self.horizontal_arrangement, flex_wrap=self.flex_wrap,
                              wrap_spacing=self.wrap_spacing, key=self.key)


@dataclass
class Column(WidgetComponent):
    children: tuple[Any, ...] = ()
    _: KW_ONLY
    spacing: float = 8
    vertical_arrangement: MainAxisAlignment = MainAxisAlignment.START
    horizontal_alignment: Alignment = Alignment.STRETCH

    def build(self):
        return LayoutNode.column(*[_as_node(c) for c in self.children], spacing=self.spacing,
                                 main_align=self.vertical_arrangement, cross_align=self.horizontal_alignment,
                                 key=self.key)


@dataclass
class Stack(WidgetComponent):
    children: tuple[Any, ...] = ()

    def build(self):
        return LayoutNode.stack(*[_as_node(c) for c in self.children], key=self.key)


@dataclass
class GridItem(Container):
    column_span: int = 1
    row_span: int = 1

    def build(self):
        if min(self.column_span, self.row_span) < 1:
            raise ValueError("Spans must be positive")
        node = super().build()
        node.grid_column_span = self.column_span
        node.grid_row_span = self.row_span
        return node


@dataclass
class Positioned(Container):
    left: float | None = None
    top: float | None = None
    right: float | None = None
    bottom: float | None = None

    def build(self):
        node = super().build()
        node.position = "absolute"
        node.left, node.top, node.right, node.bottom = self.left, self.top, self.right, self.bottom
        return node


class GoldenSplit(FlowRow):
    def build(self):
        if len(self.children) != 2:
            raise ValueError("GoldenSplit needs two children")
        a, b = map(_as_node, self.children)
        a.weight, b.weight = (1+5**0.5)/2, 1
        return LayoutNode.row(a, b, spacing=self.spacing or 0, key=self.key)


@dataclass
class ConstraintLayout(Grid):
    constraints: tuple = ()

    def build(self):
        if not self.constraints:
            return super().build()
        if len(self.constraints) != len(self.children):
            raise ValueError("Provide one edge constraint mapping per child")
        children = []
        for child, edges in zip(self.children, self.constraints):
            node = _as_node(child)
            node.position = "absolute"
            for edge, value in edges.items():
                if edge not in ("left", "top", "right", "bottom", "width", "height"):
                    raise ValueError(f"Unknown constraint {edge}")
                setattr(node, edge, value)
            children.append(node)
        return LayoutNode.stack(*children, key=self.key)
MasonryGrid = Grid


def row(*children, spacing: float = 8, **kwargs):
    return LayoutNode.row(*[_as_node(child) for child in children], spacing=spacing,
                           cross_align=Alignment.CENTER, **kwargs)


def column(*children, spacing: float = 8, **kwargs):
    return LayoutNode.column(*[_as_node(child) for child in children], spacing=spacing, **kwargs)


def stack(*children, **kwargs):
    return LayoutNode.stack(*[_as_node(child) for child in children], **kwargs)


__all__ = ["AspectRatio", "Column", "ConstraintLayout", "Container", "FlowColumn", "FlowRow", "GoldenSplit", "Grid", "GridItem", "MasonryGrid", "Positioned", "Row", "Spacer", "Stack", "column", "row", "stack"]
