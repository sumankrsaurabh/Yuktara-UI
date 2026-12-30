"""Two-pane and supporting-pane responsive patterns."""
from __future__ import annotations

from ._component_base import LayoutDimension
from dataclasses import dataclass
from typing import Any

from layout import Alignment, LayoutNode
from ._base import WidgetComponent, _row
from ._catalog import component_type
from .display import _as_node


@dataclass
class SplitPane(WidgetComponent):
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
        return (
            _row(left, divider, right, spacing=t.space_3, cross_align=Alignment.STRETCH, key=self.key)
        )


ListDetailPane = SplitPane
@dataclass
class AdaptiveWorkspace(SplitPane):
    breakpoint: float = 720

    def build(self):
        from .adaptive import Responsive
        return Responsive(variants=((0, self.trailing or self.leading or ""),
                                    (self.breakpoint, super().build())),
                          key=self.key, theme=self.theme).build()


@dataclass
class ListDetailItem(WidgetComponent):
    title: str = ""
    subtitle: str | None = None
    on_click: Any = None
    selected: bool = False

    def build(self):
        from .surfaces import ListTile
        node = ListTile(self.title, subtitle=self.subtitle, on_click=self.on_click,
                        key=self.key, theme=self.theme).build()
        node.accessibility_selected = self.selected
        if self.selected:
            node.background = self.theme.primary_soft
        return node


@dataclass
class SupportingPane(WidgetComponent):
    content: Any = None
    supporting: Any = None
    width = LayoutDimension(280)

    def build(self):
        primary = _as_node(self.content) or LayoutNode.box()
        primary.weight = 1
        side = _as_node(self.supporting) or LayoutNode.box()
        side.width = self.width
        return LayoutNode.row(primary, side, spacing=self.theme.space_3, key=self.key)

__all__ = ["AdaptiveWorkspace", "ListDetailItem", "ListDetailPane", "SplitPane", "SupportingPane"]
