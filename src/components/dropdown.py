"""Menu and dropdown controls with Apple-style Liquid Glass popovers."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

from compose.composition_local import LocalOverlayManager
from core.design_rules import inner_radius
from layout import Alignment, Insets, LayoutNode
from ._base import WidgetComponent, _animate_node_border, _interactive, _row, _text_node
from ._lucide import paint_lucide_icon
from .display import Text


@dataclass
class Dropdown(WidgetComponent):
    options: Sequence[str] = ()
    value: str | None = None
    on_change: Callable[[str], None] | None = None
    placeholder: str = "Choose an option"
    width: float = 240
    disabled: bool = False
    label: str | None = None
    leading_icon: str | None = None
    helper_text: str | None = None
    error: str | None = None
    required: bool = False
    optional_text: str | None = None
    searchable: bool = False

    def build(self):
        t = self.theme
        if not isinstance(self.searchable, bool):
            raise TypeError("searchable must be a bool")
        overlays = LocalOverlayManager.current
        self._overlays = overlays
        self._menu_handle = None
        is_error = bool(self.error)
        selected_text = self.value or self.placeholder

        children = []
        if self.leading_icon:
            lead = LayoutNode.box(width=18, height=18, accessibility_hidden=True)
            lead.paint_callback = lambda r, n: paint_lucide_icon(
                r, self.leading_icon, n.bounds,
                t.disabled_text if self.disabled else (t.danger if is_error else t.muted), 16,
            )
            children.append(lead)

        value_label = Text(
            selected_text,
            color=t.disabled_text if self.disabled else (t.foreground if self.value else t.muted),
            theme=t,
            wrap=False,
        ).build()
        value_label.weight = 1
        children.append(value_label)

        chevron = LayoutNode.box(width=20, height=20, accessibility_hidden=True)
        chevron_color = t.disabled_text if self.disabled else t.muted
        chevron.paint_callback = lambda r, n: paint_lucide_icon(r, "chevron-down", n.bounds, chevron_color, 16)
        children.append(chevron)

        border_c = t.border if self.disabled else (t.danger if is_error else t.outline_variant)
        trigger = _row(
            *children,
            spacing=t.space_2,
            padding=Insets.symmetric(horizontal=t.space_3, vertical=t.space_2),
            width=self.width,
            min_height=44,
            background=t.disabled_surface if self.disabled else t.surface,
            radius=t.radius_medium,
            border_color=border_c,
            border_width=1,
            key=None if (self.label or self.error or self.helper_text) else self.key,
            accessibility_role="combobox",
            accessibility_label=self.label or self.placeholder,
            accessibility_value=selected_text,
            accessibility_expanded=False,
            accessibility_invalid=is_error,
            accessibility_disabled=self.disabled,
        )
        if not self.disabled:
            trigger.shadow_elevation = 1

        self._trigger = trigger
        self._value_label = value_label

        def _select_value(option: str):
            self.value = option
            value_label.text = option
            value_label.text_color = t.foreground
            trigger.accessibility_value = option
            self._close_menu()
            if self.on_change:
                self.on_change(option)

        self._select_value = _select_value

        _interactive(trigger, t, disabled=self.disabled, on_click=self._activate)
        if not self.disabled:
            trigger.focus_ring_color = t.danger if is_error else t.focus
            orig_enter = trigger.on_pointer_enter
            orig_leave = trigger.on_pointer_leave

            def _enter(e=None):
                if callable(orig_enter):
                    orig_enter(e)
                if not is_error:
                    _animate_node_border(trigger, t.outline, 0.12)

            def _leave(e=None):
                if callable(orig_leave):
                    orig_leave(e)
                _animate_node_border(trigger, border_c, 0.14)

            trigger.on_pointer_enter = _enter
            trigger.on_pointer_leave = _leave

            def _key_down(event=None):
                from ._keys import _KEY_DOWN, _KEY_UP
                code = getattr(getattr(event, "key", None), "keycode", None)
                if code in (_KEY_DOWN, _KEY_UP) and self.options:
                    idx = self.options.index(self.value) if self.value in self.options else -1
                    nxt = (idx + (1 if code == _KEY_DOWN else -1)) % len(self.options)
                    _select_value(self.options[nxt])
                    return True
                return False

            trigger.on_key_down = _key_down

        if not (self.label or self.error or self.helper_text):
            return self.apply_modifier(trigger)

        wrapper_children = []
        if self.label:
            lbl_items = [
                _text_node(
                    self.label,
                    color=t.disabled_text if self.disabled else t.foreground,
                    size=t.type_label_large,
                    weight="semibold",
                    font=t.font,
                    wrap=False,
                    role="label",
                    label=self.label,
                )
            ]
            if self.required:
                lbl_items.append(
                    _text_node("*", color=t.danger, size=t.type_label_large, weight="bold", font=t.font, wrap=False)
                )
            elif self.optional_text:
                lbl_items.append(
                    _text_node(f"({self.optional_text})", color=t.muted, size=t.type_label_medium, font=t.font, wrap=False)
                )
            wrapper_children.append(lbl_items[0] if len(lbl_items) == 1 else _row(*lbl_items, spacing=4))
        wrapper_children.append(trigger)
        if self.error or self.helper_text:
            msg = self.error or self.helper_text
            wrapper_children.append(
                _text_node(
                    msg,
                    color=t.danger if is_error else t.muted,
                    size=t.type_label_medium,
                    weight="medium" if is_error else "normal",
                    font=t.font,
                    wrap=True,
                    role="alert" if is_error else "text",
                )
            )
        root = LayoutNode.column(
            *wrapper_children,
            spacing=t.space_1,
            width=self.width,
            key=self.key,
            accessibility_role="group",
            accessibility_label=self.label or self.placeholder,
        )
        root._trigger = trigger
        return self.apply_modifier(root)

    def _close_menu(self):
        overlays = LocalOverlayManager.current or getattr(self, "_overlays", None)
        handle = getattr(self, "_menu_handle", None)
        if overlays is not None and handle is not None:
            overlays.dismiss(handle, reason="selected")
        self._menu_handle = None
        trigger = getattr(self, "_trigger", None)
        if trigger is not None:
            trigger.accessibility_expanded = False

    def _activate(self, _event=None):
        if self.disabled or not self.options:
            return
        overlays = LocalOverlayManager.current or getattr(self, "_overlays", None)
        trigger = getattr(self, "_trigger", None)
        if overlays is not None and trigger is not None:
            if self._menu_handle is not None:
                self._close_menu()
                return
            t = self.theme
            menu_pad = t.space_1 + 2
            menu_radius = t.radius_large
            item_radius = inner_radius(menu_radius, menu_pad, minimum=t.radius_small)
            from .lazy import LazyColumn

            search_field = None

            def build_options(options):
                if not options:
                    return Text("No matching options", color=t.muted, theme=t).build()
                return LazyColumn(
                    item_count=len(options),
                    item_builder=lambda index: MenuItem(
                        label=options[index],
                        leading_icon="check" if options[index] == self.value else None,
                        selected=options[index] == self.value,
                        radius=item_radius,
                        on_click=lambda _e=None, option=options[index]: self._select_value(option),
                        theme=t,
                    ).build(),
                    item_extent=44,
                    spacing=2,
                    overscan=1,
                    width=max(1, self.width - menu_pad * 2),
                    height=min(240, max(44, len(options) * 46)),
                    theme=t,
                ).build()

            filtered = tuple(self.options)
            if self.searchable:
                from .text_input import TextField

                search_field = TextField(
                    placeholder="Search options",
                    leading_icon="search",
                    width=max(1, self.width - menu_pad * 2),
                    theme=t,
                    on_change=lambda query: filter_options(query),
                    on_submit=lambda _: self._select_value(filtered[0]) if filtered else None,
                ).build()

            menu_children = ([search_field] if search_field is not None else [])
            menu_children.append(build_options(filtered))
            menu = LayoutNode.column(
                *menu_children,
                spacing=2,
                width=self.width,
                padding=Insets.all(menu_pad),
                background=t.glass_surface,
                border_color=t.glass_border,
                border_width=1,
                radius=menu_radius,
                accessibility_role="menu",
                accessibility_label=self.label or self.placeholder,
            )

            def filter_options(query):
                nonlocal filtered
                normalized = query.strip().casefold()
                filtered = tuple(
                    option for option in self.options
                    if normalized in option.casefold()
                )
                menu.children = (
                    ([search_field] if search_field is not None else [])
                    + [build_options(filtered)]
                )
                overlays.refresh()

            menu.backdrop_blur = 20.0
            menu.backdrop_refraction = True
            menu.shadow_elevation = 3
            trigger.accessibility_expanded = True
            self._menu_handle = overlays.show_popover(
                menu,
                anchor=trigger,
                placement="bottom",
                on_dismiss=lambda _reason=None: (
                    setattr(self, "_menu_handle", None),
                    setattr(trigger, "accessibility_expanded", False),
                ),
            )
            return
        index = self.options.index(self.value) if self.value in self.options else -1
        self._select_value(self.options[(index + 1) % len(self.options)])


@dataclass
class MenuItem(WidgetComponent):
    label: str
    on_click: Callable | None = None
    leading_icon: str | None = None
    disabled: bool = False
    selected: bool = False
    radius: float | None = None

    def build(self):
        t = self.theme
        children = []
        icon_box = LayoutNode.box(width=18, height=18, accessibility_hidden=True)
        if self.leading_icon:
            icon_color = t.primary if self.selected else t.muted
            icon_box.paint_callback = lambda r, n: paint_lucide_icon(r, self.leading_icon, n.bounds, icon_color, 16)
        children.append(icon_box)
        children.append(
            Text(
                self.label,
                color=t.disabled_text if self.disabled else (t.primary if self.selected else t.foreground),
                weight="semibold" if self.selected else "normal",
                theme=t,
                wrap=False,
            ).build()
        )
        node = _row(
            *children,
            spacing=t.space_2,
            padding=Insets.symmetric(horizontal=t.space_3, vertical=t.space_2),
            min_height=38,
            background=t.primary_soft if self.selected else None,
            radius=t.radius_small if self.radius is None else self.radius,
            key=self.key,
            accessibility_role="menuitem",
            accessibility_label=self.label,
            accessibility_selected=self.selected,
            accessibility_disabled=self.disabled,
        )
        return self.apply_modifier(_interactive(node, t, disabled=self.disabled, on_click=self.on_click))


DropdownMenu = Dropdown
DropdownMenuItem = MenuItem
DropdownPopup = Dropdown

__all__ = ["Dropdown", "DropdownMenu", "DropdownMenuItem", "DropdownPopup", "MenuItem"]
