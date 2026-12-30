"""Menu and dropdown controls with Apple-style Liquid Glass popovers."""
from __future__ import annotations

from core.units import dp
from ._component_base import LayoutDimension
from compose.modifier import Modifier
from dataclasses import KW_ONLY, dataclass
from typing import Callable, Sequence

from compose.composition_local import LocalOverlayManager
from core.shapes import Shape, Shapes, resolve_shape
from layout import Alignment, Insets, LayoutNode
from ._base import WidgetComponent, _animate_node_border, _interactive, _row, _text_node
from ._lucide import paint_lucide_icon
from .display import Text


@dataclass
class Dropdown(WidgetComponent):
    options: Sequence[str] = ()
    _: KW_ONLY
    shape: Shape | None = None
    item_shape: Shape | None = None
    value: str | None = None
    on_change: Callable[[str], None] | None = None
    placeholder: str = "Choose an option"
    width = LayoutDimension(240)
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
        shape = self.shape or Shape(dp(t.radius_pill))
        is_error = bool(self.error)
        selected_text = self.value if self.value is not None else self.placeholder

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
            color=t.disabled_text if self.disabled else (t.foreground if self.value is not None else t.muted),
            theme=t,
            truncate=True,
        ).build()
        value_label.weight = 1
        children.append(value_label)

        chevron = LayoutNode.box(
            width=26, height=26, radius=Shapes.circle.radius,
            background=t.disabled_surface if self.disabled else t.surface_container,
            accessibility_hidden=True,
        )

        def paint_indicator(renderer, node):
            expanded = trigger.accessibility_expanded
            color = t.disabled_text if self.disabled else (t.primary if expanded else t.foreground)
            paint_lucide_icon(renderer, "chevron-up" if expanded else "chevron-down",
                              node.bounds, color, 16)

        chevron.paint_callback = paint_indicator
        children.append(chevron)

        border_c = t.border if self.disabled else (t.danger if is_error else t.outline_variant)
        trigger = _row(
            *children,
            spacing=t.space_2,
            padding=Insets(left=t.space_4, right=t.space_2, top=6, bottom=6),
            width=self.width,
            min_height=max(44, t.minimum_touch_target),
            background=t.disabled_surface if self.disabled else t.surface,
            radius=shape.radius, corner_radii=shape.corner_radii, outline=shape.outline,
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
            if self._controlled:
                self._close_menu()
                self._request_change(option)
                return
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
                    nxt = (max(0, idx) - 1 if code == _KEY_UP else idx + 1) % len(self.options)
                    _select_value(self.options[nxt])
                    return True
                return False

            trigger.on_key_down = _key_down

        if not (self.label or self.error or self.helper_text):
            return trigger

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
        # Labeled selectors follow the resolved wrapper width, including percentages.
        trigger.width = None
        root = LayoutNode.column(
            *wrapper_children,
            cross_align=Alignment.STRETCH,
            spacing=t.space_1,
            width=self.width,
            key=self.key,
            accessibility_role="group",
            accessibility_label=self.label or self.placeholder,
        )
        root._trigger = trigger
        return root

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
            menu_width = trigger.bounds.width or self.width
            if overlays.width:
                menu_width = min(menu_width, overlays.width)
            inner_width = max(1, menu_width - menu_pad * 2)
            item_height = max(44, t.minimum_touch_target)
            item_gap = 2
            menu_radius = min(item_height / 2 + menu_pad, menu_width / 2)
            from .lazy import LazyColumn

            search_field = None

            def build_options(options):
                if not options:
                    return Text("No matching options", color=t.muted, theme=t).build()
                return LazyColumn(
                    item_count=len(options),
                    item_builder=lambda index: MenuItem(
                        label=options[index],
                        selected=options[index] == self.value,
                        shape=self.item_shape or Shape(dp(t.radius_pill)),
                        on_click=lambda _e=None, option=options[index]: self._select_value(option),
                        theme=t,
                    ).build(),
                    item_extent=item_height,
                    spacing=item_gap,
                    overscan=1,
                    modifier=Modifier().size(
                        dp(inner_width), dp(min(5, len(options)) * (item_height + item_gap) - item_gap),
                    ),
                    theme=t,
                ).build()

            filtered = tuple(self.options)
            if self.searchable:
                from .text_input import TextField

                search_field = TextField(
                    placeholder="Search options", shape=self.shape or Shape(dp(t.radius_pill)),
                    leading_icon="search",
                    modifier=Modifier().width(dp(inner_width)),
                    theme=t,
                    on_change=lambda query: filter_options(query),
                    on_submit=lambda _: self._select_value(filtered[0]) if filtered else None,
                ).build()

            menu_children = ([search_field] if search_field is not None else [])
            menu_children.append(build_options(filtered))
            menu = LayoutNode.column(
                *menu_children,
                spacing=t.space_1,
                width=menu_width,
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
    shape: Shape | None = None

    def build(self):
        t = self.theme
        children = []
        shape = resolve_shape(self.shape, self.radius, t.radius_pill)
        ink = t.disabled_text if self.disabled else (t.primary if self.selected else t.foreground)
        if self.leading_icon:
            icon = LayoutNode.box(width=18, height=18, accessibility_hidden=True)
            icon.paint_callback = lambda r, n: paint_lucide_icon(
                r, self.leading_icon, n.bounds, ink if self.disabled or self.selected else t.muted, 16,
            )
            children.append(icon)
        label = Text(self.label, color=ink, weight="semibold" if self.selected else "normal",
                     theme=t, truncate=True).build()
        label.weight = 1
        children.append(label)
        if self.selected and self.leading_icon != "check":
            check = LayoutNode.box(width=20, height=20, radius=Shapes.circle.radius, accessibility_hidden=True,
                                   background=t.disabled_surface if self.disabled else t.primary)
            check.paint_callback = lambda r, n: paint_lucide_icon(
                r, "check", n.bounds, t.disabled_text if self.disabled else t.on_primary, 14,
            )
            children.append(check)
        node = _row(
            *children,
            spacing=t.space_2,
            padding=Insets(left=t.space_4, right=t.space_3, top=6, bottom=6),
            min_height=38,
            background=t.primary_soft if self.selected else None,
            radius=shape.radius, corner_radii=shape.corner_radii, outline=shape.outline,
            key=self.key,
            accessibility_role="menuitem",
            accessibility_label=self.label,
            accessibility_selected=self.selected,
            accessibility_disabled=self.disabled,
        )
        return (_interactive(node, t, disabled=self.disabled, on_click=self.on_click))


DropdownMenu = Dropdown
DropdownMenuItem = MenuItem
DropdownPopup = Dropdown

__all__ = ["Dropdown", "DropdownMenu", "DropdownMenuItem", "DropdownPopup", "MenuItem"]
