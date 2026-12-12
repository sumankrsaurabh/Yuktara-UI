"""Lazy and sticky collection shells sharing the library's row styling."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

from layout import LayoutNode
from ._base import Component
from .display import _as_node
from ._catalog import component_type


@dataclass
class LazyColumn(Component):
    items: Sequence[Any] = ()
    spacing: float | None = None

    def build(self):
        return LayoutNode.column(*[_as_node(item) for item in self.items],
                                 spacing=self.theme.space_2 if self.spacing is None else self.spacing,
                                 key=self.key)


@dataclass
class LazyRow(Component):
    items: Sequence[Any] = ()
    spacing: float | None = None

    def build(self):
        return LayoutNode.row(*[_as_node(item) for item in self.items],
                              spacing=self.theme.space_2 if self.spacing is None else self.spacing,
                              key=self.key)


BoxWithConstraints = component_type("BoxWithConstraints", "surface")
LazyVerticalGrid = component_type("LazyVerticalGrid", "row")
LazyHorizontalGrid = component_type("LazyHorizontalGrid", "row")
LazyStaggeredGrid = component_type("LazyStaggeredGrid", "row")
StickyHeader = component_type("StickyHeader", "surface")
StickyFooter = component_type("StickyFooter", "surface")
MasonryGrid = component_type("MasonryGrid", "row")
Carousel = component_type("Carousel", "row")
Gallery = component_type("Gallery", "row")

__all__ = ["BoxWithConstraints", "Carousel", "Gallery", "LazyColumn", "LazyHorizontalGrid", "LazyRow", "LazyStaggeredGrid", "LazyVerticalGrid", "MasonryGrid", "StickyFooter", "StickyHeader"]
