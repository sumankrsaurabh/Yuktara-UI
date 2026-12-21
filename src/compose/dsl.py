"""Declarative UI tree factories over the layout primitives."""
from __future__ import annotations

from layout import LayoutNode
from reactivity._composition import emit_layout_node
from components.button import Button as ButtonWidget
from components.containers import Spacer, column, row, stack
from components.display import Box, Text as TextWidget, _as_node
from components.surfaces import Surface
from core.theme import NativeTheme
from compose.composition_local import LocalTheme
from compose.modifier import Modifier

def Button(label: str, **kwargs) -> LayoutNode:
    """Build a button using the native widget's full set of options."""
    return emit_layout_node(ButtonWidget(label, **kwargs).build())


def _text(text: str, **kwargs) -> LayoutNode:
    return emit_layout_node(_as_node(TextWidget(text, **kwargs)))


def _apply_modifier(
    node: LayoutNode,
    modifier: Modifier | None,
    theme: NativeTheme | None,
) -> LayoutNode:
    if modifier is None:
        return node
    if not isinstance(modifier, Modifier):
        raise TypeError("modifier must be a Modifier or None")
    return modifier.apply(node, theme or LocalTheme.current)


def _column(*children, modifier: Modifier | None = None, theme: NativeTheme | None = None, **kwargs) -> LayoutNode:
    node = column(*children, **kwargs)
    return emit_layout_node(
        _apply_modifier(node, modifier, theme), consumed=children
    )


def _row(*children, modifier: Modifier | None = None, theme: NativeTheme | None = None, **kwargs) -> LayoutNode:
    node = row(*children, **kwargs)
    return emit_layout_node(
        _apply_modifier(node, modifier, theme), consumed=children
    )


def _stack(*children, modifier: Modifier | None = None, theme: NativeTheme | None = None, **kwargs) -> LayoutNode:
    node = stack(*children, **kwargs)
    return emit_layout_node(
        _apply_modifier(node, modifier, theme), consumed=children
    )


def _box(*args, **kwargs) -> LayoutNode:
    child = args[0] if args else kwargs.get("child")
    return emit_layout_node(_as_node(Box(*args, **kwargs)), consumed=(child,))


def _surface(content=None, *, modifier: Modifier | None = None, theme: NativeTheme | None = None, **kwargs) -> LayoutNode:
    node = Surface(child=content, modifier=modifier, theme=theme, **kwargs).build()
    return emit_layout_node(node, consumed=(content,))


def _spacer(*, width: float = 0, height: float = 0, weight: float | None = None, modifier: Modifier | None = None, theme: NativeTheme | None = None) -> LayoutNode:
    node = Spacer(width=width, height=height, flex=weight, modifier=modifier, theme=theme).build()
    return emit_layout_node(node)


Text = TextWidget


class UI:
    """Capitalized aliases for concise declarative component trees."""

    Row = staticmethod(_row)
    Column = staticmethod(_column)
    Stack = staticmethod(_stack)
    Box = staticmethod(_box)
    Surface = staticmethod(_surface)
    Spacer = staticmethod(_spacer)
    Text = staticmethod(_text)
    Button = staticmethod(Button)


__all__ = [
    "Button",
    "UI",
]
