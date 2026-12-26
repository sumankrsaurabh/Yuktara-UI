"""Declarative actions that can be compiled to native mobile controls."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from layout import LayoutNode


def _text_target(target: LayoutNode) -> LayoutNode:
    if not isinstance(target, LayoutNode) or target.kind != "text":
        raise TypeError("mobile action target must be a text LayoutNode")
    return target


@dataclass(frozen=True)
class Increment:
    """Add a numeric amount to the text value of a screen-local text node."""

    target: LayoutNode
    amount: int | float = 1

    def __post_init__(self) -> None:
        _text_target(self.target)
        if isinstance(self.amount, bool) or not isinstance(self.amount, (int, float)):
            raise TypeError("increment amount must be a finite number")
        if not isfinite(float(self.amount)):
            raise ValueError("increment amount must be a finite number")

    def __call__(self) -> None:
        try:
            current = float(self.target.text)
        except (TypeError, ValueError) as exc:
            raise ValueError("increment target text must be numeric") from exc
        result = current + self.amount
        self.target.text = str(int(result) if result.is_integer() else result)


@dataclass(frozen=True)
class BindText:
    """Mirror a text input value into a screen-local text node."""

    target: LayoutNode
    prefix: str = ""

    def __post_init__(self) -> None:
        _text_target(self.target)
        if not isinstance(self.prefix, str):
            raise TypeError("text prefix must be a string")

    def __call__(self, value: object) -> None:
        self.target.text = self.prefix + str(value)


__all__ = ["BindText", "Increment"]