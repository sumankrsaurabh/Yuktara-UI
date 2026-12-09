"""Shared helpers for building retained LayoutNode trees: node conversion and inset normalization."""
from __future__ import annotations

from math import isfinite
from typing import Sequence

from ..layout import Insets, LayoutNode
from ..typography import FontConfig


def _node(value) -> LayoutNode:
    if isinstance(value, LayoutNode):
        return value
    build = getattr(value, "build", None)
    if callable(build):
        result = build()
        if isinstance(result, LayoutNode):
            return result
        raise TypeError(
            f"{type(value).__name__}.build() must return a LayoutNode, got {type(result).__name__}"
        )
    raise TypeError(
        f"Expected a LayoutNode or Yuktara UI widget, got {type(value).__name__}"
    )


def _text_node(
    text: str,
    *,
    color: int,
    size: float = 14.0,
    weight: str = "normal",
    font: FontConfig | None = None,
    padding: Insets = Insets(),
    background=None,
    border_color=None,
    border_width: float = 0.0,
    radius: float = 0.0,
    width=None,
    height=None,
    align: str = "start",
    vertical_align: str = "start",
    letter_spacing: float = 0.0,
    wrap: bool = True,
    max_lines: int | None = None,
    role: str | None = None,
    label: str | None = None,
    value: str | None = None,
    disabled: bool = False,
    checked: bool | None = None,
    selected: bool | None = None,
    hint: str | None = None,
    key: str | None = None,
    on_click=None,
) -> LayoutNode:
    resolved_label = label if label is not None else (text if role is not None else None)
    font_kwargs = {}
    if font is not None:
        if not isinstance(font, FontConfig):
            raise TypeError("font must be a FontConfig instance or None")
        font_kwargs["font_family"] = font.family
    return LayoutNode(
        "text",
        key=key,
        text=text,
        text_color=color,
        font_size=size,
        font_weight=weight,
        padding=padding,
        background=background,
        border_color=border_color,
        border_width=border_width,
        radius=radius,
        width=width,
        height=height,
        text_align=align,
        text_wrap=wrap,
        text_vertical_align=vertical_align,
        text_letter_spacing=letter_spacing,
        text_max_lines=max_lines,
        accessibility_role=role,
        accessibility_label=resolved_label,
        accessibility_value=value,
        accessibility_hint=hint,
        accessibility_disabled=disabled,
        accessibility_checked=checked,
        accessibility_selected=selected,
        on_click=on_click,
        **font_kwargs,
    )


def _insets(value: float | Insets | Sequence[float], name: str) -> Insets:
    if isinstance(value, Insets):
        return value
    if isinstance(value, (tuple, list)):
        if len(value) == 2:
            h = _insets_number(value[0], name)
            v = _insets_number(value[1], name)
            return Insets(top=v, right=h, bottom=v, left=h)
        if len(value) == 4:
            top, right, bottom, left = (_insets_number(item, name) for item in value)
            return Insets(top=top, right=right, bottom=bottom, left=left)
        raise ValueError(f"{name} tuple/list must have 2 (horizontal, vertical) or 4 (top, right, bottom, left) values")
    return Insets.all(_insets_number(value, name))


def _insets_number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a non-negative number or Insets")
    number = float(value)
    if not isfinite(number) or number < 0.0:
        raise ValueError(f"{name} must be a finite non-negative number or Insets")
    return number