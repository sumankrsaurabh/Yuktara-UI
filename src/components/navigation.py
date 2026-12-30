"""Navigation components for compact, medium, and expanded windows."""
from __future__ import annotations

from . import button as _buttons
from ._component_base import LayoutDimension
from dataclasses import KW_ONLY, dataclass
from typing import Callable, Sequence

from core.design_rules import inner_radius
from layout import Alignment, Insets, LayoutNode
from ._base import WidgetComponent, _animate_node_bg, _interactive, _row, _text_node
from ._catalog import component_type
from ._lucide import paint_lucide_icon
from .display import Text


@dataclass
class NavigationItem:
    label: str
    icon: str | None = None
    badge: str | int | None = None
    key: str | None = None


@dataclass
class NavigationScaffold(WidgetComponent):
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
class NavigationDrawer(WidgetComponent):
    items: Sequence[NavigationItem | str] = ()
    _: KW_ONLY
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
            selected = (item.label == self.selected if isinstance(self.selected, str) else index == (self.selected or 0))
            fg = t.primary if selected else t.foreground
            row_children = []
            icon_node = None
            if item.icon:
                icon_node = LayoutNode.box(width=20, height=20, accessibility_hidden=True)
                icon_node.paint_callback = (
                    lambda r, n, name=item.icon, idx=index: paint_lucide_icon(
                        r, name, n.bounds,
                        t.primary if (self.items[idx].label == self.selected if isinstance(self.selected, str) else idx == (self.selected or 0)) else t.muted,
                        18,
                    )
                )
                row_children.append(icon_node)
            label_node = Text(item.label, color=fg,
                              weight="semibold" if selected else "medium", theme=t, wrap=False).build()
            label_node.weight = 1
            row_children.append(label_node)
            if item.badge is not None:
                badge_node = _text_node(
                    str(item.badge),
                    color=t.on_primary if selected else t.muted,
                    size=t.type_label_small,
                    weight="semibold",
                    font=t.font,
                    padding=Insets.symmetric(horizontal=t.space_2, vertical=2),
                    background=t.primary if selected else t.surface_container_high,
                    radius=t.radius_pill,
                    wrap=False,
                )
                row_children.append(badge_node)
            row = _row(*row_children,
                       spacing=t.space_3,
                       padding=Insets.symmetric(horizontal=t.space_3, vertical=t.space_2),
                       min_height=44,
                       background=t.primary_soft if selected else None,
                       radius=t.radius_pill,
                       accessibility_role="navigationitem",
                       accessibility_label=item.label,
                       accessibility_selected=selected,
                       on_click=lambda _e=None, i=index: self._select(i))
            _interactive(row, t, on_click=lambda _e=None, i=index: self._select(i))
            row._label_node = label_node
            rows.append(row)
        root = LayoutNode.column(*rows, spacing=t.space_1,
                                 padding=Insets.all(t.space_2),
                                 background=t.surface_container_low,
                                 border_color=t.outline_variant,
                                 border_width=1,
                                 radius=t.radius_large, key=self.key,
                                 accessibility_role="navigation")
        root.shadow_elevation = 2 if self.modal else 1
        self._built_root = root
        return root

    def _select(self, index):
        item = self.items[index]
        item = item if isinstance(item, NavigationItem) else NavigationItem(str(item))
        self.selected = item.label
        if hasattr(self, "_built_root"):
            for row, item_obj in zip(self._built_root.children, self.items):
                selected = (item_obj.label == item.label)
                row.accessibility_selected = selected
                _animate_node_bg(row, self.theme.primary_soft if selected else None, 0.14)
                lbl = getattr(row, "_label_node", None)
                if lbl is not None:
                    lbl.text_color = self.theme.primary if selected else self.theme.foreground
                    lbl.font_weight = "semibold" if selected else "medium"
        if self.on_select:
            self.on_select(item)


@dataclass
class NavigationBar(WidgetComponent):
    items: Sequence[NavigationItem | str] = ()
    _: KW_ONLY
    selected: str | int = 0
    on_select: Callable[[NavigationItem], None] | None = None
    glass: bool = True

    def build(self):
        t = self.theme
        normalized = [item if isinstance(item, NavigationItem) else NavigationItem(str(item)) for item in self.items]
        if not normalized:
            normalized = [NavigationItem("Home", icon="house"), NavigationItem("Explore", icon="search"), NavigationItem("Settings", icon="settings")]
        nodes = []
        for idx, item in enumerate(normalized):
            is_sel = (item.label == self.selected) if isinstance(self.selected, str) else (idx == self.selected)
            icon_box = LayoutNode.box(width=28, height=26, accessibility_hidden=True)
            if item.icon:
                icon_box.paint_callback = lambda r, n, name=item.icon, sel=is_sel: paint_lucide_icon(
                    r, name, n.bounds, t.primary if sel else t.muted, 22
                )
            lbl = Text(item.label, role="label-small",
                       color=t.primary if is_sel else t.muted,
                       weight="semibold" if is_sel else "medium",
                       align="center", wrap=False, theme=t).build()
            col = LayoutNode.column(
                icon_box, lbl, spacing=3, cross_align=Alignment.CENTER,
                padding=Insets.symmetric(horizontal=t.space_2, vertical=t.space_1),
                min_height=48, weight=1, radius=t.radius_medium,
                accessibility_role="tab", accessibility_label=item.label,
                accessibility_selected=is_sel,
            )
            def choose(_e=None, i=idx, it=item):
                self.selected = it.label if isinstance(self.selected, str) else i
                for n_idx, n in enumerate(nodes):
                    sel = n_idx == i
                    n.accessibility_selected = sel
                    n._lbl.text_color = t.primary if sel else t.muted
                    n._lbl.font_weight = "semibold" if sel else "medium"
                if self.on_select:
                    self.on_select(it)
            def nav_key(event=None, i=idx):
                from ._keys import _KEY_LEFT, _KEY_RIGHT
                code = getattr(getattr(event, "key", None), "keycode", None)
                if code in (_KEY_LEFT, _KEY_RIGHT) and normalized:
                    nxt = (i - 1 if code == _KEY_LEFT else i + 1) % len(normalized)
                    choose(None, nxt, normalized[nxt])
                    return True
                return False
            col._lbl = lbl
            col.on_key_down = nav_key
            if item.icon:
                icon_box.paint_callback = lambda r, n, name=item.icon, i=idx: paint_lucide_icon(
                    r, name, n.bounds,
                    t.primary if ((normalized[i].label == self.selected) if isinstance(self.selected, str) else (i == self.selected)) else t.muted,
                    22,
                )
            _interactive(col, t, on_click=choose)
            nodes.append(col)
        bar = _row(
            *nodes, spacing=t.space_1,
            padding=Insets.symmetric(horizontal=t.space_3, vertical=t.space_2),
            min_height=64,
            background=t.glass_surface if self.glass else t.surface,
            border_color=t.glass_border if self.glass else t.outline_variant,
            border_width=1,
            radius=t.radius_large if self.glass else 0,
            key=self.key,
            accessibility_role="navigation",
            accessibility_label="Navigation bar",
        )
        bar.shadow_elevation = 2 if self.glass else 1
        if self.glass:
            bar.backdrop_blur = 20.0
            bar.backdrop_refraction = True
        return bar


@dataclass
class NavigationRail(WidgetComponent):
    items: Sequence[NavigationItem | str] = ()
    _: KW_ONLY
    selected: str | int = 0
    on_select: Callable[[NavigationItem], None] | None = None
    header: object = None

    def build(self):
        t = self.theme
        normalized = [item if isinstance(item, NavigationItem) else NavigationItem(str(item)) for item in self.items]
        if not normalized:
            normalized = [NavigationItem("Home", icon="house"), NavigationItem("Activity", icon="activity"), NavigationItem("Settings", icon="settings")]
        rows = []
        if self.header is not None:
            from .display import _as_node
            rows.append(_as_node(self.header))
        for idx, item in enumerate(normalized):
            is_sel = (item.label == self.selected) if isinstance(self.selected, str) else (idx == self.selected)
            pill = LayoutNode.box(
                width=52, height=32, radius=16,
                background=t.primary_soft if is_sel else None,
                accessibility_hidden=True,
            )
            if item.icon:
                pill.paint_callback = lambda r, n, name=item.icon, sel=is_sel: paint_lucide_icon(
                    r, name, n.bounds, t.primary if sel else t.muted, 20
                )
            lbl = Text(item.label, role="label-small",
                       color=t.primary if is_sel else t.muted,
                       weight="semibold" if is_sel else "medium",
                       align="center", wrap=False, theme=t).build()
            dest = LayoutNode.column(
                pill, lbl, spacing=4, cross_align=Alignment.CENTER,
                padding=Insets.symmetric(horizontal=t.space_1, vertical=t.space_1),
                min_height=48, radius=t.radius_medium,
                accessibility_role="navigationitem", accessibility_label=item.label,
                accessibility_selected=is_sel,
            )
            def choose(_e=None, i=idx, it=item):
                self.selected = it.label if isinstance(self.selected, str) else i
                if self.on_select:
                    self.on_select(it)
            _interactive(dest, t, on_click=choose)
            rows.append(dest)
        rail = LayoutNode.column(
            *rows, spacing=t.space_2, cross_align=Alignment.CENTER,
            width=80, padding=Insets.symmetric(vertical=t.space_3, horizontal=t.space_1),
            background=t.surface_container_low,
            border_color=t.outline_variant, border_width=1,
            radius=t.radius_large, key=self.key,
            accessibility_role="navigation", accessibility_label="Navigation rail",
        )
        return rail


@dataclass
class Sidebar(WidgetComponent):
    items: Sequence[NavigationItem | str] = ()
    selected: str | int = 0
    on_select: Callable[[NavigationItem], None] | None = None
    title: str | None = "Workspace"
    width = LayoutDimension(236)
    glass: bool = True
    floating: bool = False
    header: object = None
    footer: object = None

    def build(self):
        t = self.theme
        normalized = [item if isinstance(item, NavigationItem) else NavigationItem(str(item)) for item in self.items]
        if not normalized:
            normalized = [
                NavigationItem("Overview", icon="house"),
                NavigationItem("Activity", icon="activity", badge=4),
                NavigationItem("Files", icon="folder"),
                NavigationItem("Settings", icon="settings"),
            ]
        children = []
        if self.title:
            children.append(
                Text(self.title, role="overline", color=t.muted, weight="semibold", theme=t).build()
            )
        side_pad = t.space_3
        side_radius = (t.radius_large + 4) if self.floating else 0.0
        row_radius = inner_radius(side_radius, side_pad, minimum=t.radius_small) if self.floating else (t.radius_small + 2)
        if self.header is not None:
            from .display import _as_node
            children.append(_as_node(self.header))
        row_nodes = []
        for idx, item in enumerate(normalized):
            sel = (item.label == self.selected) if isinstance(self.selected, str) else (idx == self.selected)
            row_items = []
            if item.icon:
                ic = LayoutNode.box(width=18, height=18, accessibility_hidden=True)
                ic.paint_callback = lambda r, n, name=item.icon, i=idx: paint_lucide_icon(
                    r, name, n.bounds,
                    t.primary if ((normalized[i].label == self.selected) if isinstance(self.selected, str) else (i == self.selected)) else t.muted,
                    17,
                )
                row_items.append(ic)
            lbl = Text(item.label, role="label",
                       color=t.primary if sel else t.foreground,
                       weight="semibold" if sel else "medium",
                       wrap=False, theme=t).build()
            lbl.weight = 1
            row_items.append(lbl)
            if item.badge is not None:
                row_items.append(
                    _text_node(
                        str(item.badge),
                        color=t.on_primary if sel else t.muted,
                        size=t.type_label_small,
                        weight="semibold",
                        font=t.font,
                        padding=Insets.symmetric(horizontal=6, vertical=1),
                        background=t.primary if sel else t.surface_container_high,
                        radius=t.radius_pill,
                        wrap=False,
                    )
                )
            row = _row(
                *row_items,
                spacing=t.space_2,
                padding=Insets.symmetric(horizontal=t.space_2 + 2, vertical=t.space_1 + 2),
                min_height=38,
                background=t.primary_soft if sel else None,
                radius=row_radius,
                accessibility_role="navigationitem",
                accessibility_label=item.label,
                accessibility_selected=sel,
            )
            row._lbl = lbl
            def choose(_e=None, i=idx, it=item):
                self.selected = it.label if isinstance(self.selected, str) else i
                for r_idx, r_node in enumerate(row_nodes):
                    active = r_idx == i
                    r_node.accessibility_selected = active
                    _animate_node_bg(r_node, t.primary_soft if active else None, 0.14)
                    r_node._lbl.text_color = t.primary if active else t.foreground
                    r_node._lbl.font_weight = "semibold" if active else "medium"
                if self.on_select:
                    self.on_select(it)
            _interactive(row, t, on_click=choose)
            row_nodes.append(row)
        children.extend(row_nodes)
        if self.footer is not None:
            from .display import _as_node
            children.append(LayoutNode.box(width=0, height=1, weight=1))
            children.append(_as_node(self.footer))
        node = LayoutNode.column(
            *children,
            spacing=t.space_1,
            width=self.width,
            padding=Insets.all(side_pad),
            background=(t.glass_surface if self.glass else t.surface_container_low) if self.floating else t.surface,
            border_color=(t.glass_border if self.glass else t.outline_variant) if self.floating else None,
            border_width=1 if self.floating else 0,
            radius=side_radius,
            key=self.key,
            accessibility_role="navigation",
            accessibility_label=self.title or "Sidebar",
        )
        if self.floating:
            if self.glass:
                node.backdrop_blur = 18.0
                node.backdrop_refraction = True
            node.shadow_elevation = 1
        else:
            node.paint_callback = lambda r, target: r.draw_line(
                target.bounds.right - 1, target.bounds.y,
                target.bounds.right - 1, target.bounds.bottom,
                t.outline_variant, stroke_width=1,
            )
        return node


class NavigationMenu(NavigationDrawer):
    def build(self):
        node = super().build()
        node.accessibility_role = "navigation"
        return node


@dataclass
class BackNavigation(WidgetComponent):
    title: str = "Back"
    on_click: Callable | None = None
    disabled: bool = False

    def build(self):
        return _buttons.IconButton(
            lambda action=self.on_click: action(None) if action else None,
            'arrow-left',
            content_description=self.title,
            enabled=not (self.disabled),
            key=self.key,
            theme=self.theme,
        )

__all__ = ["BackNavigation", "NavigationBar", "NavigationDrawer", "NavigationItem", "NavigationMenu", "NavigationRail", "NavigationScaffold", "Sidebar"]
