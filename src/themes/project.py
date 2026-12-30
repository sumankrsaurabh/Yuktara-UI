"""Project-wide design settings. Edit these values and restart the app.

Colors use 0xAARRGGBB. Typography pairs are (size, line height).
The built-in named palettes and explicit component overrides remain available.
"""
from dataclasses import dataclass
from types import MappingProxyType

from core.units import require_dp, require_sp


@dataclass(frozen=True, slots=True)
class ProjectColors:
    primary: int
    on_primary: int
    primary_soft: int
    secondary: int
    tertiary: int


LIGHT_COLORS = ProjectColors(
    primary=0xFF075FCB, on_primary=0xFFFFFFFF, primary_soft=0xFFE7F1FF,
    secondary=0xFF074FA9, tertiary=0xFF093E84,
)
DARK_COLORS = ProjectColors(
    primary=0xFF88BEFF, on_primary=0xFF061C38, primary_soft=0xFF173659,
    secondary=0xFFA4CEFF, tertiary=0xFFC1DEFF,
)

FONT_FAMILY = "Inter"
TYPOGRAPHY = MappingProxyType({
    "display": ("48sp", "56sp"),
    "h1": ("36sp", "44sp"),
    "h2": ("28sp", "36sp"),
    "h3": ("22sp", "30sp"),
    "h4": ("18sp", "26sp"),
    "body-lg": ("18sp", "28sp"),
    "body": ("16sp", "24sp"),
    "body-sm": ("14sp", "20sp"),
    "caption": ("12sp", "16sp"),
    "overline": ("12sp", "16sp"),
})

SHAPES = MappingProxyType({
    "xs": "8dp",
    "sm": "16dp",
    "md": "20dp",
    "lg": "24dp",
    "lg_plus": "28dp",
    "xl": "36dp",
    "xl_plus": "40dp",
    "xxl": "48dp",
    "full": "9999dp",
})

# Resolve units once so layout and painting share the same metrics.
TYPE_ROLES = MappingProxyType({
    role: (require_sp(size, role), require_sp(height, role))
    for role, (size, height) in TYPOGRAPHY.items()
})
RADII = MappingProxyType({key: require_dp(value, key) for key, value in SHAPES.items()})
