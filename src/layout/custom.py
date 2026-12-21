"""Public contracts for layouts composed from measurable child nodes."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

from .geometry import Constraints, Rect, Size
from .node import LayoutNode

MeasureChild = Callable[[LayoutNode, Constraints], Size]


@dataclass(frozen=True)
class CustomLayout:
    """Measure and place a node's children without depending on engine internals.

    ``measure`` receives the children, parent constraints, and a callback for
    measuring each child. ``place`` receives the children and the node's content
    bounds and returns one absolute rectangle per child, in the same order.
    """

    measure: Callable[[tuple[LayoutNode, ...], Constraints, MeasureChild], Size]
    place: Callable[[tuple[LayoutNode, ...], Rect], Sequence[Rect]]

    def __post_init__(self) -> None:
        if not callable(self.measure):
            raise TypeError("measure must be callable")
        if not callable(self.place):
            raise TypeError("place must be callable")


__all__ = ["CustomLayout", "MeasureChild"]
