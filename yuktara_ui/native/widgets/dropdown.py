"""Dropdown selection control with inline and overlay-backed menus."""
from __future__ import annotations

from ..composition_local import LocalTheme

from dataclasses import dataclass, field
from math import isfinite
from typing import Callable, Sequence

from ..design_rules import LayoutRules
from ..layout import Alignment, Insets, LayoutNode
from ..theme import NativeTheme
from ._base import _text_node
from ._lucide import lucide_icon_node
from ._keycodes import (
    _ACTIVATE_KEYS,
    _KEY_DOWN,
    _KEY_END,
    _KEY_ESCAPE,
    _KEY_HOME,
    _KEY_UP,
    _unmodified,
)

def _rules(theme: NativeTheme) -> LayoutRules:
    return getattr(theme, "rules", LayoutRules())


@dataclass
class Dropdown:
    options: Sequence[str]
    value: str | None = None
    placeholder: str = "Select an option"
    label: str | None = None
    helper_text: str | None = None
    error_text: str | None = None
    width: float = 240
    disabled: bool = False
    on_change: Callable[[str], None] | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    overlay_manager: object | None = None
    key: str | None = None

    def __post_init__(self):
        if isinstance(self.options, (str, bytes)):
            raise TypeError("Dropdown options must be a sequence of option strings")
        self.options = tuple(self.options)
        if not self.options:
            raise ValueError("Dropdown requires at least one option")
        if any(not isinstance(option, str) or not option for option in self.options):
            raise ValueError("Dropdown options must be non-empty strings")
        if len(set(self.options)) != len(self.options):
            raise ValueError("Dropdown options must be unique")
        if self.value is not None and self.value not in self.options:
            raise ValueError("Dropdown value must match an option")
        for name in ("placeholder", "label", "helper_text", "error_text"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"Dropdown {name} must be a non-empty string when provided")
        if (isinstance(self.width, bool) or not isinstance(self.width, (int, float))
                or not isfinite(float(self.width)) or self.width <= 0):
            raise ValueError("Dropdown width must be finite and positive")
        self.width = float(self.width)
        if not isinstance(self.disabled, bool):
            raise TypeError("Dropdown disabled must be a boolean")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("on_change must be callable")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        self.is_open = False
        self._focused = False
        self._hovered = False
        self._active_index = self.options.index(self.value) if self.value in self.options else 0
        self._root: LayoutNode | None = None
        self._header: LayoutNode | None = None
        self._overlay_handle = None
        self._overlay_option_nodes: list[LayoutNode] = []
        self._overlay_scroll_node: LayoutNode | None = None
        if self.overlay_manager is not None:
            self._validate_overlay_manager(self.overlay_manager)

    @staticmethod
    def _validate_overlay_manager(manager):
        if (not callable(getattr(manager, "show_popover", None))
                or not callable(getattr(manager, "dismiss", None))):
            raise TypeError("overlay_manager must provide show_popover() and dismiss()")

    def attach_overlay_manager(self, manager):
        """Bind this dropdown to a runtime's OverlayManager.

        When attached, the menu is rendered as a floating, viewport-clamped
        popover anchored to the control. Without a manager the legacy inline
        option-list behavior is retained for standalone layout compatibility.
        """
        if manager is not None:
            self._validate_overlay_manager(manager)
        was_open = self.is_open
        if was_open:
            self._set_open(False)
        self.overlay_manager = manager
        if was_open:
            self._set_open(True)
        return self

    def _header_text(self) -> str:
        return self.value if self.value is not None else self.placeholder

    def _header_icon(self) -> LayoutNode:
        color = self.theme.disabled_text if self.disabled else self.theme.muted
        return lucide_icon_node(
            "chevron-up" if self.is_open else "chevron-down",
            self.theme.type_label_large,
            color,
        )

    def _sync_header_icon(self) -> None:
        if self._header is not None:
            self._header.children[-1] = self._header_icon()

    def _overlay_dismissed(self, _reason="programmatic") -> None:
        self._overlay_handle = None
        self.is_open = False
        self._overlay_option_nodes = []
        self._overlay_scroll_node = None
        if self._header is not None:
            self._header.accessibility_expanded = False
            self._sync_header_icon()

    def _set_open(self, opened: bool) -> None:
        opened = bool(opened)
        if self.disabled:
            return
        if opened == self.is_open:
            return
        if self.overlay_manager is None:
            self.is_open = opened
            if self._root is not None and self._header is not None:
                self._root.children = [self._header] + (self._option_nodes() if opened else [])
                self._header.accessibility_expanded = opened
                self._sync_header_icon()
            return

        if opened:
            from .overlays import Popover

            self.is_open = True
            if self._header is not None:
                self._header.accessibility_expanded = True
                self._sync_header_icon()
            popover_padding = _rules(self.theme).space(2)
            inner_width = max(1.0, self.width - popover_padding * 2.0)
            self._overlay_option_nodes = self._option_nodes(item_width=inner_width)
            option_gap = _rules(self.theme).space(1)
            option_height = self.theme.minimum_touch_target
            option_list = LayoutNode.column(
                *self._overlay_option_nodes,
                spacing=option_gap,
                width=inner_width,
                accessibility_role="listbox",
                accessibility_label=self.placeholder,
            )
            content_height = (
                len(self.options) * option_height
                + max(0, len(self.options) - 1) * option_gap
            )
            visible_height = min(280.0, max(option_height, content_height))
            scroll = LayoutNode.scroll(
                option_list,
                width=inner_width,
                height=visible_height,
                scroll_axis="vertical",
                accessibility_role="list",
                accessibility_label=self.placeholder,
            )
            self._overlay_scroll_node = scroll
            popover = Popover(
                scroll,
                width=self.width,
                padding=popover_padding,
                spacing=0,
                theme=self.theme,
            )
            try:
                self._overlay_handle = self.overlay_manager.show_popover(
                    popover,
                    anchor=self._header,
                    placement="bottom",
                    on_dismiss=self._overlay_dismissed,
                )
            except Exception:
                self._overlay_dismissed("show-failed")
                raise
        else:
            self.is_open = False
            if self._header is not None:
                self._header.accessibility_expanded = False
                self._sync_header_icon()
            handle = self._overlay_handle
            self._overlay_handle = None
            if handle is not None:
                self.overlay_manager.dismiss(handle, reason="programmatic")
            self._overlay_option_nodes = []
            self._overlay_scroll_node = None

    def _toggle(self, _event=None) -> None:
        self._set_open(not self.is_open)

    def _select(self, option: str) -> None:
        if self.disabled:
            return
        changed = option != self.value
        self.value = option
        self._active_index = self.options.index(option)
        if self._header is not None:
            self._header.children[0].text = self._header_text()
            self._header.accessibility_value = option
        self._set_open(False)
        if changed and self.on_change is not None:
            self.on_change(option)

    def _update_option_visuals(self) -> None:
        nodes = (
            self._overlay_option_nodes
            if self.overlay_manager is not None and self.is_open
            else (self._root.children[1:] if self._root is not None else [])
        )
        for index, node in enumerate(nodes):
            option = self.options[index]
            active = index == self._active_index
            selected = option == self.value
            node.background = (
                self.theme.surface_container if selected else
                self.theme.primary_soft if active else self.theme.surface
            )
            node.accessibility_focused = active
            node.accessibility_selected = selected
        self._ensure_active_option_visible()

    def _ensure_active_option_visible(self) -> None:
        """Keep the keyboard-active option inside the floating list viewport."""
        scroll = self._overlay_scroll_node
        if (scroll is None or not self._overlay_option_nodes
                or self._active_index >= len(self._overlay_option_nodes)):
            return
        option = self._overlay_option_nodes[self._active_index]
        viewport = scroll.content_bounds
        if option.bounds.y < viewport.y:
            scroll.scroll_y = max(0.0, scroll.scroll_y - (viewport.y - option.bounds.y))
        elif option.bounds.bottom > viewport.bottom:
            scroll.scroll_y = min(
                scroll.max_scroll_y,
                scroll.scroll_y + (option.bounds.bottom - viewport.bottom),
            )

    def _option_nodes(self, *, item_width: float | None = None) -> list[LayoutNode]:
        width = self.width if item_width is None else item_width
        nodes = []
        for index, option in enumerate(self.options):
            selected = option == self.value
            check = (
                lucide_icon_node("check", self.theme.type_label_large, self.theme.primary)
                if selected
                else LayoutNode.box(width=self.theme.type_label_large, height=self.theme.type_label_large)
            )
            label = _text_node(
                option,
                color=self.theme.foreground,
                size=self.theme.type_body_medium,
                font=self.theme.font,
                wrap=False,
            )
            label.weight = 1.0
            node = LayoutNode.row(
                check,
                label,
                spacing=self.theme.space_2,
                padding=Insets.symmetric(
                    horizontal=_rules(self.theme).space(4),
                    vertical=_rules(self.theme).space(2),
                ),
                background=(
                    self.theme.surface_container if selected else
                    self.theme.primary_soft if index == self._active_index else self.theme.surface
                ),
                radius=self.theme.radius_small,
                width=width,
                cross_align=Alignment.CENTER,
                accessibility_role="option",
                accessibility_label=option,
                accessibility_selected=selected,
                on_click=lambda _event=None, item=option: self._select(item),
            )
            node.min_width = self.theme.minimum_touch_target
            node.min_height = self.theme.minimum_touch_target
            node.on_key_down = lambda event, idx=index: self._key_down(event, idx)
            node.accessibility_focused = index == self._active_index
            nodes.append(node)
        return nodes

    def _key_down(self, event, index: int | None = None) -> bool:
        key = getattr(event, "key", None)
        if key is None:
            return False
        code = getattr(key, "keycode", key)
        mod = int(getattr(key, "mod", getattr(event, "mod", 0)) or 0)
        if not _unmodified(mod):
            return False
        if code in _ACTIVATE_KEYS or code in (_KEY_DOWN, _KEY_UP, _KEY_HOME, _KEY_END):
            if not self.is_open:
                self._set_open(True)
            else:
                if code == _KEY_DOWN:
                    self._active_index = min(len(self.options) - 1, self._active_index + 1)
                    self._update_option_visuals()
                elif code == _KEY_UP:
                    self._active_index = max(0, self._active_index - 1)
                    self._update_option_visuals()
                elif code == _KEY_HOME:
                    self._active_index = 0
                    self._update_option_visuals()
                elif code == _KEY_END:
                    self._active_index = len(self.options) - 1
                    self._update_option_visuals()
                elif code in _ACTIVATE_KEYS:
                    self._select(self.options[self._active_index])
            return True
        if code == _KEY_ESCAPE and self.is_open:
            self._set_open(False)
            return True
        return False

    def build(self) -> LayoutNode:
        was_open = self.is_open
        if self._overlay_handle is not None and self.overlay_manager is not None:
            handle = self._overlay_handle
            self._overlay_handle = None
            self.is_open = False
            self.overlay_manager.dismiss(handle, reason="rebuild")
        label = _text_node(
            self._header_text(),
            color=self.theme.disabled_text if self.disabled else self.theme.foreground,
            size=self.theme.type_body_medium,
            font=self.theme.font,
            wrap=False,
        )
        label.weight = 1.0
        self._header = LayoutNode.row(
            label,
            self._header_icon(),
            spacing=self.theme.space_2,
            padding=Insets.symmetric(
                horizontal=_rules(self.theme).space(4),
                vertical=_rules(self.theme).space(2),
            ),
            background=(
                self.theme.disabled_surface if self.disabled
                else self.theme.surface_container_lowest
            ),
            radius=self.theme.radius_small,
            width=self.width,
            cross_align=Alignment.CENTER,
            accessibility_role="combobox",
            accessibility_label=self.label or self.placeholder,
            accessibility_value=self.value,
            accessibility_disabled=self.disabled,
            on_click=None if self.disabled else self._toggle,
        )
        rules = getattr(self.theme, "rules", None)
        rule_height = rules.control_height("medium") if rules is not None else 40
        self._header.min_width = self.theme.minimum_touch_target
        self._header.min_height = max(
            rule_height,
            self.theme.control_height_medium,
            self.theme.minimum_touch_target,
        )
        self._header.accessibility_role_description = "Option selector"
        self._header.accessibility_actions = (
            () if self.disabled else ("collapse", "expand", "set_value")
        )
        self._header.border_color = (
            self.theme.disabled_text if self.disabled else
            self.theme.danger if self.error_text else self.theme.outline_variant
        )
        self._header.border_width = 1
        self._header.focus_ring_color = None if self.disabled else self.theme.focus
        self._header.focus_ring_width = 2
        self._header.accessibility_hint = self.error_text or self.helper_text
        self._header.accessibility_invalid = self.error_text is not None
        self._header.accessibility_expanded = False
        self._header.on_key_down = None if self.disabled else self._key_down
        self._header.on_focus = self._focus
        self._header.on_blur = self._blur
        self._header.on_pointer_enter = self._pointer_enter
        self._header.on_pointer_leave = self._pointer_leave
        self.is_open = False
        self._overlay_handle = None
        self._overlay_option_nodes = []
        self._overlay_scroll_node = None
        option_nodes = self._option_nodes() if was_open and self.overlay_manager is None else []
        children = []
        if self.label:
            label_node = _text_node(
                self.label, color=self.theme.foreground,
                size=self.theme.type_label_large, font=self.theme.font, wrap=False,
            )
            children.append(label_node)
        children.append(self._header)
        children.extend(option_nodes)
        message = self.error_text or self.helper_text
        if message:
            message_node = _text_node(
                message,
                color=self.theme.danger if self.error_text else self.theme.muted,
                size=self.theme.type_body_small,
                font=self.theme.font,
                wrap=True,
            )
            children.append(message_node)
        self._root = LayoutNode.column(
            *children,
            spacing=_rules(self.theme).space(1),
            width=self.width,
            key=self.key,
            accessibility_role="group",
            accessibility_label=self.label or self.placeholder,
        )
        if was_open and self.overlay_manager is not None:
            self._set_open(True)
        else:
            self.is_open = was_open
        return self._root

    def _focus(self, _event=None) -> None:
        self._focused = True
        if self._header is not None and not self.disabled:
            self._header.border_color = self.theme.danger if self.error_text else self.theme.focus
            self._header.border_width = 2

    def _blur(self, _event=None) -> None:
        self._focused = False
        if self._header is not None:
            self._header.border_color = (
                self.theme.disabled_text if self.disabled else
                self.theme.danger if self.error_text else
                self.theme.outline if self._hovered else self.theme.outline_variant
            )
            self._header.border_width = 2 if self.error_text and not self.disabled else 1

    def _pointer_enter(self, _event=None) -> None:
        self._hovered = True
        if self._header is not None and not self.disabled and not self._focused:
            self._header.border_color = self.theme.danger if self.error_text else self.theme.outline

    def _pointer_leave(self, _event=None) -> None:
        self._hovered = False
        if self._header is not None and not self.disabled and not self._focused:
            self._header.border_color = self.theme.danger if self.error_text else self.theme.outline_variant
