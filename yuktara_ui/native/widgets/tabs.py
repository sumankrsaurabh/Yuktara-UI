"""Tab navigation: TabItem and Tabs."""
from __future__ import annotations

from ..composition_local import LocalTheme

from dataclasses import dataclass, field
from typing import Callable, Sequence

from ..design_rules import LayoutRules
from ..layout import Alignment, Insets, LayoutNode, Size
from ..theme import NativeTheme
from ._base import _node, _text_node
from ._keycodes import (
    _ACTIVATE_KEYS,
    _KEY_END,
    _KEY_HOME,
    _KEY_LEFT,
    _KEY_RIGHT,
    _unmodified,
)
from .display import Label


def _rules(theme: NativeTheme) -> LayoutRules:
    return getattr(theme, "rules", LayoutRules())


@dataclass
class TabItem:
    label: str
    content: object | None = None
    disabled: bool = False
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("TabItem label must be a non-empty string")
        if not isinstance(self.disabled, bool):
            raise TypeError("TabItem disabled must be a boolean")
        if self.key is not None and (not isinstance(self.key, str) or not self.key):
            raise ValueError("TabItem key must be a non-empty string or None")


@dataclass
class Tabs:
    """Accessible horizontal tabs with arrow, Home and End keyboard navigation."""
    tabs: Sequence[TabItem | str]
    value: str | None = None
    on_change: Callable[[str], None] | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if isinstance(self.tabs, (str, bytes)):
            raise TypeError("Tabs tabs must be a sequence of TabItem or tab label strings")
        normalized: list[TabItem] = []
        for item in self.tabs:
            if isinstance(item, TabItem):
                normalized.append(item)
            elif isinstance(item, str):
                normalized.append(TabItem(item))
            else:
                raise TypeError("Tabs entries must be TabItem instances or strings")
        self.tabs = tuple(normalized)

        labels = [item.label for item in self.tabs]
        if not labels or len(set(labels)) != len(labels):
            raise ValueError("Tabs require unique labels")
        enabled = [item.label for item in self.tabs if not item.disabled]
        if not enabled:
            raise ValueError("Tabs require at least one enabled tab")
        if self.value is None:
            self.value = enabled[0]
        if self.value not in labels:
            raise ValueError("Tabs value must match a tab label")
        if self._item(self.value).disabled:
            raise ValueError("Tabs value cannot refer to a disabled tab")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("Tabs on_change must be callable")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        self._root: LayoutNode | None = None
        self._tablist: LayoutNode | None = None
        self._group_focused = False
        self._tab_nodes: dict[str, LayoutNode] = {}
        self._panel_cache: dict[str, LayoutNode] = {}

    def _item(self, label: str) -> TabItem:
        return next(tab for tab in self.tabs if tab.label == label)

    def _select(self, label: str) -> None:
        item = self._item(label)
        if item.disabled or label == self.value:
            return
        self.value = label
        self._sync()
        if self.on_change is not None:
            self.on_change(label)

    def _move(self, direction: int) -> None:
        enabled = [tab.label for tab in self.tabs if not tab.disabled]
        current = enabled.index(self.value)
        self._select(enabled[(current + direction) % len(enabled)])

    def _sync_focus_state(self) -> None:
        tablist = self._tablist
        for item in self.tabs:
            node = self._tab_nodes.get(item.label)
            if node is None:
                continue
            active = item.label == self.value
            node.accessibility_focused = self._group_focused and active
            node.focus_visible = bool(
                self._group_focused and tablist is not None
                and tablist.focus_visible and active
            )
        if tablist is not None:
            tablist.accessibility_focused = False

    def _on_focus(self, _event=None) -> None:
        self._group_focused = True
        self._sync_focus_state()

    def _on_blur(self, _event=None) -> None:
        self._group_focused = False
        self._sync_focus_state()

    def _tablist_key(self, event) -> bool:
        key = getattr(event, "key", None)
        if key is None:
            return False
        keycode = getattr(key, "keycode", key)
        mod = int(getattr(key, "mod", getattr(event, "mod", 0)) or 0)
        if not _unmodified(mod):
            return False
        enabled = [tab.label for tab in self.tabs if not tab.disabled]
        if keycode == _KEY_LEFT:
            self._move(-1)
        elif keycode == _KEY_RIGHT:
            self._move(1)
        elif keycode == _KEY_HOME:
            self._select(enabled[0])
        elif keycode == _KEY_END:
            self._select(enabled[-1])
        elif keycode in _ACTIVATE_KEYS:
            self._select(self.value)
        else:
            return False
        return True

    def _content_node(self) -> LayoutNode:
        current = self._item(self.value)
        cached = self._panel_cache.get(current.label)
        if cached is not None:
            return cached
        if current.content is None:
            panel_box = LayoutNode.box(
                height=1,
                intrinsic_size=Size(1, 1),
                accessibility_role="tabpanel",
                accessibility_label=f"{current.label} panel",
            )
        else:
            if isinstance(current.content, str):
                panel = Label(current.content, theme=self.theme).build()
            else:
                panel = _node(current.content)
            panel_box = LayoutNode.box(
                panel,
                accessibility_role="tabpanel",
                accessibility_label=f"{current.label} panel",
            )
        self._panel_cache[current.label] = panel_box
        return panel_box

    def _sync(self) -> None:
        for item in self.tabs:
            node = self._tab_nodes.get(item.label)
            if node is not None:
                selected = item.label == self.value
                node.background = self.theme.primary_soft if selected else None
                node.text_color = (
                    self.theme.disabled_text if item.disabled else
                    (self.theme.primary if selected else self.theme.muted)
                )
                node.font_weight = "semibold" if selected else "medium"
                node.accessibility_selected = selected
                node.accessibility_disabled = item.disabled
        if self._root is not None:
            self._root.children[1] = self._content_node()
        self._sync_focus_state()

    def build(self) -> LayoutNode:
        r = _rules(self.theme)
        self._tab_nodes = {}
        self._panel_cache = {}
        nodes: list[LayoutNode] = []
        for item in self.tabs:
            selected = item.label == self.value
            node = _text_node(
                item.label,
                color=(
                    self.theme.disabled_text if item.disabled else
                    (self.theme.primary if selected else self.theme.muted)
                ),
                size=self.theme.type_label_large,
                weight="semibold" if selected else "medium",
                font=self.theme.font,
                padding=Insets.symmetric(
                    horizontal=self.theme.space_4,
                    vertical=self.theme.space_3,
                ),
                vertical_align="center",
                background=self.theme.primary_soft if selected else None,
                radius=self.theme.radius_small,
                role="tab",
                label=item.label,
                selected=selected,
                disabled=item.disabled,
                key=item.key,
                on_click=None if item.disabled else (
                    lambda _event, label=item.label: self._select(label)
                ),
            )
            node._tab_group_roving = True
            if not item.disabled:
                # Keep the former per-tab callback callable for direct integrations.
                # InputDispatcher skips roving tab children and routes keys to tablist.
                node.on_key_down = self._tablist_key
                node.focus_ring_color = self.theme.focus
                node.focus_ring_width = 2

                def sync_surface(state="idle", target=node, tab=item):
                    if tab.label == self.value:
                        target.background = self.theme.primary_soft
                    elif state == "hover":
                        target.background = self.theme.surface_container_low
                    elif state == "pressed":
                        target.background = self.theme.surface_container_high
                    else:
                        target.background = None

                node.on_pointer_enter = lambda _event=None, sync=sync_surface: sync("hover")
                node.on_pointer_down = lambda _event=None, sync=sync_surface: sync("pressed")
                node.on_pointer_up = lambda _event=None, sync=sync_surface: sync("hover")
                node.on_pointer_leave = lambda _event=None, sync=sync_surface: sync("idle")
            else:
                node.focus_ring_color = None
                node.focus_ring_width = 0
            self._tab_nodes[item.label] = node
            nodes.append(node)
        self._group_focused = False
        tablist = LayoutNode.row(
            *nodes,
            spacing=r.space(1),
            cross_align=Alignment.CENTER,
            accessibility_role="tablist",
            accessibility_label="Tabs",
            accessibility_orientation="horizontal",
            on_key_down=self._tablist_key,
            on_focus=self._on_focus,
            on_blur=self._on_blur,
        )
        tablist.focus_ring_color = self.theme.focus
        tablist.focus_ring_width = 0
        self._tablist = tablist
        self._root = LayoutNode.column(
            tablist,
            self._content_node(),
            spacing=r.space(3),
            key=self.key,
            accessibility_role="group",
            accessibility_label="Tabbed content",
        )
        self._sync_focus_state()
        return self._root