"""Theme: every design token a widget may read, plus light/dark switching.

Widgets read tokens from `current_theme()` and never hard-code values.
Swapping the theme (appearance or density) is done only through `set_theme()`.

Make a variant by replacing one part of an existing theme:

    from dataclasses import replace
    compact = replace(LIGHT_THEME, sizes=Sizes(control_md=30))
"""

from collections.abc import Callable
from dataclasses import dataclass

from .colors import DARK, LIGHT, Palette

__all__ = [
    "DARK_THEME",
    "LIGHT_THEME",
    "Motion",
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
]


def __getattr__(name: str):
    if name != "NativeTheme":
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from core.theme import NativeTheme

    return NativeTheme


@dataclass(frozen=True, slots=True)
class Spacing:
    """One spacing scale for padding, gaps and margins (px)."""

    xs: int = 4
    sm: int = 8
    md: int = 12
    lg: int = 16
    xl: int = 24
    xxl: int = 32


@dataclass(frozen=True, slots=True)
class Radius:
    """One corner-radius scale (px)."""

    sm: int = 6
    md: int = 10
    lg: int = 14
    xl: int = 20
    pill: int = 999


@dataclass(frozen=True, slots=True)
class Sizes:
    """Control dimensions (px). `control_lg` is the minimum touch target."""

    control_sm: int = 28
    control_md: int = 36
    control_lg: int = 44
    icon: int = 20
    focus_ring_width: int = 2


@dataclass(frozen=True, slots=True)
class TextStyle:
    """Size in px, weight 100-900, line height as a multiple of size."""

    size: int
    weight: int = 400
    line_height: float = 1.4


@dataclass(frozen=True, slots=True)
class Typography:
    """Type scale. The render layer uses the first installed family."""

    families: tuple[str, ...] = (
        "Inter", "SF Pro Text", "Segoe UI", "Roboto", "Noto Sans", "sans-serif",
    )
    caption: TextStyle = TextStyle(12)
    label: TextStyle = TextStyle(13, 500)
    body: TextStyle = TextStyle(14)
    subtitle: TextStyle = TextStyle(16, 600)
    title: TextStyle = TextStyle(22, 600, 1.3)
    headline: TextStyle = TextStyle(32, 700, 1.2)


@dataclass(frozen=True, slots=True)
class Motion:
    """Durations in seconds and cubic-bezier easing control points."""

    fast: float = 0.12
    normal: float = 0.20
    slow: float = 0.32
    ease_out: tuple[float, float, float, float] = (0.0, 0.0, 0.2, 1.0)
    ease_in_out: tuple[float, float, float, float] = (0.4, 0.0, 0.2, 1.0)


@dataclass(frozen=True, slots=True)
class Shadow:
    """A soft drop shadow: vertical offset and blur in px, color as 0xAARRGGBB."""

    dy: float
    blur: float
    color: int


@dataclass(frozen=True, slots=True)
class Shadows:
    """Elevation levels. Colors differ per appearance, so each theme sets its own."""

    sm: Shadow
    md: Shadow
    lg: Shadow


@dataclass(frozen=True, slots=True)
class Theme:
    """A complete, immutable set of design tokens."""

    name: str
    colors: Palette
    shadows: Shadows
    spacing: Spacing = Spacing()
    radius: Radius = Radius()
    sizes: Sizes = Sizes()
    typography: Typography = Typography()
    motion: Motion = Motion()


LIGHT_THEME = Theme(
    name="light",
    colors=LIGHT,
    shadows=Shadows(
        sm=Shadow(1, 2, 0x14000000),
        md=Shadow(4, 12, 0x1A000000),
        lg=Shadow(12, 32, 0x24000000),
    ),
)

DARK_THEME = Theme(
    name="dark",
    colors=DARK,
    shadows=Shadows(
        sm=Shadow(1, 2, 0x66000000),
        md=Shadow(4, 12, 0x80000000),
        lg=Shadow(12, 32, 0x99000000),
    ),
)

_current: Theme = LIGHT_THEME
_listeners: list[Callable[[Theme], None]] = []


def current_theme() -> Theme:
    """Return the active theme. Read it at use time; don't keep it for long."""
    return _current


def set_theme(theme: Theme) -> None:
    """Make `theme` active and notify listeners so widgets rebuild caches and repaint."""
    global _current
    if theme is _current:
        return
    _current = theme
    for listener in _listeners:
        listener(theme)


def on_theme_change(listener: Callable[[Theme], None]) -> Callable[[], None]:
    """Call `listener(theme)` after every theme change. Returns an unsubscribe function."""
    _listeners.append(listener)
    return lambda: _listeners.remove(listener) if listener in _listeners else None
