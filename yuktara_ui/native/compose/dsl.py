"""Concise object-oriented composition built on the existing widget factories."""
from __future__ import annotations

from typing import TypeVar

from ..layout import LayoutNode
from ..reactivity.state import RecomposeScope, State, mutable_state_of, remember
from ..widgets._base import _node
from ..widgets.buttons import Button as ButtonWidget
from ..widgets.containers import column, row, stack
from ..widgets.display import Box, Text

T = TypeVar("T")


class Composable:
    """Reusable component with remembered state and reactive recomposition."""

    def __init__(self, *, key: str | None = None) -> None:
        self.key = key
        self._scope: RecomposeScope | None = None

    def render(self) -> LayoutNode | object:
        raise NotImplementedError

    def state(self, initial: T, *, key: object = None) -> State[T]:
        return remember(lambda: mutable_state_of(initial), key)

    def build(self) -> LayoutNode:
        if self._scope is None:
            self._scope = RecomposeScope(lambda: _node(self.render()), key=self.key)
        return self._scope.compose()

    __call__ = build


def Button(label: str, **kwargs) -> LayoutNode:
    """Build a button using the native widget's full set of options."""
    return ButtonWidget(label, **kwargs).build()


StatefulComposable = Composable
ComposeBox = Box
ComposeButton = Button
ComposeColumn = column
ComposeRow = row
ComposeText = Text


class UI:
    """Capitalized aliases for concise declarative component trees."""

    Composable = Composable
    StatefulComposable = Composable
    Row = staticmethod(row)
    Column = staticmethod(column)
    Stack = staticmethod(stack)
    Box = staticmethod(Box)
    Text = staticmethod(Text)
    Button = staticmethod(Button)


__all__ = [
    "Button",
    "ComposeBox",
    "ComposeButton",
    "ComposeColumn",
    "ComposeRow",
    "ComposeText",
    "Composable",
    "StatefulComposable",
    "UI",
]
