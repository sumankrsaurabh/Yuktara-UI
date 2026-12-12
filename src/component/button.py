"""Fresh button family: consistent shape, color, spacing, and interaction."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from layout import Alignment, Insets, LayoutNode, MainAxisAlignment, Size
from ._base import Component, _interactive, _row, _text_node
from ._lucide import lucide_icon_node

BUTTON_MIN_TOUCH_TARGET = 44
_HEIGHTS = {"small": 32, "medium": 40, "large": 48}


def _spinner(size: float, color: int) -> LayoutNode:
    node = LayoutNode.box(width=size, height=size, intrinsic_size=Size(size, size))
    node._spinner_phase = 0.0

    def paint(renderer, target):
        b = target.bounds
        radius = min(b.width, b.height) * 0.38
        draw_circle = getattr(renderer, "draw_circle", None)
        draw_arc = getattr(renderer, "draw_arc", None)
        if callable(draw_circle):
            draw_circle(b.x + b.width / 2, b.y + b.height / 2, radius, color, stroke_width=2)
        if callable(draw_arc):
            draw_arc(
                b.x + b.width / 2,
                b.y + b.height / 2,
                radius,
                -90 + target._spinner_phase * 360,
                240,
                color,
                stroke_width=2.2,
            )

    node.paint_callback = paint
    node.accessibility_hidden = True
    return node


@dataclass
class Button(Component):
    label: str
    on_click: Callable | None = None
    variant: str = "primary"
    size: str = "medium"
    shape: str = "pill"
    icon: str | None = None
    trailing_icon: str | None = None
    loading: bool = False
    disabled: bool = False
    enabled: bool | None = None
    selected: bool = False
    on_selected_change: Callable[[bool], None] | None = None
    selected_variant: str | None = None
    full_width: bool = False
    width: float | None = None
    min_width: float | None = None
    max_width: float | None = None
    content_padding: Insets | None = None
    minimum_touch_target: float | None = None
    elevation: int = 0
    accessibility_hint: str | None = None

    VARIANTS = frozenset({"primary", "secondary", "tertiary", "outline", "ghost", "text", "link", "danger"})
    STYLE_ALIASES = {"filled": "primary", "tinted": "secondary", "outlined": "outline", "destructive": "danger"}

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Button label must be non-empty")
        if not isinstance(self.variant, str):
            raise TypeError("variant must be a string")
        self.variant = self.STYLE_ALIASES.get(self.variant, self.variant)
        if self.variant not in self.VARIANTS:
            raise ValueError(f"Unsupported button variant: {self.variant!r}")
        if self.size not in _HEIGHTS:
            raise ValueError(f"Unsupported button size: {self.size!r}")
        if self.enabled is not None and not isinstance(self.enabled, bool):
            raise TypeError("enabled must be a bool or None")
        if self.selected_variant is not None:
            if not isinstance(self.selected_variant, str):
                raise TypeError("selected_variant must be a string or None")
            self.selected_variant = self.STYLE_ALIASES.get(
                self.selected_variant, self.selected_variant
            )
            if self.selected_variant not in self.VARIANTS:
                raise ValueError(
                    f"Unsupported selected button variant: {self.selected_variant!r}"
                )
        for name in ("disabled", "loading", "selected", "full_width"):
            if not isinstance(getattr(self, name), bool):
                raise TypeError(f"{name} must be a bool")
        if self.on_click is not None and not callable(self.on_click):
            raise TypeError("on_click must be callable or None")
        if self.on_selected_change is not None and not callable(self.on_selected_change):
            raise TypeError("on_selected_change must be callable or None")

    def build(self) -> LayoutNode:
        t = self.theme
        palette = {
            "primary": (t.primary, t.on_primary, None, 0),
            "secondary": (t.primary_soft, t.primary, None, 0),
            "tertiary": (t.surface_container, t.foreground, None, 0),
            "outline": (t.surface, t.foreground, t.outline_variant, 1),
            "ghost": (None, t.primary, None, 0),
            "text": (None, t.primary, None, 0),
            "link": (None, t.primary, None, 0),
            "danger": (t.danger, t.on_danger, None, 0),
        }
        inactive = self.disabled or self.enabled is False or self.loading

        def style_for(selected):
            variant = self.selected_variant if selected and self.selected_variant else self.variant
            background, foreground, border, border_width = palette[variant]
            if inactive and not self.loading:
                foreground = t.disabled_text
                if background is not None:
                    background = t.disabled_surface
                if border is not None:
                    border = t.border
            return background, foreground, border, border_width

        background, foreground, border, border_width = style_for(self.selected)

        height = _HEIGHTS[self.size]
        icon_size = {"small": 18, "medium": 22, "large": 24}[self.size]
        font_size = {"small": 13, "medium": 14, "large": 16}[self.size]
        content = []
        if self.loading:
            content.append(_spinner(icon_size, foreground))
        elif self.icon:
            content.append(lucide_icon_node(self.icon, icon_size, foreground))
        text = _text_node(
            self.label,
            color=foreground,
            size=font_size,
            weight="semibold",
            font=t.font,
            letter_spacing=0.0,
            align="center",
            vertical_align="center",
            wrap=False,
            role="button",
            label=self.label,
            disabled=inactive,
            selected=self.selected,
            key=self.key,
        )
        content.append(text)
        if self.trailing_icon and not self.loading:
            content.append(lucide_icon_node(self.trailing_icon, icon_size, foreground))
        icon_nodes = [item for item in content if item is not text]

        pad = self.content_padding or Insets.symmetric(
            vertical=t.space_1,
            horizontal=t.space_2,
        )
        radius = height / 2 if self.shape in {"pill", "capsule", "rounded"} else min(t.radius_large, height / 2)
        if len(content) == 1:
            node = text
            node.height = height
            node.padding = pad
            node.background = background
            node.radius = radius
            node.border_color = border
            node.border_width = border_width
        else:
            node = _row(
                *content,
                spacing=t.space_2,
                width=self.width,
                height=height,
                padding=pad,
                main_align=MainAxisAlignment.CENTER,
                background=background,
                radius=radius,
                border_color=border,
                border_width=border_width,
                accessibility_role="button",
                accessibility_label=self.label,
                accessibility_disabled=inactive,
                accessibility_selected=self.selected,
                accessibility_value="Loading" if self.loading else None,
                accessibility_hint=self.accessibility_hint,
                key=self.key,
            )
        node.width = self.width
        node.min_width = self.min_width
        node.max_width = self.max_width
        node.min_height = max(height, self.minimum_touch_target or t.minimum_touch_target)
        node.fit_background_to_content = True
        node.background_min_height = height
        node.shadow_elevation = self.elevation
        if self.full_width:
            node.weight = 1
        callback = self.on_click
        if self.on_selected_change:
            def activate(event=None):
                if inactive:
                    return
                self.selected = not self.selected
                background, foreground, border, border_width = style_for(self.selected)
                node.background = background
                node.border_color = border
                node.border_width = border_width
                node.accessibility_selected = self.selected
                text.text_color = foreground
                text.accessibility_selected = self.selected
                for icon_node in icon_nodes:
                    icon_node.text_color = foreground
                self.on_selected_change(self.selected)
                if callback:
                    callback(event)
        else:
            activate = callback
        _interactive(node, t, disabled=inactive, on_click=activate)
        if self.on_selected_change and not inactive:
            node.on_pointer_enter = lambda _event=None: setattr(
                node, "background", t.primary_soft
            )
            node.on_pointer_leave = lambda _event=None: setattr(
                node, "background", style_for(self.selected)[0]
            )
            node.on_pointer_down = lambda _event=None: setattr(
                node, "background", t.surface_container_highest
            )

            def pointer_up(event=None):
                pointer = getattr(event, "pointer", None)
                background = style_for(self.selected)[0]
                if getattr(pointer, "source", "mouse") != "touch":
                    background = t.primary_soft
                node.background = background

            node.on_pointer_up = pointer_up
        return node


@dataclass
class IconButton(Component):
    icon: str
    label: str
    on_click: Callable | None = None
    variant: str = "standard"
    disabled: bool = False
    shape: str = "rounded"
    icon_size: float = 22
    minimum_touch_target: float = 44

    def build(self) -> LayoutNode:
        t = self.theme
        if self.variant not in {"standard", "ghost", "filled", "tonal", "outlined"}:
            raise ValueError(f"Unsupported IconButton variant: {self.variant!r}")
        target = max(44, self.minimum_touch_target)
        styles = {
            "standard": (None, t.foreground, None, 0),
            "ghost": (None, t.primary, None, 0),
            "filled": (t.primary, t.on_primary, None, 0),
            "tonal": (t.primary_soft, t.primary, None, 0),
            "outlined": (t.surface, t.foreground, t.outline_variant, 1),
        }
        background, foreground, border, border_width = styles[self.variant]
        if self.disabled:
            foreground = t.disabled_text
            background = t.disabled_surface if background is not None else None
            border = t.border if border is not None else None
        radius = target / 2 if self.shape in {"pill", "circular"} else min(14, target / 2)
        node = LayoutNode.box(
            width=target,
            height=target,
            min_width=target,
            min_height=target,
            background=background,
            radius=radius,
            border_color=border,
            border_width=border_width,
            key=self.key,
            paint_callback=lambda renderer, target_node: paint_icon(
                renderer, self.icon, target_node.bounds, foreground, self.icon_size
            ),
            accessibility_role="button",
            accessibility_label=self.label,
            accessibility_disabled=self.disabled,
        )
        return _interactive(node, t, disabled=self.disabled, on_click=self.on_click)


def paint_icon(renderer, icon: str, bounds, color: int, size: float = 22) -> None:
    from ._lucide import paint_lucide_icon
    paint_lucide_icon(renderer, icon, bounds, color, size)


@dataclass
class ToggleButton(Component):
    label: str
    selected: bool = False
    on_change: Callable[[bool], None] | None = None
    variant: str = "outline"
    icon: str | None = None
    disabled: bool = False

    def build(self):
        return Button(
            label=self.label,
            variant=self.variant,
            icon=self.icon,
            selected=self.selected,
            selected_variant="primary",
            disabled=self.disabled,
            on_selected_change=self._changed,
            theme=self.theme,
            key=self.key,
        ).build()

    def _changed(self, selected):
        self.selected = selected
        if self.on_change:
            self.on_change(selected)


@dataclass
class SplitButton(Component):
    label: str
    on_click: Callable | None = None
    on_menu_click: Callable | None = None
    menu_label: str = "More actions"
    variant: str = "primary"
    disabled: bool = False

    def build(self):
        t = self.theme
        primary = Button(self.label, on_click=self.on_click, variant=self.variant,
                         disabled=self.disabled, theme=t).build()
        menu = IconButton("chevron-down", self.menu_label, on_click=self.on_menu_click,
                          variant="filled" if self.variant == "primary" else "outlined",
                          disabled=self.disabled, theme=t).build()
        menu.background = primary.background
        menu.radius = primary.radius
        divider = LayoutNode.box(width=1, height=24, background=t.outline_variant)
        pill_radius = primary.radius
        root = _row(primary, divider, menu, spacing=0, radius=pill_radius,
                    background=primary.background, key=self.key,
                    accessibility_role="group", accessibility_label=self.label)
        primary.radius = pill_radius
        menu.radius = pill_radius
        return root


@dataclass
class FloatingActionButton(Component):
    label: str
    icon: str | None = "plus"
    on_click: Callable | None = None
    size: str = "regular"
    extended: bool = False
    disabled: bool = False

    def build(self):
        t = self.theme
        diameter = {"small": 48, "regular": 56, "large": 96}[self.size]
        if self.extended:
            return Button(self.label, on_click=self.on_click, icon=self.icon,
                          size="large" if self.size == "large" else "medium",
                          disabled=self.disabled, theme=t, key=self.key).build()
        if not self.icon:
            raise ValueError("a circular floating action button needs an icon")
        fg = t.disabled_text if self.disabled else t.on_primary
        node = LayoutNode.box(width=diameter, height=diameter,
                              min_width=diameter, min_height=diameter,
                              background=t.disabled_surface if self.disabled else t.primary,
                              radius=diameter / 2, key=self.key,
                              paint_callback=lambda renderer, target: paint_icon(
                                  renderer, self.icon, target.bounds, fg, 24),
                              accessibility_role="button",
                              accessibility_label=self.label,
                              accessibility_disabled=self.disabled)
        return _interactive(node, t, disabled=self.disabled, on_click=self.on_click)


@dataclass
class LoadingButton(Button):
    loading: bool = True


@dataclass
class LinkButton(Button):
    variant: str = "link"


@dataclass
class CloseButton(IconButton):
    icon: str = "x"
    label: str = "Close"
    shape: str = "rounded"


@dataclass
class BackButton(IconButton):
    icon: str = "arrow-left"
    label: str = "Back"
    variant: str = "standard"


@dataclass
class OverflowButton(IconButton):
    icon: str = "ellipsis"
    label: str = "More actions"
    variant: str = "standard"


@dataclass
class MediaButton(IconButton):
    icon: str = "play"
    label: str = "Play"
    variant: str = "filled"


@dataclass
class ExpandButton(IconButton):
    expanded: bool = False
    icon: str = "chevron-down"
    label: str = "Expand"

    def build(self):
        self.icon = "chevron-up" if self.expanded else "chevron-down"
        return super().build()


@dataclass
class ButtonGroup(Component):
    buttons: tuple[Button, ...] = ()
    connected: bool = False

    def build(self):
        nodes = [button.build() for button in self.buttons]
        spacing = 0 if self.connected else self.theme.space_2
        return _row(*nodes, spacing=spacing, key=self.key,
                    accessibility_role="group", accessibility_label="Actions")


__all__ = [
    "BackButton", "Button", "ButtonGroup", "CloseButton", "ExpandButton",
    "FloatingActionButton", "IconButton", "LinkButton", "LoadingButton",
    "MediaButton", "OverflowButton", "SplitButton", "ToggleButton",
]
