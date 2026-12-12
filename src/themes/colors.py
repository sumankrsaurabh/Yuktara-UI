"""Color tokens for the theme layer.

Colors are plain 0xAARRGGBB ints, so this layer has no Skia dependency
and the render layer can pass them straight to a Paint.

Widgets use the role names on `Palette`, never raw hex values.
"""

from dataclasses import dataclass

__all__ = ["DARK", "LIGHT", "Palette", "with_alpha"]

_LEGACY_COLOR_API = frozenset({
    "Appearance", "Color", "ColorScheme", "ColorTheme", "CONTRAST_LARGE_UI",
    "CONTRAST_PAIRS", "CONTRAST_TEXT", "ContrastResult", "Intent",
    "IntentColors", "InteractionState", "STATE_LAYER_OPACITY", "ThemeColors",
    "apply_state_layer", "audit_contrast", "colors_for_scheme",
    "contrast_failures", "contrast_ratio", "fallback_argb", "resolve_scheme",
    "tonal_palette", "OKLCH", "oklch_scale",
})


def __getattr__(name: str):
    if name not in _LEGACY_COLOR_API:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from core import colors as legacy_colors

    return getattr(legacy_colors, name)


def with_alpha(color: int, opacity: float) -> int:
    """Return `color` with its alpha channel set to `opacity` (0.0 to 1.0)."""
    alpha = round(max(0.0, min(1.0, opacity)) * 255)
    return (alpha << 24) | (color & 0x00FFFFFF)


@dataclass(frozen=True, slots=True)
class Palette:
    """Semantic color roles for one appearance (light or dark)."""

    # Surfaces
    background: int  # window background
    surface: int  # cards, panels, inputs
    surface_alt: int  # grouped areas, disabled fills, hovered rows
    overlay: int  # scrim behind dialogs and sheets

    # Text
    text: int
    text_secondary: int
    text_disabled: int  # exempt from contrast rules (inactive control)
    text_on_accent: int

    # Lines
    border: int  # decorative dividers and card outlines
    border_strong: int  # outlines of interactive controls (3:1 contrast)
    focus_ring: int

    # Brand accent and its interaction states
    accent: int
    accent_hover: int
    accent_pressed: int
    accent_soft: int  # tinted background for subtle buttons and selections

    # Status
    success: int
    warning: int
    danger: int
    info: int


# Yuktara Indigo accent on Apple-like neutrals.
# Text pairs meet WCAG AA (4.5:1); borders and rings meet 3:1.
LIGHT = Palette(
    background=0xFFF5F5F7,
    surface=0xFFFFFFFF,
    surface_alt=0xFFF0F0F5,
    overlay=0x66000000,
    text=0xFF1D1D1F,
    text_secondary=0xFF636366,
    text_disabled=0xFFAEAEB2,
    text_on_accent=0xFFFFFFFF,
    border=0xFFD2D2D7,
    border_strong=0xFF8E8E93,
    focus_ring=0xFF4F46E5,
    accent=0xFF4F46E5,
    accent_hover=0xFF4338CA,
    accent_pressed=0xFF3730A3,
    accent_soft=0xFFEEF0FF,
    success=0xFF1E7B34,
    warning=0xFFC93400,
    danger=0xFFD70015,
    info=0xFF0066CC,
)

DARK = Palette(
    background=0xFF0E0E13,
    surface=0xFF1A1A21,
    surface_alt=0xFF24242C,
    overlay=0x99000000,
    text=0xFFF5F5F7,
    text_secondary=0xFFA1A1A6,
    text_disabled=0xFF636366,
    text_on_accent=0xFFFFFFFF,
    border=0xFF3A3A42,
    border_strong=0xFF6C6C75,
    focus_ring=0xFF8E91FF,
    accent=0xFF5B5FEF,
    accent_hover=0xFF4F53E0,
    accent_pressed=0xFF4347C7,
    accent_soft=0xFF22234A,
    success=0xFF30D158,
    warning=0xFFFF9F0A,
    danger=0xFFFF453A,
    info=0xFF64D2FF,
)
