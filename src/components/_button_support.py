"""Public state objects shared by all action components."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ButtonColors:
    background: int | None = None
    foreground: int | None = None
    disabled_background: int | None = None
    disabled_foreground: int | None = None
    border: int | None = None


@dataclass
class ButtonInteractionSource:
    pressed: bool = False
    hovered: bool = False
    focused: bool = False


__all__ = ["ButtonColors", "ButtonInteractionSource"]
