"""Tabs with a clear selected indicator and shared baseline typography."""
from __future__ import annotations

from dataclasses import KW_ONLY, dataclass
from typing import Callable, Sequence

from layout import Alignment, Insets, LayoutNode
from ._base import WidgetComponent, _animate_node_bg, _interactive, _row, _text_node
from ._lucide import paint_lucide_icon
from .display import Text


@dataclass
class TabItem:
    label: str
    icon: str | None = None
    badge: str | int | None = None


@dataclass
class Tabs(WidgetComponent):
    items: Sequence[str | TabItem] = ()
    _: KW_ONLY
    selected: int = 0
    on_change: Callable[[int], None] | None = None
    scrollable: bool = False
    variant: str = "underline"

    def build(self):
        t = self.theme
        nodes = []
        normalized = [item if isinstance(item, TabItem) else TabItem(str(item)) for item in self.items]
        is_pill = self.variant == "pill"
        for index, item in enumerate(normalized):
            selected = index == self.selected
            fg = (t.on_primary if is_pill else t.primary) if selected else t.muted
            tab_content = []
            if item.icon:
                icon_node = LayoutNode.box(width=18, height=18, accessibility_hidden=True)
                icon_node.paint_callback = lambda r, n, name=item.icon, color=fg: paint_lucide_icon(
                    r, name, n.bounds, color, 16
                )
                tab_content.append(icon_node)
            tab_content.append(
                Text(item.label, role="label", color=fg,
                     weight="semibold" if selected else "medium", theme=t, wrap=False).build()
            )
            if item.badge is not None:
                tab_content.append(
                    _text_node(
                        str(item.badge),
                        color=t.primary if (is_pill and selected) else t.on_primary,
                        size=t.type_label_small,
                        weight="semibold",
                        font=t.font,
                        padding=Insets.symmetric(horizontal=6, vertical=1),
                        background=t.on_primary if (is_pill and selected) else t.primary,
                        radius=t.radius_pill,
                        wrap=False,
                    )
                )
            inner = tab_content[0] if len(tab_content) == 1 else _row(*tab_content, spacing=t.space_2)
            node = LayoutNode.box(
                inner,
                padding=Insets.symmetric(horizontal=t.space_3, vertical=t.space_2),
                min_height=44,
                background=(t.primary if is_pill else None) if selected else None,
                radius=t.radius_pill if is_pill else t.radius_small,
                key=f"{self.key}:{index}" if self.key else None,
                accessibility_role="tab",
                accessibility_label=item.label,
                accessibility_selected=selected,
            )
            _interactive(node, t, on_click=lambda _e=None, i=index: self._select(i))
            def tab_key(event=None, idx=index):
                from ._keys import _KEY_LEFT, _KEY_RIGHT
                code = getattr(getattr(event, "key", None), "keycode", None)
                if code in (_KEY_LEFT, _KEY_RIGHT) and normalized:
                    nxt = (idx - 1 if code == _KEY_LEFT else idx + 1) % len(normalized)
                    self._select(nxt)
                    return True
                return False
            node.on_key_down = tab_key
            if not is_pill:
                node.paint_callback = lambda r, target, idx=index: (
                    r.draw_rect(
                        target.bounds.x + 10, target.bounds.bottom - 2.5,
                        max(0.0, target.bounds.width - 20), 2.5, t.primary, radius=1.25
                    ) if idx == self.selected else None
                )
            node._label_node = tab_content[1 if item.icon else 0]
            nodes.append(node)
        self._built_tabs = nodes
        self._is_pill = is_pill
        root = _row(*nodes, spacing=t.space_1 if is_pill else 0, key=self.key,
                    accessibility_role="tablist", accessibility_orientation="horizontal")
        if not is_pill:
            root.paint_callback = lambda r, target: r.draw_line(
                target.bounds.x, target.bounds.bottom - 0.5,
                target.bounds.right, target.bounds.bottom - 0.5,
                t.outline_variant, stroke_width=1,
            )
        return root

    def _select(self, index):
        if not 0 <= index < len(self.items):
            return
        if self._request_change(index):
            return
        self.selected = index
        t = self.theme
        is_pill = getattr(self, "_is_pill", False)
        for idx, node in enumerate(getattr(self, "_built_tabs", ())):
            sel = idx == index
            node.accessibility_selected = sel
            if is_pill:
                _animate_node_bg(node, t.primary if sel else None, 0.14)
            lbl = getattr(node, "_label_node", None)
            if lbl is not None:
                lbl.text_color = (t.on_primary if is_pill else t.primary) if sel else t.muted
                lbl.font_weight = "semibold" if sel else "medium"
        if self.on_change:
            self.on_change(index)


__all__ = ["TabItem", "Tabs"]
