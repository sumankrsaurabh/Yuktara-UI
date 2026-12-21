"""Portable event actions callable on desktop and compilable to native mobile controls."""
from dataclasses import dataclass

from layout import LayoutNode


@dataclass(frozen=True)
class Increment:
    """Add an integer to a Text node when a button is pressed."""

    target: LayoutNode
    amount: int = 1

    def __post_init__(self):
        if type(self.amount) is not int:
            raise TypeError("Increment amount must be an integer")
        int(self.target.text)

    def __call__(self, _event=None):
        self.target.text = str(int(self.target.text) + self.amount)


@dataclass(frozen=True)
class BindText:
    """Display an input's changed value in another Text node."""

    target: LayoutNode
    prefix: str = ""

    def __call__(self, value):
        self.target.text = self.prefix + str(value)
