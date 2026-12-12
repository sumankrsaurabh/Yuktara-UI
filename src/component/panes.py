"""Two-pane and supporting-pane responsive patterns."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from layout import Alignment, LayoutNode
from ._base import Component, _row
from ._catalog import component_type
from .display import _as_node


@dataclass
class SplitPane(Component):
    leading: Any = None
    trailing: Any = None
    leading_width: float = 240

    def build(self):
        t = self.theme
        left = _as_node(self.leading) or LayoutNode.box(width=self.leading_width, height=120)
        if left.width is None:
            left.width = self.leading_width
        right = _as_node(self.trailing) or LayoutNode.box(width=200, height=120)
        right.weight = 1
        divider = LayoutNode.box(width=1, height="100%", background=t.outline_variant)
        return self.apply_modifier(
            _row(left, divider, right, spacing=t.space_3, cross_align=Alignment.STRETCH, key=self.key)
        )


ListDetailPane = SplitPane
AdaptiveWorkspace = component_type("AdaptiveWorkspace", "row")
ListDetailItem = component_type("ListDetailItem", "list_item")
SupportingPane = component_type("SupportingPane", "surface")

__all__ = ["AdaptiveWorkspace", "ListDetailItem", "ListDetailPane", "SplitPane", "SupportingPane"]
