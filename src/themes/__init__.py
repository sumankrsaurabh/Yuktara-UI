"""Theme layer: design tokens and light/dark switching."""

from .colors import DARK, LIGHT, Palette, with_alpha
from .theme import (
    DARK_THEME,
    LIGHT_THEME,
    Motion,
    Radius,
    Shadow,
    Shadows,
    Sizes,
    Spacing,
    TextStyle,
    Theme,
    Typography,
    current_theme,
    on_theme_change,
    set_theme,
)

__all__ = [
    "DARK",
    "DARK_THEME",
    "LIGHT",
    "LIGHT_THEME",
    "Motion",
    "Palette",
    "Radius",
    "Shadow",
    "Shadows",
    "Sizes",
    "Spacing",
    "TextStyle",
    "Theme",
    "Typography",
    "current_theme",
    "on_theme_change",
    "set_theme",
    "with_alpha",
]


def __getattr__(name: str):
    if name == "NativeTheme":
        from core.theme import NativeTheme

        return NativeTheme
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
