"""Collection components built on shared row and grid patterns."""
from core.units import dp
from . import button as _buttons
from ._component_base import LayoutDimension
from compose.modifier import Modifier
from dataclasses import dataclass
from typing import Any, Callable, Sequence

from ._base import WidgetComponent
from .gestures import Reorderable, ScrollContainer, SwipeToReveal
from .data_views import Table, TreeItem, TreeView
from .lazy import Gallery, LazyColumn, LazyHorizontalGrid, LazyRow, LazyStaggeredGrid, LazyVerticalGrid
from .surfaces import ListTile
from .media import Carousel
from ._catalog import CatalogComponent, component_type

class SelectableListItem(CatalogComponent):
    """List row with explicit selected, disabled, and selection callback state."""

    role = "list_item"

    def build(self):
        title = str(getattr(self, "title", None) or getattr(self, "label", ""))
        subtitle = getattr(self, "subtitle", None) or getattr(self, "description", None)
        leading = getattr(self, "leading", None)
        trailing = getattr(self, "trailing", None)
        disabled = bool(getattr(self, "disabled", False))
        selected = bool(getattr(self, "selected", False))
        on_click = getattr(self, "on_click", None)
        on_select = getattr(self, "on_select", None)

        from .display import Text, _as_node
        from ._base import _interactive, _row
        from layout import Insets, LayoutNode

        children = []
        if leading is not None:
            children.append(_as_node(leading))
        label_color = self.theme.disabled_text if disabled else (
            self.theme.primary if selected else self.theme.foreground
        )
        labels = [Text(title, role="body", color=label_color,
                       weight="semibold" if selected else "medium",
                       theme=self.theme).build()]
        if subtitle:
            labels.append(Text(str(subtitle), role="caption",
                               color=self.theme.disabled_text if disabled else self.theme.muted,
                               theme=self.theme).build())
        children.append(LayoutNode.column(*labels, spacing=2, weight=1))
        if trailing is not None:
            children.append(_as_node(trailing))
        node = _row(
            *children, spacing=self.theme.space_3,
            padding=Insets.symmetric(vertical=self.theme.space_2,
                                     horizontal=self.theme.space_3),
            min_height=48,
            background=self.theme.primary_soft if selected else None,
            radius=self.theme.radius_medium, key=self.key,
            accessibility_role="option", accessibility_label=title,
            accessibility_selected=selected,
        )

        def activate(event=None):
            if disabled:
                return
            self.selected = not bool(getattr(self, "selected", False))
            node.accessibility_selected = self.selected
            node.background = self.theme.primary_soft if self.selected else None
            if on_select is not None:
                on_select(self.selected)
            if on_click is not None:
                on_click(event)

        node = _interactive(node, self.theme, disabled=disabled,
                            on_click=activate if on_select is not None or on_click is not None else None)
        return node


@dataclass
class SwipeableListItem(WidgetComponent):
    title: str
    action: Any
    subtitle: str | None = None
    on_click: Callable | None = None
    on_change: Callable[[bool], None] | None = None
    action_width: float = 88

    def build(self):
        item = ListTile(self.title, subtitle=self.subtitle, on_click=self.on_click, theme=self.theme)
        return SwipeToReveal(item, self.action, action_width=self.action_width,
                             on_change=self.on_change, key=self.key, theme=self.theme).build()


@dataclass
class ReorderableList(WidgetComponent):
    items: Sequence[Any]
    on_move: Callable[[int, int], None] | None = None
    row_height: float = 48
    height = LayoutDimension(240)

    def build(self):
        rows = Reorderable(self.items, on_move=self.on_move, row_height=self.row_height, theme=self.theme)
        return ScrollContainer(rows, modifier=Modifier().height(dp(self.height)), key=self.key, theme=self.theme).build()


@dataclass
class ExpandableList(WidgetComponent):
    title: str = "Items"
    items: Sequence[Any] = ()
    expanded: bool = False
    on_change: Callable | None = None

    def build(self):
        from layout import LayoutNode
        from .display import _as_node
        def toggle(event=None):
            self.expanded = not self.expanded
            refresh()
            if self.on_change:
                self.on_change(self.expanded)
        def refresh():
            header.accessibility_expanded = self.expanded
            root.children[1:] = list(map(_as_node, self.items)) if self.expanded else []
        header = _buttons.Button(toggle, self.title, theme=self.theme)
        root = LayoutNode.column(header, key=self.key)
        refresh()
        return root
GroupedList = component_type("GroupedList", "surface")

__all__ = ["ExpandableList", "ReorderableList", "SelectableListItem", "SwipeableListItem"]
