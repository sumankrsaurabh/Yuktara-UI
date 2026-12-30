"""Public action composables. Each style supplies just its own defaults."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from compose.composition_local import LocalTheme
from compose.modifier import Modifier, PaddingValues
from components._base import _interactive, _animate_node_color, _blend_colors
from components._lucide import lucide_icon_node
from components.display import Text as TextWidget
from core.mobile import mobile_build
from core.shapes import Shape, Shapes
from core.theme import NativeTheme
from core.units import DpValue, dp, require_dp
from layout import Alignment, Insets, LayoutNode, MainAxisAlignment
from reactivity._composition import emit_layout_node
from ._slots import Content, content_nodes

Click = Callable[[], None]


@dataclass
class InteractionSource:
    pressed: bool = False
    hovered: bool = False
    focused: bool = False


@dataclass(frozen=True)
class BorderStroke:
    width: DpValue
    color: int

    def __post_init__(self) -> None:
        require_dp(self.width, "border width")


@dataclass(frozen=True)
class ButtonColors:
    container_color: int | None = None
    content_color: int | None = None
    disabled_container_color: int | None = None
    disabled_content_color: int | None = None


@dataclass(frozen=True)
class IconButtonColors(ButtonColors):
    pass


@dataclass(frozen=True)
class IconToggleButtonColors(IconButtonColors):
    checked_container_color: int | None = None
    checked_content_color: int | None = None


class ButtonDefaults:
    button_colors = staticmethod(ButtonColors)
    icon_button_colors = staticmethod(IconButtonColors)
    icon_toggle_button_colors = staticmethod(IconToggleButtonColors)


@dataclass(frozen=True)
class _MobileButton:
    on_click: Click
    label: str
    disabled: bool
    modifier: Modifier | None


def _palette(theme, colors, enabled, background, foreground):
    colors = colors or ButtonColors()
    if enabled:
        bg, fg = colors.container_color, colors.content_color
    else:
        bg, fg = colors.disabled_container_color, colors.disabled_content_color
        background = theme.disabled_surface if background is not None else None
        foreground = theme.disabled_text
    return background if bg is None else bg, foreground if fg is None else fg


def _activate(node, theme, on_click, enabled, source, foreground):
    if not callable(on_click):
        raise TypeError("on_click must be a zero-argument callable")
    if not isinstance(enabled, bool):
        raise TypeError("enabled must be a boolean")
    _interactive(node, theme, disabled=not enabled, on_click=lambda _event=None: on_click(), tint=foreground)
    if not enabled:
        return
    if source is not None:
        def track(attr, state, value):
            previous = getattr(node, attr)
            def update(event=None):
                setattr(source, state, value)
                if callable(previous):
                    previous(event)
            setattr(node, attr, update)
        track("on_pointer_down", "pressed", True)
        track("on_pointer_up", "pressed", False)
        track("on_pointer_cancel", "pressed", False)
        track("on_pointer_enter", "hovered", True)
        track("on_pointer_leave", "hovered", False)
        track("on_focus", "focused", True)
        track("on_blur", "focused", False)


def _finish(node, modifier, theme, children):
    if modifier is not None:
        node = modifier.apply(node, theme)
    return emit_layout_node(node, consumed=children)


def _validate_elevation(level: int) -> None:
    if type(level) is not int or not 0 <= level <= 5:
        raise ValueError("elevation level must be an integer in 0..5")


def _button(on_click, text, *, background, foreground, theme, modifier, enabled,
            shape, colors, content_padding, interaction_source, content, key,
            elevation=0, border=None):
    if (text is None) == (content is None):
        raise ValueError("Provide exactly one of text or content")
    if text is not None and (not isinstance(text, str) or not text.strip()):
        raise ValueError("text must be a non-empty string")
    _validate_elevation(elevation)
    bg, fg = _palette(theme, colors, enabled, background, foreground)
    inherited = []
    if text is not None:
        node = TextWidget(text, role="label", weight="semibold", color=fg,
                          align="center", truncate=True, theme=theme).build()
        children = ()
        label = text
    else:
        with LocalTheme.provides(theme):
            children = content_nodes(content)
        if not children:
            raise ValueError("Button content cannot be empty")
        labels = []
        def decorate(child):
            if child.text or child.accessibility_label:
                labels.append(child.text or child.accessibility_label)
            if getattr(child, "_inherit_content_color", False):
                child.text_color = fg
                inherited.append(child)
            for nested in child.children:
                decorate(nested)
        for child in children:
            if child.kind == "text":
                child.text_vertical_align = "center"
                if child.text_align == "start":
                    child.text_align = "center"
                if child.text_max_lines is None and child.text_layout_provider is None:
                    child.text_clip = True
                    child.text_max_lines = 1
                    child.text_wrap = False
            decorate(child)
            child.accessibility_hidden = True
        label = " ".join(labels)
        node = LayoutNode.row(*children, spacing=theme.space_2, cross_align=Alignment.CENTER,
                              main_align=MainAxisAlignment.CENTER)
    node.key = key
    node.min_height = theme.minimum_touch_target
    if content_padding is not None and not isinstance(content_padding, PaddingValues):
        raise TypeError("content_padding requires PaddingValues with dp() dimensions")
    if content_padding is None:
        # Centering the label in the touch target adds space above and below it.
        vertical = max(theme.space_2, (node.min_height - theme.type_body_small_line_height) / 2)
        node.padding = Insets.symmetric(horizontal=max(theme.space_4, 2 * vertical), vertical=theme.space_2)
    else:
        pad = content_padding.to_insets()
        minimum = 2 * max(pad.top, pad.bottom)
        node.padding = Insets(pad.top, max(pad.right, minimum), pad.bottom, max(pad.left, minimum))
    node.background = bg
    shape = shape or Shape(dp(theme.radius_pill))
    node.radius, node.corner_radii = shape.radius, shape.corner_radii
    node.outline = shape.outline
    node.shadow_elevation = elevation if enabled else 0
    if border is not None:
        node.border_width = require_dp(border.width, "border width")
        node.border_color = border.color
    node.accessibility_role = "button"
    node.accessibility_label = label
    _activate(node, theme, on_click, enabled, interaction_source, fg)
    if enabled and inherited:
        def tint_on(event_name, color):
            previous = getattr(node, event_name)
            def update(event=None):
                if previous:
                    previous(event)
                for child in inherited:
                    _animate_node_color(child, "text_color", color)
            setattr(node, event_name, update)
        tint_on("on_pointer_enter", _blend_colors(fg, theme.foreground, 0.12))
        tint_on("on_pointer_leave", fg)
    capture = mobile_build.get()
    if capture is not None and text is not None:
        capture.record(node, _MobileButton(on_click, text, not enabled, modifier))
    return _finish(node, modifier, theme, children)


def Button(
    on_click: Click,
    text: str | None = None,
    *,
    modifier: Modifier | None = None,
    enabled: bool = True,
    shape: Shape | None = None,
    colors: ButtonColors | None = None,
    elevation: int | None = None,
    content_padding: PaddingValues | None = None,
    interaction_source: InteractionSource | None = None,
    content: Content | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    theme = theme or LocalTheme.current
    return _button(
        on_click, text, background=theme.primary, foreground=theme.on_primary,
        theme=theme, modifier=modifier, enabled=enabled, shape=shape, colors=colors,
        elevation=0 if elevation is None else elevation,
        content_padding=content_padding, interaction_source=interaction_source,
        content=content, key=key,
    )


def FilledTonalButton(
    on_click: Click,
    text: str | None = None,
    *,
    modifier: Modifier | None = None,
    enabled: bool = True,
    shape: Shape | None = None,
    colors: ButtonColors | None = None,
    content_padding: PaddingValues | None = None,
    interaction_source: InteractionSource | None = None,
    content: Content | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    theme = theme or LocalTheme.current
    return _button(
        on_click, text, background=theme.primary_soft, foreground=theme.primary,
        theme=theme, modifier=modifier, enabled=enabled, shape=shape, colors=colors,
        content_padding=content_padding, interaction_source=interaction_source,
        content=content, key=key,
    )


def OutlinedButton(
    on_click: Click,
    text: str | None = None,
    *,
    modifier: Modifier | None = None,
    enabled: bool = True,
    shape: Shape | None = None,
    colors: ButtonColors | None = None,
    border: BorderStroke | None = None,
    content_padding: PaddingValues | None = None,
    interaction_source: InteractionSource | None = None,
    content: Content | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    theme = theme or LocalTheme.current
    return _button(
        on_click, text, background=None, foreground=theme.primary,
        theme=theme, modifier=modifier, enabled=enabled, shape=shape, colors=colors,
        border=border or BorderStroke(dp(1), theme.outline),
        content_padding=content_padding, interaction_source=interaction_source,
        content=content, key=key,
    )


def TextButton(
    on_click: Click,
    text: str | None = None,
    *,
    modifier: Modifier | None = None,
    enabled: bool = True,
    shape: Shape | None = None,
    colors: ButtonColors | None = None,
    content_padding: PaddingValues | None = None,
    interaction_source: InteractionSource | None = None,
    content: Content | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    theme = theme or LocalTheme.current
    return _button(
        on_click, text, background=None, foreground=theme.primary,
        theme=theme, modifier=modifier, enabled=enabled, shape=shape, colors=colors,
        content_padding=content_padding, interaction_source=interaction_source,
        content=content, key=key,
    )


def ElevatedButton(
    on_click: Click,
    text: str | None = None,
    *,
    modifier: Modifier | None = None,
    enabled: bool = True,
    shape: Shape | None = None,
    colors: ButtonColors | None = None,
    elevation: int = 2,
    content_padding: PaddingValues | None = None,
    interaction_source: InteractionSource | None = None,
    content: Content | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    theme = theme or LocalTheme.current
    return _button(
        on_click, text, background=theme.surface, foreground=theme.primary,
        theme=theme, modifier=modifier, enabled=enabled, shape=shape, colors=colors,
        elevation=elevation,
        content_padding=content_padding, interaction_source=interaction_source,
        content=content, key=key,
    )


def _icon_action(on_click, icon, description, *, theme, modifier, enabled, colors, key,
                 source=None, checked=None, shape=None, elevation=0, diameter=44):
    _validate_elevation(elevation)
    if not isinstance(description, str) or not description.strip():
        raise ValueError("content_description must be a non-empty string")
    bg, fg = _palette(theme, colors, enabled, None, theme.foreground)
    if checked and enabled:
        bg = theme.primary_soft if colors.checked_container_color is None else colors.checked_container_color
        fg = theme.primary if colors.checked_content_color is None else colors.checked_content_color
    node = lucide_icon_node(icon, 24, fg)
    node.key = key
    node.width = node.height = diameter
    node.min_width = node.min_height = theme.minimum_touch_target
    node.background = bg
    shape = shape or Shape(dp(theme.radius_pill))
    node.radius, node.corner_radii = shape.radius, shape.corner_radii
    node.outline = shape.outline
    node.shadow_elevation = elevation if enabled else 0
    node.accessibility_role = "checkbox" if checked is not None else "button"
    node.accessibility_label = description
    if checked is not None:
        node.accessibility_checked = checked
        node.accessibility_selected = checked
    _activate(node, theme, on_click, enabled, source, fg)
    return _finish(node, modifier, theme, ())


def IconButton(
    on_click: Click, icon: str, *, content_description: str,
    modifier: Modifier | None = None, enabled: bool = True,
    shape: Shape | None = None, colors: IconButtonColors | None = None, interaction_source: InteractionSource | None = None,
    key: str | None = None, theme: NativeTheme | None = None,
) -> LayoutNode:
    return _icon_action(on_click, icon, content_description, theme=theme or LocalTheme.current,
                        modifier=modifier, enabled=enabled, colors=colors, key=key, source=interaction_source, shape=shape)


def IconToggleButton(
    checked: bool, on_checked_change: Callable[[bool], None], icon: str, *,
    content_description: str, modifier: Modifier | None = None, enabled: bool = True,
    shape: Shape | None = None, colors: IconToggleButtonColors | None = None,
    key: str | None = None, theme: NativeTheme | None = None,
) -> LayoutNode:
    if not isinstance(checked, bool) or not callable(on_checked_change):
        raise TypeError("Expected boolean checked and callable on_checked_change")
    return _icon_action(lambda: on_checked_change(not checked), icon, content_description,
                        theme=theme or LocalTheme.current, modifier=modifier, enabled=enabled,
                        colors=colors or IconToggleButtonColors(), key=key, checked=checked, shape=shape)


def FloatingActionButton(
    on_click: Click, icon: str, *, content_description: str,
    modifier: Modifier | None = None, enabled: bool = True, shape: Shape | None = None,
    container_color: int | None = None, content_color: int | None = None,
    elevation: int = 3, key: str | None = None, theme: NativeTheme | None = None,
) -> LayoutNode:
    theme = theme or LocalTheme.current
    colors = IconButtonColors(theme.primary if container_color is None else container_color,
                              theme.on_primary if content_color is None else content_color)
    return _icon_action(on_click, icon, content_description, theme=theme, modifier=modifier,
                        enabled=enabled, colors=colors, key=key, shape=shape or Shapes.large,
                        elevation=elevation, diameter=56)


def ExtendedFloatingActionButton(
    on_click: Click, text: str | None = None, *, modifier: Modifier | None = None,
    enabled: bool = True, shape: Shape | None = None, container_color: int | None = None,
    content_color: int | None = None, elevation: int = 3, content: Content | None = None,
    key: str | None = None, theme: NativeTheme | None = None,
) -> LayoutNode:
    return Button(on_click, text, modifier=modifier, enabled=enabled, shape=shape,
                  colors=ButtonColors(container_color, content_color), elevation=elevation,
                  content_padding=PaddingValues.symmetric(horizontal=dp(32), vertical=dp(16)),
                  content=content, key=key, theme=theme)


__all__ = [
    "BorderStroke", "Button", "ButtonColors", "ButtonDefaults", "ElevatedButton",
    "ExtendedFloatingActionButton", "FilledTonalButton", "FloatingActionButton",
    "IconButton", "IconButtonColors", "IconToggleButton", "IconToggleButtonColors",
    "InteractionSource", "OutlinedButton", "PaddingValues", "Shape", "TextButton",
]
