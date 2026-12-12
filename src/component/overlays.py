"""Dialogs, sheets, popovers, tooltips, and transient feedback surfaces."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Sequence

from layout import Alignment, Insets, LayoutNode, MainAxisAlignment
from ._base import Component, _interactive, _row, _text_node
from ._catalog import component_type
from ._lucide import paint_lucide_icon
from .button import Button
from .display import Text, _as_node


@dataclass
class Dialog(Component):
    title: str = "Dialog"
    subtitle: str | None = None
    content: Any = None
    icon: str | None = None
    confirm_label: str = "Confirm"
    cancel_label: str | None = "Cancel"
    on_confirm: Callable | None = None
    on_cancel: Callable | None = None
    destructive: bool = False
    width: float = 340
    glass: bool = True

    def build(self):
        t = self.theme
        children = []
        if self.icon:
            ic = LayoutNode.box(
                width=40, height=40, radius=20,
                background=t.danger_soft if self.destructive else t.primary_soft,
                accessibility_hidden=True,
            )
            ic.paint_callback = lambda r, n: paint_lucide_icon(
                r, self.icon, n.bounds, t.danger if self.destructive else t.primary, 20
            )
            children.append(ic)
        children.append(Text(self.title, role="h3", weight="semibold", theme=t).build())
        if self.subtitle:
            children.append(Text(self.subtitle, role="body", color=t.muted, theme=t).build())
        if self.content is not None:
            children.append(_as_node(self.content))
        actions = []
        if self.cancel_label:
            actions.append(
                Button(self.cancel_label, variant="plain", role="cancel",
                       on_click=self.on_cancel, theme=t).build()
            )
        actions.append(
            Button(self.confirm_label, variant="filled",
                   role="destructive" if self.destructive else "default",
                   on_click=self.on_confirm, theme=t).build()
        )
        children.append(_row(*actions, spacing=t.space_2, main_align=MainAxisAlignment.END))
        node = LayoutNode.column(
            *children,
            spacing=t.space_3,
            width=self.width,
            padding=Insets.all(t.space_4),
            background=t.glass_surface if self.glass else t.surface,
            border_color=t.glass_border if self.glass else t.outline_variant,
            border_width=1,
            radius=t.radius_extra_large,
            key=self.key,
            accessibility_role="dialog",
            accessibility_label=self.title,
        )
        node.shadow_elevation = 4
        if self.glass:
            node.backdrop_blur = 20.0
        return self.apply_modifier(node)


@dataclass
class AlertDialog(Dialog):
    icon: str | None = "triangle-alert"


@dataclass
class ConfirmationDialog(Dialog):
    icon: str | None = "circle-check"


@dataclass
class BottomSheet(Component):
    title: str | None = None
    content: Any = None
    show_handle: bool = True
    glass: bool = True
    width: float | None = 420

    def build(self):
        t = self.theme
        children = []
        if self.show_handle:
            handle = LayoutNode.box(
                width=36, height=4, radius=2,
                background=t.outline_variant,
                align=Alignment.CENTER,
                accessibility_hidden=True,
            )
            children.append(LayoutNode.box(handle, align=Alignment.CENTER))
        if self.title:
            children.append(Text(self.title, role="title", weight="semibold", theme=t).build())
        if self.content is not None:
            children.append(_as_node(self.content))
        node = LayoutNode.column(
            *children,
            spacing=t.space_3,
            width=self.width,
            padding=Insets.all(t.space_4),
            background=t.glass_surface if self.glass else t.surface,
            border_color=t.glass_border if self.glass else t.outline_variant,
            border_width=1,
            radius=t.radius_extra_large,
            key=self.key,
            accessibility_role="dialog",
            accessibility_label=self.title or "Bottom sheet",
        )
        node.shadow_elevation = 4
        if self.glass:
            node.backdrop_blur = 20.0
        return self.apply_modifier(node)


@dataclass
class SideSheet(BottomSheet):
    show_handle: bool = False
    width: float | None = 340


@dataclass
class Snackbar(Component):
    message: str = ""
    action_label: str | None = None
    on_action: Callable | None = None
    icon: str | None = None
    title: str | None = None

    def build(self):
        t = self.theme
        msg = self.message or self.title or "Action completed"
        items = []
        if self.icon:
            ic = LayoutNode.box(width=18, height=18, accessibility_hidden=True)
            ic.paint_callback = lambda r, n: paint_lucide_icon(r, self.icon, n.bounds, t.inverse_on_surface, 16)
            items.append(ic)
        lbl = Text(msg, role="body-small", color=t.inverse_on_surface, theme=t, wrap=False).build()
        items.append(lbl)
        if self.action_label:
            act = _text_node(
                self.action_label, color=t.primary_soft, size=t.type_label_large,
                weight="semibold", font=t.font, wrap=False,
                padding=Insets.symmetric(horizontal=t.space_2, vertical=t.space_1),
                radius=t.radius_small, role="button", on_click=self.on_action,
            )
            items.append(act)
        is_toast = isinstance(self, Toast)
        node = _row(
            *items,
            spacing=t.space_3,
            padding=Insets.symmetric(horizontal=t.space_4, vertical=t.space_2),
            min_height=42 if is_toast else 46,
            max_width=440,
            background=t.inverse_surface,
            radius=t.radius_pill if is_toast else t.radius_medium,
            key=self.key,
            accessibility_role="status",
            accessibility_live="polite",
            accessibility_label=msg,
        )
        node.shadow_elevation = 3
        return self.apply_modifier(node)


@dataclass
class Toast(Snackbar):
    icon: str | None = "circle-check"


@dataclass
class Tooltip(Component):
    text: str = ""
    title: str | None = None

    def build(self):
        t = self.theme
        msg = self.text or self.title or ""
        node = _text_node(
            msg,
            color=t.inverse_on_surface,
            size=t.type_label_medium,
            weight="medium",
            font=t.font,
            padding=Insets.symmetric(horizontal=t.space_3, vertical=t.space_1 + 2),
            background=t.inverse_surface,
            radius=t.radius_small,
            wrap=False,
            role="tooltip",
            label=msg,
            key=self.key,
        )
        node.shadow_elevation = 2
        return self.apply_modifier(node)


@dataclass
class Popover(Component):
    content: Any = None
    title: str | None = None
    glass: bool = True

    def build(self):
        t = self.theme
        items = []
        if self.title:
            items.append(Text(self.title, role="label", weight="semibold", theme=t).build())
        if self.content is not None:
            items.append(_as_node(self.content))
        node = LayoutNode.column(
            *items,
            spacing=t.space_2,
            padding=Insets.all(t.space_3),
            background=t.glass_surface if self.glass else t.surface,
            border_color=t.glass_border if self.glass else t.outline_variant,
            border_width=1,
            radius=t.radius_large,
            key=self.key,
            accessibility_role="dialog",
            accessibility_label=self.title or "Popover",
        )
        node.shadow_elevation = 3
        if self.glass:
            node.backdrop_blur = 18.0
        return self.apply_modifier(node)


@dataclass
class ContextMenu(Popover):
    items: Sequence[Any] = ()

    def build(self):
        if self.items and self.content is None:
            self.content = LayoutNode.column(*[_as_node(it) for it in self.items], spacing=2)
        return super().build()


@dataclass
class Spotlight(Component):
    """Apple Spotlight / Command Palette overlay with live search filtering."""
    commands: Sequence[tuple[str, str, str, Callable | None]] = (
        ("Overview", "Navigate", "house", None),
        ("Buttons & Actions", "Navigate", "check", None),
        ("Toggle Dark Mode", "Appearance", "settings", None),
    )
    placeholder: str = "Type a command or jump to page..."
    width: float = 480
    glass: bool = True
    on_select: Callable[[str], None] | None = None

    def build(self):
        t = self.theme
        from .text_input import SearchBar
        from ._lucide import paint_lucide_icon

        list_host = LayoutNode.column(spacing=4)

        def _render_items(query: str = ""):
            q = query.strip().lower()
            rows = []
            for title, category, icon_name, action in self.commands:
                if q and q not in title.lower() and q not in category.lower():
                    continue
                ic = LayoutNode.box(width=18, height=18, accessibility_hidden=True)
                ic.paint_callback = lambda r, n, name=icon_name: paint_lucide_icon(r, name, n.bounds, t.primary, 16)
                row = _row(
                    ic,
                    Text(title, role="label", weight="medium", wrap=False, theme=t).build(),
                    LayoutNode.box(width=0, height=1, weight=1),
                    Text(category, role="caption", color=t.muted, wrap=False, theme=t).build(),
                    spacing=t.space_2,
                    padding=Insets.symmetric(horizontal=t.space_3, vertical=t.space_2),
                    min_height=38,
                    radius=t.radius_small + 2,
                    accessibility_role="menuitem",
                    accessibility_label=title,
                )

                def _run(_e=None, name=title, cb=action):
                    if callable(cb):
                        cb()
                    if self.on_select:
                        self.on_select(name)

                _interactive(row, t, on_click=_run)
                rows.append(row)
            if not rows:
                rows.append(
                    LayoutNode.box(
                        Text("No matching commands", role="caption", color=t.muted, theme=t).build(),
                        padding=Insets.all(t.space_3),
                    )
                )
            list_host.children = rows[:7]

        _render_items("")
        search = SearchBar(
            label=None,
            placeholder=self.placeholder,
            width=self.width - t.space_4 * 2,
            on_change=_render_items,
            theme=t,
        ).build()

        card = LayoutNode.column(
            search,
            list_host,
            spacing=t.space_2,
            width=self.width,
            padding=Insets.all(t.space_3),
            background=t.glass_surface if self.glass else t.surface,
            border_color=t.glass_border if self.glass else t.outline_variant,
            border_width=1,
            radius=t.radius_large + 4,
            key=self.key,
            accessibility_role="dialog",
            accessibility_label="Spotlight command palette",
        )
        if self.glass:
            card.backdrop_blur = 24.0
        card.shadow_elevation = 4
        return self.apply_modifier(card)


Alert = AlertDialog
Modal = Dialog
Popup = Popover
CoachMark = component_type("CoachMark", "surface")
Scrim = component_type("Scrim", "surface")
ContextPopup = ContextMenu

__all__ = [
    "Alert", "AlertDialog", "BottomSheet", "CoachMark", "ConfirmationDialog",
    "ContextMenu", "ContextPopup", "Dialog", "Modal", "Popover", "Popup",
    "Scrim", "SideSheet", "Snackbar", "Spotlight", "Toast", "Tooltip",
]
