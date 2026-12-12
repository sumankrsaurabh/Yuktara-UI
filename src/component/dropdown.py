"""Menu and dropdown controls with a single trigger and surface style."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

from layout import Alignment, Insets, LayoutNode
from ._base import Component, _interactive, _row
from .button import IconButton
from .display import Text


@dataclass
class Dropdown(Component):
    options: Sequence[str] = ()
    value: str | None = None
    on_change: Callable[[str], None] | None = None
    placeholder: str = "Choose an option"
    width: float = 240
    disabled: bool = False

    def build(self):
        t = self.theme
        selected = self.value or self.placeholder
        label = Text(selected, color=t.foreground if self.value else t.muted,
                     theme=t).build()
        label.weight = 1
        label.min_height = t.minimum_touch_target
        label.radius = t.radius_small
        icon = IconButton("chevron-down", "Open options", theme=t).build()
        root = _row(label, icon, spacing=t.space_2,
                    padding=Insets.symmetric(horizontal=t.space_2, vertical=t.space_1),
                    width=self.width, height=44, background=t.surface,
                    radius=t.radius_medium, border_color=t.outline_variant,
                    border_width=1, key=self.key,
                    accessibility_role="combobox", accessibility_label=self.placeholder,
                    accessibility_value=selected,
                    accessibility_disabled=self.disabled,
                    on_click=None if self.disabled else self._activate)
        _interactive(root, t, disabled=self.disabled, on_click=self._activate)
        return root

    def _activate(self, _event=None):
        if self.options:
            index = self.options.index(self.value) if self.value in self.options else -1
            self.value = self.options[(index + 1) % len(self.options)]
            if self.on_change:
                self.on_change(self.value)


@dataclass
class MenuItem(Component):
    label: str
    on_click: Callable | None = None
    leading_icon: str | None = None
    disabled: bool = False

    def build(self):
        t = self.theme
        from .button import paint_icon
        children = []
        if self.leading_icon:
            icon = LayoutNode.box(width=20, height=20)
            icon.paint_callback = lambda r, n: paint_icon(r, self.leading_icon, n.bounds, t.muted, 18)
            children.append(icon)
        children.append(Text(self.label, theme=t).build())
        node = _row(*children, spacing=t.space_2,
                    padding=Insets.symmetric(horizontal=t.space_2, vertical=t.space_1),
                    min_height=40, radius=t.radius_small, key=self.key,
                    accessibility_role="menuitem", accessibility_label=self.label,
                    accessibility_disabled=self.disabled)
        return _interactive(node, t, disabled=self.disabled, on_click=self.on_click)


DropdownMenu = Dropdown
DropdownMenuItem = MenuItem
DropdownPopup = Dropdown

__all__ = ["Dropdown", "DropdownMenu", "DropdownMenuItem", "DropdownPopup", "MenuItem"]
