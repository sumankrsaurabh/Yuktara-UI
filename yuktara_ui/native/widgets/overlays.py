"""Native overlay widgets: dialogs, popovers, tooltips, menus, alerts and toasts."""
from __future__ import annotations

from ..composition_local import LocalTheme

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from math import isfinite
from typing import Callable, Sequence

from ..design_rules import LayoutRules
from ..._generated_design_tokens import (
    TOKEN_COLOR_LIGHT_FOREGROUND,
    TOKEN_FEEDBACK_TOAST_DURATION,
)
from ..layout import Alignment, Insets, LayoutNode, MainAxisAlignment, Size
from ..theme import NativeTheme
from ._keycodes import _ACTIVATE_KEYS, _KEY_DOWN, _KEY_UP, _unmodified
from ._lucide import canonical_icon_name, lucide_icon_node


def _rules(theme: NativeTheme) -> LayoutRules:
    return getattr(theme, "rules", LayoutRules())


def _positive_number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite positive number")
    result = float(value)
    if not isfinite(result) or result <= 0.0:
        raise ValueError(f"{name} must be a finite positive number")
    return result


def _nonnegative_number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite non-negative number")
    result = float(value)
    if not isfinite(result) or result < 0.0:
        raise ValueError(f"{name} must be a finite non-negative number")
    return result


def _as_node(
    value, color: int = TOKEN_COLOR_LIGHT_FOREGROUND, *, font_family: str = "Inter"
) -> LayoutNode:
    if isinstance(value, LayoutNode):
        return value
    if isinstance(value, str):
        return LayoutNode(
            "text",
            text=value,
            font_family=font_family,
            font_size=16,
            text_color=color,
            intrinsic_size=Size(max(1, len(value)) * 7.5, 20),
        )
    build = getattr(value, "build", None)
    if callable(build):
        node = build()
        if isinstance(node, LayoutNode):
            return node
        raise TypeError(
            f"{type(value).__name__}.build() must return a LayoutNode, got {type(node).__name__}"
        )
    raise TypeError(
        f"Expected a LayoutNode, string or Yuktara UI widget, got {type(value).__name__}"
    )


def _content_nodes(
    content, color: int = TOKEN_COLOR_LIGHT_FOREGROUND, *, font_family: str = "Inter"
) -> list[LayoutNode]:
    if content is None:
        return []
    if (
        isinstance(content, (str, bytes, LayoutNode, Mapping))
        or callable(getattr(content, "build", None))
    ):
        return [_as_node(content, color, font_family=font_family)]
    if isinstance(content, Iterable):
        return [_as_node(item, color, font_family=font_family) for item in content]
    return [_as_node(content, color, font_family=font_family)]


@dataclass
class Dialog:
    """A dialog surface. Display it with ``runtime.overlays.show_dialog``."""
    title: str
    content: object = ()
    actions: Sequence[object] = ()
    width: float | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("Dialog title must not be empty")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        resolved_width = _rules(self.theme).dialog_width_md if self.width is None else self.width
        object.__setattr__(self, "width", _positive_number(resolved_width, "Dialog width"))

    def build(self) -> LayoutNode:
        t = self.theme
        r = _rules(t)
        header = LayoutNode(
            "text",
            text=self.title,
            font_family=t.font.family,
            font_size=t.type_title_large,
            font_weight="semibold",
            text_color=t.foreground,
            intrinsic_size=Size(max(1, len(self.title)) * 10, 26),
            accessibility_role="heading",
            accessibility_label=self.title,
        )
        body = _content_nodes(self.content, t.foreground, font_family=t.font.family)
        action_nodes = _content_nodes(self.actions, t.foreground, font_family=t.font.family)
        children = [header, *body]
        if action_nodes:
            children.append(
                LayoutNode.row(
                    *action_nodes,
                    spacing=r.space(2),
                    main_align=MainAxisAlignment.END,
                    cross_align=Alignment.CENTER,
                )
            )
        return LayoutNode.column(
            *children,
            spacing=r.space(4),
            padding=Insets.all(r.space(6)),
            width=self.width,
            background=t.surface_container_low,
            radius=t.radius_medium,
            border_color=t.outline_variant,
            border_width=1,
            key=self.key,
            accessibility_role="dialog",
            accessibility_label=self.title,
        )


@dataclass
class Popover:
    """A compact anchored surface. Display with ``runtime.overlays.show_popover``."""
    content: object
    width: float | None = None
    padding: float | None = None
    spacing: float | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    accessibility_label: str = "Popover"
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        r = _rules(self.theme)
        object.__setattr__(
            self, "width", _positive_number(r.popover_width if self.width is None else self.width, "Popover width")
        )
        object.__setattr__(
            self, "padding", _nonnegative_number(r.space(3) if self.padding is None else self.padding, "Popover padding")
        )
        object.__setattr__(
            self, "spacing", _nonnegative_number(r.space(2) if self.spacing is None else self.spacing, "Popover spacing")
        )

    def build(self) -> LayoutNode:
        t = self.theme
        return LayoutNode.column(
            *_content_nodes(self.content, t.foreground, font_family=t.font.family),
            spacing=self.spacing,
            padding=Insets.all(self.padding),
            width=self.width,
            background=t.surface_container,
            radius=t.radius_medium,
            border_color=t.outline_variant,
            border_width=1,
            key=self.key,
            accessibility_role="group",
            accessibility_label=self.accessibility_label,
        )


@dataclass
class Tooltip:
    text: str
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.text, str) or not self.text.strip():
            raise ValueError("Tooltip text must not be empty")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        t = self.theme
        r = _rules(t)
        background = t.inverse_surface
        foreground = t.inverse_on_surface
        return LayoutNode(
            "text",
            text=self.text,
            font_family=t.font.family,
            font_size=t.type_label_medium,
            text_color=foreground,
            padding=Insets.symmetric(vertical=r.space(1), horizontal=r.space(2)),
            background=background,
            border_color=t.border,
            border_width=1,
            radius=t.radius_small,
            key=self.key,
            accessibility_role="tooltip",
            accessibility_label=self.text,
        )


@dataclass
class MenuItem:
    label: str
    on_click: Callable | None = None
    shortcut: str | None = None
    disabled: bool = False

    def __post_init__(self):
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Menu item label must not be empty")
        if self.on_click is not None and not callable(self.on_click):
            raise TypeError("Menu item on_click must be callable")
        if self.shortcut is not None and not isinstance(self.shortcut, str):
            raise TypeError("Menu item shortcut must be a string or None")
        if not isinstance(self.disabled, bool):
            raise TypeError("Menu item disabled must be a boolean")


@dataclass
class ContextMenu:
    items: Sequence[MenuItem]
    width: float | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    accessibility_label: str = "Context menu"
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        r = _rules(self.theme)
        object.__setattr__(
            self,
            "width",
            _positive_number(r.context_menu_width if self.width is None else self.width, "ContextMenu width"),
        )
        if isinstance(self.items, (str, bytes)):
            raise TypeError("ContextMenu items must be MenuItem instances")
        normalized_items = tuple(self.items)
        if not normalized_items:
            raise ValueError("ContextMenu requires at least one item")
        if any(not isinstance(item, MenuItem) for item in normalized_items):
            raise TypeError("ContextMenu items must be MenuItem instances")
        object.__setattr__(self, "items", normalized_items)

    def build(self) -> LayoutNode:
        t = self.theme
        r = _rules(t)
        nodes: list[LayoutNode] = []
        active_state = {"index": -1, "interaction": "focus"}

        def highlight(target_index: int, interaction: str = "focus") -> None:
            active_state["index"] = target_index
            active_state["interaction"] = interaction
            for idx, item_node in enumerate(nodes):
                if idx != target_index:
                    item_node.background = None
                elif interaction == "pressed":
                    item_node.background = t.surface_container_high
                elif interaction == "hover":
                    item_node.background = t.surface_container_low
                else:
                    item_node.background = t.primary_soft
                item_node.accessibility_focused = idx == target_index and interaction == "focus"

        def move_focus(current_index: int, delta: int) -> None:
            count = len(self.items)
            for step in range(1, count + 1):
                candidate = (current_index + delta * step) % count
                if not self.items[candidate].disabled:
                    highlight(candidate)
                    return

        for index, item in enumerate(self.items):
            label = f"{item.label}    {item.shortcut}" if item.shortcut else item.label
            node = LayoutNode(
                "text",
                text=label,
                font_family=t.font.family,
                font_size=t.type_label_large,
                text_color=t.disabled_text if item.disabled else t.foreground,
                padding=Insets.symmetric(vertical=r.space(2), horizontal=r.space(3)),
                radius=t.radius_small,
                accessibility_role="menuitem",
                accessibility_label=item.label,
                accessibility_disabled=item.disabled,
                on_click=None if item.disabled else item.on_click,
            )
            node.min_width = t.minimum_touch_target
            node.min_height = t.minimum_touch_target
            if not item.disabled:
                node.focus_ring_color = t.focus
                node.focus_ring_width = 2.0
                node.on_pointer_enter = lambda _event=None, idx=index: highlight(idx, "hover")
                node.on_pointer_down = lambda _event=None, idx=index: highlight(idx, "pressed")
                node.on_pointer_up = lambda _event=None, idx=index: highlight(idx, "hover")
                node.on_pointer_leave = (
                    lambda _event=None, idx=index: highlight(-1, "idle")
                    if active_state["index"] == idx else None
                )
                node.on_focus = lambda _event=None, idx=index: highlight(idx, "focus")

                def on_key(event, idx=index, callback=item.on_click) -> bool:
                    key = getattr(event, "key", None)
                    code = getattr(key, "keycode", key)
                    mod = int(getattr(key, "mod", getattr(event, "mod", 0)) or 0)
                    if not _unmodified(mod):
                        return False
                    if code == _KEY_DOWN:
                        move_focus(idx, 1)
                        return True
                    if code == _KEY_UP:
                        move_focus(idx, -1)
                        return True
                    if code in _ACTIVATE_KEYS and callback is not None:
                        callback(event)
                        return True
                    return False

                node.on_key_down = on_key
            nodes.append(node)

        return LayoutNode.column(
            *nodes,
            spacing=r.space(1),
            padding=Insets.all(r.space(2)),
            width=self.width,
            background=t.surface_container,
            radius=t.radius_medium,
            border_color=t.outline_variant,
            border_width=1,
            key=self.key,
            accessibility_role="menu",
            accessibility_label=self.accessibility_label,
        )


@dataclass
class Alert:
    """Inline semantic feedback panel for important contextual messages."""
    message: str
    title: str | None = None
    variant: str = "info"
    icon: str | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    VARIANTS = frozenset({"info", "success", "warning", "danger"})

    def __post_init__(self):
        if not isinstance(self.message, str) or not self.message.strip():
            raise ValueError("Alert message must be a non-empty string")
        if self.title is not None and not isinstance(self.title, str):
            raise TypeError("Alert title must be a string or None")
        if self.variant not in self.VARIANTS:
            raise ValueError(f"Unsupported alert variant: {self.variant}")
        if self.icon is not None and not isinstance(self.icon, str):
            raise TypeError("Alert icon must be a string or None")
        if self.icon is not None:
            canonical_icon_name(self.icon)
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        t = self.theme
        r = _rules(t)
        palette = {
            "info": (t.info_soft, t.info, "info"),
            "success": (t.success_soft, t.success, "circle-check"),
            "warning": (t.warning_soft, t.warning_text, "triangle-alert"),
            "danger": (t.danger_soft, t.danger, "circle-x"),
        }
        background, accent, default_icon = palette[self.variant]
        icon = lucide_icon_node(self.icon or default_icon, r.icon_lg, accent)
        icon.width = r.icon_lg
        icon.min_width = r.icon_lg
        icon.accessibility_role = "image"
        icon.accessibility_label = self.variant.capitalize()
        message_nodes = []
        if self.title:
            message_nodes.append(
                LayoutNode(
                    "text",
                    text=self.title,
                    text_color=t.on_surface,
                    font_family=t.font.family,
                    font_size=t.type_title_medium,
                    font_weight="semibold",
                    accessibility_role="heading",
                    accessibility_label=self.title,
                )
            )
        message_nodes.append(
            LayoutNode(
                "text",
                text=self.message,
                text_color=t.on_surface,
                font_family=t.font.family,
                font_size=t.type_body_medium,
                accessibility_role="text",
                accessibility_label=self.message,
            )
        )
        content = LayoutNode.column(
            *message_nodes,
            spacing=r.space(1),
            cross_align=Alignment.START,
        )
        content.weight = 1.0
        return LayoutNode.row(
            icon,
            content,
            spacing=r.space(3),
            padding=Insets.all(r.space(4)),
            background=background,
            radius=t.radius_small,
            border_color=accent,
            border_width=1,
            cross_align=Alignment.CENTER,
            key=self.key,
            accessibility_role="alert" if self.variant == "danger" else "status",
            accessibility_label=self.title or self.message,
            accessibility_value=self.message if self.title else None,
            accessibility_live="assertive" if self.variant == "danger" else "polite",
        )


@dataclass
class Toast:
    message: str
    variant: str = "info"
    duration_ms: int | None = int(TOKEN_FEEDBACK_TOAST_DURATION)
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    VARIANTS = frozenset({"info", "success", "warning", "danger"})

    def __post_init__(self):
        if not isinstance(self.message, str) or not self.message.strip():
            raise ValueError("Toast message must not be empty")
        if self.variant not in self.VARIANTS:
            raise ValueError(f"Unsupported toast variant: {self.variant}")
        if self.duration_ms is not None:
            if (
                isinstance(self.duration_ms, bool)
                or not isinstance(self.duration_ms, int)
                or self.duration_ms <= 0
            ):
                raise ValueError("Toast duration_ms must be a positive integer or None")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        t = self.theme
        r = _rules(t)
        accents = {
            "info": t.info,
            "success": t.success,
            "warning": t.warning,
            "danger": t.danger,
        }
        return LayoutNode(
            "text",
            text=self.message,
            font_family=t.font.family,
            font_size=t.type_label_large,
            font_weight="medium",
            text_color=t.foreground,
            padding=Insets.symmetric(vertical=r.space(3), horizontal=r.space(4)),
            background=t.surface_container_high,
            radius=t.radius_medium,
            border_color=accents[self.variant],
            border_width=1.5,
            key=self.key,
            accessibility_role="status",
            accessibility_label=self.message,
            accessibility_live="assertive" if self.variant == "danger" else "polite",
        )