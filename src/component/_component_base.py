"""Small base class shared by the rebuilt native component library."""
from __future__ import annotations

from dataclasses import dataclass

from compose.composition_local import LocalTheme
from core.theme import NativeTheme


@dataclass(kw_only=True)
class Component:
    theme: NativeTheme | None = None
    key: str | None = None
    modifier: object | None = None

    def __post_init__(self) -> None:
        if self.theme is None:
            self.theme = LocalTheme.current
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme")
        if self.key is not None and not isinstance(self.key, str):
            raise TypeError("key must be a string or None")
        if self.modifier is not None:
            if not hasattr(self.modifier, "apply"):
                raise TypeError("modifier must be a compose.modifier.Modifier or None")

    def apply_modifier(self, node):
        if self.modifier is not None:
            return self.modifier.apply(node, self.theme)
        return node

    def build(self):
        raise NotImplementedError
