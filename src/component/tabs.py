"""Tabs with a clear selected indicator and shared baseline typography."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

from layout import Alignment, LayoutNode
from ._base import Component, _row
from .display import Text


@dataclass
class TabItem:
    label: str
    icon: str | None = None
    badge: str | int | None = None


@dataclass
class Tabs(Component):
    items: Sequence[str | TabItem] = ()
    selected: int = 0
    on_change: Callable[[int], None] | None = None
    scrollable: bool = False

    def build(self):
        t = self.theme
        nodes = []
        normalized = [item if isinstance(item, TabItem) else TabItem(str(item)) for item in self.items]
        for index, item in enumerate(normalized):
            selected = index == self.selected
            label = Text(item.label, role="label", color=t.primary if selected else t.muted,
                         weight="semibold" if selected else "medium", theme=t).build()
            node = LayoutNode.box(label, padding=__import__("layout").Insets.symmetric(horizontal=t.space_3, vertical=t.space_2),
                                  min_height=44, background=None, key=f"{self.key}:{index}" if self.key else None,
                                  accessibility_role="tab", accessibility_label=item.label,
                                  accessibility_selected=selected,
                                  on_click=lambda _e=None, i=index: self._select(i))
            if selected:
                node.border_color = t.primary
                node.border_width = 0
                node.paint_callback = lambda r, target: r.draw_rect(
                    target.bounds.x + 12, target.bounds.bottom - 2,
                    target.bounds.width - 24, 2, t.primary, radius=1
                )
            nodes.append(node)
        root = _row(*nodes, spacing=0, key=self.key,
                    accessibility_role="tablist", accessibility_orientation="horizontal")
        return root

    def _select(self, index):
        if not 0 <= index < len(self.items):
            return
        self.selected = index
        if self.on_change:
            self.on_change(index)


__all__ = ["TabItem", "Tabs"]
