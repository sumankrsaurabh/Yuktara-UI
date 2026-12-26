"""Composable factories that produce nodes for the native layout pipeline."""
from __future__ import annotations

from typing import Any

from components import Box as _Box
from components import Button as _Button
from components import Column as _Column
from components import Row as _Row
from components import Spacer as _Spacer
from components import Surface as _Surface
from components import Text as _Text
from layout import LayoutNode
from reactivity._composition import emit_layout_node


def _create(component_type, *args, consumed=(), **kwargs) -> LayoutNode:
    node = component_type(*args, **kwargs).build()
    if not isinstance(node, LayoutNode):
        raise TypeError(f"{component_type.__name__}.build() must return a LayoutNode")
    return emit_layout_node(node, consumed=consumed)


class UI:
    """Material component constructors for declarative screens."""

    @staticmethod
    def Text(text: str, **options: Any) -> LayoutNode:
        return _create(_Text, text, **options)

    @staticmethod
    def Button(label: str, **options: Any) -> LayoutNode:
        return _create(_Button, label, **options)

    @staticmethod
    def Row(*children: Any, spacing: float = 8, **options: Any) -> LayoutNode:
        return _create(_Row, children=children, spacing=spacing, consumed=children, **options)

    @staticmethod
    def Column(*children: Any, spacing: float = 8, **options: Any) -> LayoutNode:
        return _create(_Column, children=children, spacing=spacing, consumed=children, **options)

    @staticmethod
    def Box(child: Any = None, **options: Any) -> LayoutNode:
        return _create(_Box, child=child, consumed=(child,), **options)

    @staticmethod
    def Surface(child: Any = None, **options: Any) -> LayoutNode:
        return _create(_Surface, child=child, consumed=(child,), **options)

    @staticmethod
    def Spacer(*, weight: float | None = None, **options: Any) -> LayoutNode:
        if weight is not None:
            if "flex" in options:
                raise TypeError("Spacer accepts either weight or flex, not both")
            options["flex"] = weight
        return _create(_Spacer, **options)


__all__ = ["UI"]