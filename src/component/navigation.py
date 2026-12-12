"""Navigation components for compact, medium, and expanded windows."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

from layout import Alignment, Insets, LayoutNode
from ._base import Component, _row
from ._catalog import component_type
from .display import Text
from .button import IconButton


@dataclass
class NavigationItem:
    label: str
    icon: str | None = None
    badge: str | int | None = None
    key: str | None = None


@dataclass
class NavigationScaffold(Component):
    content: object = None
    top_bar: object = None
    bottom_bar: object = None
    drawer: object = None

    def build(self):
        from .display import _as_node
        children = []
        for child in (self.top_bar, self.content, self.bottom_bar):
            if child is not None:
                children.append(_as_node(child))
        return LayoutNode.column(*children, key=self.key,
                                 accessibility_role="application")


@dataclass
class NavigationDrawer(Component):
    items: Sequence[NavigationItem | str] = ()
    selected: str | int | None = None
    on_select: Callable[[NavigationItem], None] | None = None
    modal: bool = False

    def __post_init__(self):
        super().__post_init__()
        normalized=[]
        keys=set()
        for item in self.items:
            obj=item if isinstance(item,NavigationItem) else NavigationItem(str(item))
            key=obj.key or obj.label
            if key in keys:
                raise ValueError("NavigationDrawer item keys must be unique")
            keys.add(key)
            normalized.append(obj)
        self.items=normalized
        if self.selected is not None:
            if isinstance(self.selected,int):
                if self.selected<0 or self.selected>=len(normalized):
                    raise ValueError("selected index is out of range")
            elif self.selected not in {item.label for item in normalized}:
                raise ValueError("unknown navigation selection")

    def build(self):
        t = self.theme
        rows = []
        for index, item in enumerate(self.items):
            item = item if isinstance(item, NavigationItem) else NavigationItem(str(item))
            selected = (item.label == self.selected if isinstance(self.selected,str) else index == (self.selected or 0))
            row = _row(Text(item.label, color=t.primary if selected else t.foreground,
                            weight="semibold" if selected else "medium", theme=t).build(),
                       padding=Insets.symmetric(horizontal=t.space_3, vertical=t.space_2),
                       min_height=48,
                       background=t.primary_soft if selected else None,
                       radius=t.radius_pill,
                       accessibility_role="navigationitem",
                       accessibility_label=item.label,
                       accessibility_selected=selected,
                       on_click=lambda _e=None, i=index: self._select(i))
            rows.append(row)
        root=LayoutNode.column(*rows, spacing=t.space_1,
                                 padding=Insets.all(t.space_2),
                                 background=t.surface_container_low,
                                 radius=t.radius_large, key=self.key,
                                 accessibility_role="navigation")
        self._built_root=root
        return root

    def _select(self, index):
        item = self.items[index]
        item = item if isinstance(item,NavigationItem) else NavigationItem(str(item))
        self.selected = item.label
        if hasattr(self,"_built_root"):
            for row,item_obj in zip(self._built_root.children,self.items):
                selected=(item_obj.label==item.label)
                row.accessibility_selected=selected
                row.background=self.theme.primary_soft if selected else None
        if self.on_select:
            self.on_select(item)


NavigationBar = component_type("NavigationBar", "navigation")
NavigationRail = component_type("NavigationRail", "navigation")
NavigationMenu = component_type("NavigationMenu", "navigation")
BackNavigation = component_type("BackNavigation", "button")

__all__ = ["BackNavigation", "NavigationBar", "NavigationDrawer", "NavigationItem", "NavigationMenu", "NavigationRail", "NavigationScaffold"]
