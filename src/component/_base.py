"""Layout node factories shared by the fresh component implementations."""
from __future__ import annotations

from layout import Alignment, Insets, LayoutNode, MainAxisAlignment
from ._component_base import Component


def _text_node(
    text: str,
    *,
    color: int,
    size: float = 14,
    weight: str = "normal",
    font=None,
    padding: Insets = Insets(),
    background=None,
    border_color=None,
    border_width: float = 0,
    radius: float = 0,
    width=None,
    height=None,
    align: str = "start",
    vertical_align: str = "center",
    letter_spacing: float = 0,
    wrap: bool = False,
    role: str | None = None,
    label: str | None = None,
    value: str | None = None,
    disabled: bool = False,
    selected: bool | None = None,
    on_click=None,
    key: str | None = None,
) -> LayoutNode:
    node = LayoutNode(
        "text",
        key=key,
        text=text,
        text_color=color,
        font_size=size,
        font_family=font.family if font is not None else "Inter",
        font_weight=weight,
        padding=padding,
        background=background,
        border_color=border_color,
        border_width=border_width,
        radius=radius,
        width=width,
        height=height,
        text_align=align,
        text_vertical_align=vertical_align,
        text_letter_spacing=letter_spacing,
        text_wrap=wrap,
        accessibility_role=role,
        accessibility_label=label or (text if role else None),
        accessibility_value=value,
        accessibility_disabled=disabled,
        accessibility_selected=selected,
        on_click=on_click,
    )
    return node


def _interactive(node: LayoutNode, theme, *, disabled=False, on_click=None):
    node.accessibility_role = node.accessibility_role or "button"
    node.accessibility_disabled = disabled
    node.on_click = None if disabled else on_click
    node.focus_ring_color = None if disabled else theme.focus
    node.focus_ring_width = 2
    node.accessibility_actions = () if disabled else ("activate",)
    node.on_focus = lambda _event=None: setattr(node, "focus_visible", True)
    node.on_blur = lambda _event=None: setattr(node, "focus_visible", False)
    if disabled:
        return node
    resting = node.background
    hover = theme.primary_soft if resting is None or resting == theme.primary else theme.primary_soft
    pressed = theme.surface_container_highest
    node.on_pointer_enter = lambda _event=None: setattr(node, "background", hover)
    node.on_pointer_leave = lambda _event=None: setattr(node, "background", resting)
    node.on_pointer_down = lambda _event=None: setattr(node, "background", pressed)
    def pointer_up(event=None):
        pointer = getattr(event, "pointer", None)
        background = resting if getattr(pointer, "source", "mouse") == "touch" else hover
        node.background = background
    node.on_pointer_up = pointer_up
    return node


def _box(child=None, **kwargs):
    return LayoutNode.box(child, **kwargs)


def _row(*children, **kwargs):
    kwargs.setdefault("cross_align", Alignment.CENTER)
    return LayoutNode.row(*children, **kwargs)


def _column(*children, **kwargs):
    return LayoutNode.column(*children, **kwargs)


__all__ = ["Component", "_box", "_column", "_interactive", "_row", "_text_node"]
