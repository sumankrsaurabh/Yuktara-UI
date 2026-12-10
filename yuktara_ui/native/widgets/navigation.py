"""Navigation widgets: NavigationItem, NavigationDrawer and the adaptive NavigationScaffold."""
from __future__ import annotations

from ..composition_local import LocalTheme

from dataclasses import dataclass, field
from math import isfinite
from typing import Callable, Sequence

from ..design_rules import LayoutRules, nested_radius
from ..layout import Alignment, Insets, LayoutNode, MainAxisAlignment
from ..theme import NativeTheme
from ._base import _node
from ._lucide import lucide_icon_node
from ._keycodes import _ACTIVATE_KEYS, _unmodified
from .adaptive import AdaptiveLayout, AdaptiveVariant


def _rules(theme: NativeTheme) -> LayoutRules:
    return getattr(theme, "rules", LayoutRules())


def _positive_number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite positive number")
    result = float(value)
    if not isfinite(result) or result <= 0.0:
        raise ValueError(f"{name} must be a finite positive number")
    return result


def _attach_activate_key(node: LayoutNode, callback: Callable[[], None] | None) -> None:
    if callback is None:
        return

    def key_down(event) -> bool:
        key = getattr(event, "key", None)
        code = getattr(key, "keycode", key)
        mod = int(getattr(key, "mod", getattr(event, "mod", 0)) or 0)
        if code in _ACTIVATE_KEYS and _unmodified(mod):
            callback()
            return True
        return False

    node.on_key_down = key_down


@dataclass(frozen=True)
class NavigationItem:
    label: str
    icon: str | None = None
    disabled: bool = False
    badge: str | None = None
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Navigation item label must not be empty")
        if self.icon is not None and not isinstance(self.icon, str):
            raise TypeError("NavigationItem icon must be a string or None")
        if not isinstance(self.disabled, bool):
            raise TypeError("NavigationItem disabled must be a boolean")
        if self.badge is not None and not isinstance(self.badge, str):
            raise TypeError("NavigationItem badge must be a string or None")
        if self.key is not None and (not isinstance(self.key, str) or not self.key):
            raise ValueError("NavigationItem key must be a non-empty string or None")


@dataclass
class NavigationDrawer:
    """Selectable native navigation panel with compact and expanded modes."""
    items: Sequence[NavigationItem]
    selected: str | None = None
    on_select: Callable[[NavigationItem], None] | None = None
    header: object | None = None
    footer: object | None = None
    width: float | None = None
    compact: bool = False
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        resolved_width = _rules(self.theme).sidebar_width if self.width is None else self.width
        object.__setattr__(self, "width", _positive_number(resolved_width, "NavigationDrawer width"))
        if isinstance(self.items, (str, bytes)):
            raise TypeError("items must contain NavigationItem instances")
        normalized_items = tuple(self.items)
        if not normalized_items:
            raise ValueError("NavigationDrawer needs at least one item")
        if any(not isinstance(item, NavigationItem) for item in normalized_items):
            raise TypeError("items must contain NavigationItem instances")
        object.__setattr__(self, "items", normalized_items)
        if not isinstance(self.compact, bool):
            raise TypeError("NavigationDrawer compact must be a boolean")
        if self.on_select is not None and not callable(self.on_select):
            raise TypeError("on_select must be callable")

        keys = [item.key or item.label for item in self.items]
        if len(keys) != len(set(keys)):
            raise ValueError("Navigation item keys must be unique")
        valid_targets = set(keys) | {item.label for item in self.items}
        if self.selected is not None and self.selected not in valid_targets:
            raise ValueError("selected must match an item key or label")
        self._root: LayoutNode | None = None
        self._item_nodes: dict[str, LayoutNode] = {}

    def _key(self, item: NavigationItem) -> str:
        return item.key or item.label

    def _select(self, item: NavigationItem) -> None:
        if item.disabled:
            return
        self.selected = self._key(item)
        self._sync_selection()
        if self.on_select is not None:
            self.on_select(item)

    def _sync_selection(self) -> None:
        t = self.theme
        for item in self.items:
            key = self._key(item)
            node = self._item_nodes.get(key)
            if node is None:
                continue
            selected = self.selected in {key, item.label}
            node.background = t.primary_soft if selected else None
            node.text_color = (
                t.disabled_text if item.disabled else
                t.primary if selected else t.foreground
            )
            for child in node.children:
                child.text_color = node.text_color
            node.accessibility_selected = selected

    def build(self) -> LayoutNode:
        t = self.theme
        r = _rules(t)
        drawer_children = []
        if self.header is not None:
            drawer_children.append(_node(self.header))
        self._item_nodes = {}
        for item in self.items:
            key = self._key(item)
            selected = self.selected in {key, item.label}
            action = None if item.disabled else (lambda value=item: self._select(value))
            foreground = (
                t.disabled_text if item.disabled else
                (t.primary if selected else t.foreground)
            )
            if item.icon:
                icon_node = lucide_icon_node(item.icon, r.icon_md, foreground)
                item_children = [icon_node]
                if not self.compact:
                    label = item.label + (f"   {item.badge}" if item.badge else "")
                    item_children.append(LayoutNode(
                        "text", text=label, font_family=t.font.family,
                        font_size=t.type_body_medium, text_color=foreground,
                        text_wrap=False,
                    ))
                node = LayoutNode.row(
                    *item_children,
                    spacing=r.space(2),
                    key=key,
                    cross_align=Alignment.CENTER,
                    main_align=MainAxisAlignment.CENTER if self.compact else MainAxisAlignment.START,
                    padding=Insets.symmetric(vertical=r.space(2), horizontal=r.space(3)),
                    background=t.primary_soft if selected else None,
                    radius=t.radius_small,
                    accessibility_role="navigationitem",
                    accessibility_label=item.label,
                    accessibility_disabled=item.disabled,
                    accessibility_selected=selected,
                    on_click=None if action is None else (
                        lambda _event=None, fn=action: fn()
                    ),
                )
            else:
                node = LayoutNode(
                    "text",
                    key=key,
                    text=item.label + (f"   {item.badge}" if item.badge else ""),
                    font_family=t.font.family,
                    font_size=t.type_body_medium,
                    text_color=foreground,
                    text_align="center" if self.compact else "start",
                    padding=Insets.symmetric(vertical=r.space(2), horizontal=r.space(3)),
                    background=t.primary_soft if selected else None,
                    radius=t.radius_small,
                    accessibility_role="navigationitem",
                    accessibility_label=item.label,
                    accessibility_disabled=item.disabled,
                    accessibility_selected=selected,
                    on_click=None if action is None else (
                        lambda _event=None, fn=action: fn()
                    ),
                )
            _attach_activate_key(node, action)
            node.focus_ring_color = None
            node.min_height = max(t.minimum_touch_target, r.control_height("medium"))
            node.min_width = t.minimum_touch_target
            if not item.disabled:
                node.focus_ring_color = t.focus
                node.focus_ring_width = 2.0
                def sync_item_surface(state="idle", target=node, value=item):
                    selected_now = self.selected in {self._key(value), value.label}
                    if selected_now:
                        target.background = t.primary_soft
                    elif state == "hover":
                        target.background = t.surface_container_low
                    elif state == "pressed":
                        target.background = t.surface_container_high
                    else:
                        target.background = None

                node.on_pointer_enter = lambda _event=None, sync=sync_item_surface: sync("hover")
                node.on_pointer_down = lambda _event=None, sync=sync_item_surface: sync("pressed")
                node.on_pointer_up = lambda _event=None, sync=sync_item_surface: sync("hover")
                node.on_pointer_leave = lambda _event=None, sync=sync_item_surface: sync("idle")
            self._item_nodes[key] = node
            drawer_children.append(node)
        if self.footer is not None:
            drawer_children.append(_node(self.footer))
        self._root = LayoutNode.column(
            *drawer_children,
            spacing=r.space(2),
            padding=Insets.all(r.space(2)),
            width=self.width,
            background=t.surface,
            radius=nested_radius(r.radius_sm, r.space(2)),
            border_color=t.border,
            border_width=1,
            key=self.key,
            accessibility_role="navigation",
            accessibility_label="Main navigation",
        )
        return self._root


@dataclass
class NavigationScaffold:
    """Window-adaptive navigation chrome around a persistent content view."""

    items: Sequence[NavigationItem]
    content: object
    selected: str | None = None
    on_select: Callable[[NavigationItem], None] | None = None
    min_rail_width: float | None = None
    min_drawer_width: float | None = None
    min_drawer_height: float | None = None
    drawer_width: float | None = None
    rail_width: float | None = None
    bottom_height: float | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        r = _rules(self.theme)
        defaults = {
            "min_rail_width": r.compact_max_width,
            "min_drawer_width": r.expanded_min_width,
            "min_drawer_height": r.expanded_min_height,
            "drawer_width": r.sidebar_width,
            "rail_width": r.rail_width,
            "bottom_height": r.appbar_height_regular,
        }
        for field_name, default_val in defaults.items():
            raw = getattr(self, field_name)
            val = default_val if raw is None else raw
            object.__setattr__(
                self,
                field_name,
                _positive_number(val, f"NavigationScaffold {field_name}"),
            )
        if self.min_drawer_width <= self.min_rail_width:
            raise ValueError("min_drawer_width must exceed min_rail_width")
        if self.content is None:
            raise ValueError("NavigationScaffold content cannot be None")
        if isinstance(self.items, (str, bytes)):
            raise TypeError("items must contain NavigationItem instances")
        normalized_items = tuple(self.items)
        if not normalized_items:
            raise ValueError("NavigationScaffold needs at least one item")
        if any(not isinstance(item, NavigationItem) for item in normalized_items):
            raise TypeError("items must contain NavigationItem instances")
        object.__setattr__(self, "items", normalized_items)

        keys = [item.key or item.label for item in self.items]
        if len(keys) != len(set(keys)):
            raise ValueError("Navigation item keys must be unique")
        valid_targets = set(keys) | {item.label for item in self.items}
        if self.selected is not None and self.selected not in valid_targets:
            raise ValueError("selected must match an item key or label")
        if self.on_select is not None and not callable(self.on_select):
            raise TypeError("on_select must be callable")
        self._item_nodes: dict[str, list[LayoutNode]] = {}
        self._content_node: LayoutNode | None = None
        self._root: LayoutNode | None = None

    def _key(self, item: NavigationItem) -> str:
        return item.key or item.label

    def _select(self, item: NavigationItem) -> None:
        if item.disabled:
            return
        self.selected = self._key(item)
        self._sync_selection()
        if self.on_select is not None:
            self.on_select(item)

    def _sync_selection(self) -> None:
        t = self.theme
        for item in self.items:
            key = self._key(item)
            selected = self.selected in {key, item.label}
            for node in self._item_nodes.get(key, ()):
                node.background = t.primary_soft if selected else None
                node.text_color = (
                    t.disabled_text if item.disabled else
                    t.primary if selected else t.foreground
                )
                for child in node.children:
                    child.text_color = node.text_color
                node.accessibility_selected = selected

    def _navigation_item_node(self, item: NavigationItem, mode: str) -> LayoutNode:
        t = self.theme
        r = _rules(t)
        selected = self.selected in {self._key(item), item.label}
        action = None if item.disabled else (lambda value=item: self._select(value))
        foreground = (
            t.disabled_text if item.disabled else
            (t.primary if selected else t.foreground)
        )
        if item.icon:
            icon_node = lucide_icon_node(
                item.icon, r.icon_md, foreground
            )
            if mode == "rail":
                children = [icon_node]
                factory = LayoutNode.column
                padding = Insets.symmetric(vertical=r.space(3), horizontal=r.space(2))
            elif mode == "bottom":
                label_node = LayoutNode(
                    "text", text=item.label, font_family=t.font.family,
                    font_size=t.type_label_small, text_color=foreground,
                    text_align="center", text_wrap=False,
                )
                children = [icon_node, label_node]
                factory = LayoutNode.column
                padding = Insets.symmetric(vertical=r.space(1), horizontal=r.space(1))
            else:
                label_text = item.label + (f"   {item.badge}" if item.badge else "")
                label_node = LayoutNode(
                    "text", text=label_text, font_family=t.font.family,
                    font_size=t.type_body_medium, text_color=foreground,
                    text_wrap=False,
                )
                children = [icon_node, label_node]
                factory = LayoutNode.row
                padding = Insets.symmetric(vertical=r.space(2), horizontal=r.space(3))
            node = factory(
                *children,
                spacing=r.space(2),
                padding=padding,
                main_align=MainAxisAlignment.CENTER,
                cross_align=Alignment.CENTER,
                background=t.primary_soft if selected else None,
                radius=t.radius_small,
                weight=1 if mode == "bottom" else 0,
                accessibility_role="navigationitem",
                accessibility_label=item.label,
                accessibility_disabled=item.disabled,
                accessibility_selected=selected,
                on_click=None if action is None else (
                    lambda _event=None, fn=action: fn()
                ),
            )
        else:
            node = LayoutNode(
                "text",
                text=item.label + (f"   {item.badge}" if item.badge else ""),
                font_family=t.font.family,
                font_size=t.type_body_medium,
                text_color=foreground,
                text_align="center" if mode in {"rail", "bottom"} else "start",
                padding=Insets.symmetric(vertical=r.space(2), horizontal=r.space(2)),
                background=t.primary_soft if selected else None,
                radius=t.radius_small,
                weight=1 if mode == "bottom" else 0,
                accessibility_role="navigationitem",
                accessibility_label=item.label,
                accessibility_disabled=item.disabled,
                accessibility_selected=selected,
                on_click=None if action is None else (
                    lambda _event=None, fn=action: fn()
                ),
            )
        _attach_activate_key(node, action)
        node.focus_ring_color = None
        node.min_height = max(
            t.minimum_touch_target,
            r.control_height("medium") if mode != "bottom" else t.minimum_touch_target,
        )
        if not item.disabled:
            node.focus_ring_color = t.focus
            node.focus_ring_width = 2.0

            def sync_item_surface(state="idle", target=node, value=item):
                selected_now = self.selected in {self._key(value), value.label}
                if selected_now:
                    target.background = t.primary_soft
                elif state == "hover":
                    target.background = t.surface_container_low
                elif state == "pressed":
                    target.background = t.surface_container_high
                else:
                    target.background = None

            node.on_pointer_enter = lambda _event=None, sync=sync_item_surface: sync("hover")
            node.on_pointer_down = lambda _event=None, sync=sync_item_surface: sync("pressed")
            node.on_pointer_up = lambda _event=None, sync=sync_item_surface: sync("hover")
            node.on_pointer_leave = lambda _event=None, sync=sync_item_surface: sync("idle")
        self._item_nodes.setdefault(self._key(item), []).append(node)
        return node

    def _content_slot(self, content_node: LayoutNode) -> LayoutNode:
        r = _rules(self.theme)
        return LayoutNode.box(
            content_node,
            weight=1,
            padding=Insets.all(r.space(4)),
            accessibility_role="main",
            accessibility_label="Main content",
        )

    def build(self) -> LayoutNode:
        t = self.theme
        r = _rules(t)
        self._item_nodes = {}
        content_node = _node(self.content)
        content_slot = self._content_slot(content_node)
        self._content_node = content_slot

        bottom_bar = LayoutNode.row(
            *[self._navigation_item_node(item, "bottom") for item in self.items],
            spacing=r.space(1),
            height=self.bottom_height,
            padding=Insets.symmetric(horizontal=r.space(2), vertical=r.space(1)),
            background=t.surface,
            border_color=t.border,
            border_width=1,
            cross_align=Alignment.CENTER,
            accessibility_role="navigation",
            accessibility_label="Bottom navigation",
        )
        compact = LayoutNode.column(
            content_slot,
            bottom_bar,
            cross_align=Alignment.STRETCH,
            accessibility_role="group",
        )

        rail = LayoutNode.column(
            *[self._navigation_item_node(item, "rail") for item in self.items],
            spacing=r.space(2),
            width=self.rail_width,
            padding=Insets.symmetric(horizontal=r.space(2), vertical=r.space(3)),
            background=t.surface,
            border_color=t.border,
            border_width=1,
            accessibility_role="navigation",
            accessibility_label="Navigation rail",
        )
        medium = LayoutNode.row(
            rail,
            content_slot,
            cross_align=Alignment.STRETCH,
            accessibility_role="group",
        )

        drawer = LayoutNode.column(
            *[self._navigation_item_node(item, "drawer") for item in self.items],
            spacing=r.space(2),
            width=self.drawer_width,
            padding=Insets.all(r.space(2)),
            background=t.surface,
            radius=nested_radius(r.radius_sm, r.space(2)),
            border_color=t.border,
            border_width=1,
            accessibility_role="navigation",
            accessibility_label="Main navigation",
        )
        expanded = LayoutNode.row(
            drawer,
            content_slot,
            cross_align=Alignment.STRETCH,
            accessibility_role="group",
        )
        self._root = AdaptiveLayout(
            variants=(
                AdaptiveVariant(0, 0, compact),
                AdaptiveVariant(self.min_rail_width, 0, medium),
                AdaptiveVariant(self.min_drawer_width, self.min_drawer_height, expanded),
            ),
            key=self.key,
        ).build()
        return self._root