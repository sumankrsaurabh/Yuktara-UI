"""Semantic color roles, appearance schemes, state layers, and WCAG contrast tools."""
from __future__ import annotations

from dataclasses import dataclass, fields, replace
from functools import lru_cache
import json
from math import isfinite
from typing import Literal, cast

from themes import _generated_design_tokens as tokens
from themes.colors import DARK as _INDIGO_DARK, LIGHT as _INDIGO_LIGHT, with_alpha
from themes.project import DARK_COLORS, LIGHT_COLORS
from themes.colorspace import OKLCH, oklch_scale

ColorScheme = Literal["light", "dark", "light-high-contrast", "dark-high-contrast"]
BrandPalette = Literal["project", "indigo", "teal", "blue"]
Appearance = Literal["light", "dark", "system"]
InteractionState = Literal["hover", "focus", "pressed", "dragged"]
Intent = Literal["primary", "secondary", "tertiary", "success", "warning", "danger", "info"]

STATE_LAYER_OPACITY: dict[str, float] = {
    "hover": 0.08,
    "focus": 0.10,
    "pressed": 0.12,
    "dragged": 0.16,
}
CONTRAST_TEXT = 4.5
CONTRAST_LARGE_UI = 3.0
MAX_THEME_JSON_BYTES = 64 * 1024
MAX_TONAL_STEPS = 256


def _clamp01(value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError("value must be a finite number")
    return max(0.0, min(1.0, float(value)))


def _color_from_argb(raw: int) -> Color:
    if type(raw) is not int or not 0 <= raw <= 0xFFFFFFFF:
        raise ValueError(f"ARGB color must be a 32-bit unsigned int, got {raw!r}")
    return Color((raw >> 16) & 255, (raw >> 8) & 255, raw & 255, (raw >> 24) & 255)


@dataclass(frozen=True)
class Color:
    """An sRGB color with 8-bit channels; hexadecimal alpha is trailing (#RRGGBBAA)."""

    r: int
    g: int
    b: int
    a: int = 255

    def __post_init__(self) -> None:
        for name in ("r", "g", "b", "a"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 255:
                raise ValueError(f"color channel {name} must be an int in 0..255, got {value!r}")

    @classmethod
    def from_hex(cls, value: str) -> Color:
        if not isinstance(value, str):
            raise TypeError("hex color must be a string")
        if "\x00" in value or len(value) > 32:
            raise ValueError(f"invalid hex color {value!r}")
        text = value.strip().lstrip("#")
        if len(text) not in (6, 8) or not all(ch in "0123456789abcdefABCDEF" for ch in text):
            raise ValueError(f"expected #RRGGBB or #RRGGBBAA, got {value!r}")
        parts = [int(text[i : i + 2], 16) for i in range(0, len(text), 2)]
        return cls(*parts)

    def to_hex(self) -> str:
        base = f"#{self.r:02X}{self.g:02X}{self.b:02X}"
        return base if self.a == 255 else f"{base}{self.a:02X}"

    def to_argb(self) -> int:
        return (self.a << 24) | (self.r << 16) | (self.g << 8) | self.b

    @property
    def opacity(self) -> float:
        return self.a / 255.0

    def with_alpha(self, alpha: float) -> Color:
        return replace(self, a=round(_clamp01(alpha) * 255))

    def over(self, backdrop: Color) -> Color:
        if not isinstance(backdrop, Color):
            raise TypeError("backdrop must be a Color")
        fa, ba = self.opacity, backdrop.opacity
        out_a = fa + ba * (1.0 - fa)
        if out_a <= 0.0:
            return Color(0, 0, 0, 0)

        def mix(foreground: int, background: int) -> int:
            return round((foreground * fa + background * ba * (1.0 - fa)) / out_a)

        return Color(
            mix(self.r, backdrop.r),
            mix(self.g, backdrop.g),
            mix(self.b, backdrop.b),
            round(out_a * 255),
        )

    def mix(self, other: Color, amount: float) -> Color:
        """Interpolate perceptually in OKLCH (shortest hue arc), preserving alpha."""
        if not isinstance(other, Color):
            raise TypeError("other must be a Color")
        amount = _clamp01(amount)
        left = OKLCH.from_srgb(self.r, self.g, self.b, self.a)
        right = OKLCH.from_srgb(other.r, other.g, other.b, other.a)
        # Hue is undefined for near-neutral colors; borrow the chromatic endpoint.
        h1 = right.hue if left.chroma < 1e-5 else left.hue
        h2 = left.hue if right.chroma < 1e-5 else right.hue
        delta = (h2 - h1 + 180.0) % 360.0 - 180.0
        mixed = OKLCH(
            left.lightness + (right.lightness - left.lightness) * amount,
            left.chroma + (right.chroma - left.chroma) * amount,
            (h1 + delta * amount) % 360.0,
            left.alpha + (right.alpha - left.alpha) * amount,
        )
        return Color(*mixed.to_srgb())

    @property
    def luminance(self) -> float:
        def linear(channel: int) -> float:
            value = channel / 255.0
            return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

        return (
            0.2126 * linear(self.r)
            + 0.7152 * linear(self.g)
            + 0.0722 * linear(self.b)
        )


def tonal_palette(
    seed: Color,
    lightness: tuple[float, ...] = (0.98, 0.95, 0.90, 0.82, 0.72, 0.62, 0.52, 0.42, 0.32, 0.22, 0.12),
) -> tuple[Color, ...]:
    """Generate a perceptually ordered tone ramp from one seed color in OKLCH.

    The seed's chroma and hue are held constant; each requested L value is
    gamut-mapped to sRGB by reducing chroma only when required.
    """
    if not isinstance(seed, Color):
        raise TypeError("seed must be a Color")
    if not isinstance(lightness, tuple) or not lightness:
        raise TypeError("lightness must be a non-empty tuple")
    if len(lightness) > MAX_TONAL_STEPS:
        raise ValueError(f"lightness tuple exceeds maximum length of {MAX_TONAL_STEPS}")
    if any(
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not isfinite(value)
        or not 0.0 <= value <= 1.0
        for value in lightness
    ):
        raise ValueError("tone lightness values must be finite numbers in 0..1")
    if tuple(sorted(lightness, reverse=True)) != lightness:
        raise ValueError("tone lightness values must be in descending order")
    source = OKLCH.from_srgb(seed.r, seed.g, seed.b, seed.a)
    return tuple(
        Color(*OKLCH(float(tone), source.chroma, source.hue, source.alpha).to_srgb())
        for tone in lightness
    )


def contrast_ratio(foreground: Color, background: Color) -> float:
    if not isinstance(foreground, Color) or not isinstance(background, Color):
        raise TypeError("foreground and background must be Color instances")
    bg = replace(background, a=255)
    fg = foreground.over(bg) if foreground.a < 255 else foreground
    high, low = sorted((fg.luminance, bg.luminance), reverse=True)
    return (high + 0.05) / (low + 0.05)


@dataclass(frozen=True)
class IntentColors:
    fill: Color
    on_fill: Color
    soft: Color
    text: Color


@dataclass(frozen=True)
class ThemeColors:
    background: Color
    surface: Color
    surface_variant: Color
    foreground: Color
    muted: Color
    selection: Color
    border: Color
    primary: Color
    on_primary: Color
    primary_soft: Color
    success: Color
    on_success: Color
    success_soft: Color
    warning: Color
    warning_text: Color
    on_warning: Color
    warning_soft: Color
    danger: Color
    on_danger: Color
    danger_soft: Color
    info: Color
    on_info: Color
    info_soft: Color
    disabled_surface: Color
    disabled_text: Color
    focus: Color
    secondary: Color
    on_secondary: Color
    secondary_soft: Color
    tertiary: Color
    on_tertiary: Color
    tertiary_soft: Color
    surface_container_lowest: Color
    surface_container_low: Color
    surface_container: Color
    surface_container_high: Color
    surface_container_highest: Color
    outline: Color
    outline_variant: Color
    inverse_surface: Color
    inverse_on_surface: Color
    scrim: Color
    glass_surface: Color
    glass_border: Color

    def intent(self, name: str) -> IntentColors:
        table = {
            "primary": (self.primary, self.on_primary, self.primary_soft, self.primary),
            "secondary": (self.secondary, self.on_secondary, self.secondary_soft, self.secondary),
            "tertiary": (self.tertiary, self.on_tertiary, self.tertiary_soft, self.tertiary),
            "success": (self.success, self.on_success, self.success_soft, self.success),
            "warning": (self.warning, self.on_warning, self.warning_soft, self.warning_text),
            "danger": (self.danger, self.on_danger, self.danger_soft, self.danger),
            "info": (self.info, self.on_info, self.info_soft, self.info),
        }
        try:
            return IntentColors(*table[name])
        except KeyError:
            raise ValueError(f"unknown intent {name!r}; expected one of {sorted(table)}") from None

    def surface_for_elevation(self, level: int) -> Color:
        levels = (
            self.background,
            self.surface_container_low,
            self.surface_container,
            self.surface_container_high,
            self.surface_container_highest,
        )
        if isinstance(level, bool) or not isinstance(level, int) or not 0 <= level < len(levels):
            raise ValueError("elevation level must be an int from 0 to 4")
        return levels[level]

    def disabled(self) -> tuple[Color, Color]:
        return self.disabled_surface, self.disabled_text

    def input_outline(self, state: str = "default") -> Color:
        if state == "default":
            return self.outline
        if state == "hover":
            return self.outline.mix(self.foreground, 0.5)
        if state == "focus":
            return self.focus
        if state == "error":
            return self.danger
        if state == "disabled":
            return self.outline_variant
        raise ValueError("state must be default, hover, focus, error, or disabled")


_THEME_COLOR_ROLES = frozenset(item.name for item in fields(ThemeColors))


def apply_state_layer(base: Color, content: Color, state: str) -> Color:
    if not isinstance(base, Color) or not isinstance(content, Color):
        raise TypeError("base and content must be Color instances")
    try:
        opacity = STATE_LAYER_OPACITY[state]
    except KeyError:
        raise ValueError(f"state must be one of {sorted(STATE_LAYER_OPACITY)}") from None
    return content.with_alpha(opacity).over(base)


def _load_tokens(mode: str) -> ThemeColors:
    values = {}
    for color_field in fields(ThemeColors):
        name = f"TOKEN_COLOR_{mode.upper()}_{color_field.name.upper()}"
        try:
            raw = getattr(tokens, name)
        except AttributeError:
            raise AttributeError(
                f"missing generated token {name!r}; check the token constants"
            ) from None
        values[color_field.name] = (
            Color.from_hex(raw) if isinstance(raw, str) else _color_from_argb(raw)
        )
    return ThemeColors(**values)


def _overrides(values: dict[str, str]) -> dict[str, Color]:
    return {name: Color.from_hex(value) for name, value in values.items()}


_HIGH_CONTRAST_OVERRIDES = {
    "light": _overrides({
        "background": "#FFFFFF", "surface": "#FFFFFF", "surface_variant": "#F2F2F2",
        "foreground": "#000000", "muted": "#262626", "border": "#000000",
        "outline": "#000000", "outline_variant": "#404040", "primary": "#0033A0",
        "on_primary": "#FFFFFF",
        "info": "#0033A0", "success": "#0B5D36", "warning": "#6B3A00",
        "warning_text": "#5A3000", "danger": "#8F1111", "secondary": "#1F2937",
        "tertiary": "#4C2A9E", "on_tertiary": "#FFFFFF", "on_success": "#FFFFFF",
        "on_warning": "#FFFFFF", "focus": "#0000D6", "disabled_text": "#505050",
        "disabled_surface": "#E6E6E6",
    }),
    "dark": _overrides({
        "background": "#000000", "surface": "#000000", "surface_variant": "#141414",
        "foreground": "#FFFFFF", "muted": "#E6E6E6", "border": "#FFFFFF",
        "outline": "#FFFFFF", "outline_variant": "#BFBFBF", "primary": "#9EC1FF",
        "on_primary": "#142441",
        "info": "#9EC1FF", "success": "#8FE8B7", "warning": "#FFE08A",
        "warning_text": "#FFE08A", "danger": "#FFB3AD", "secondary": "#E6E6E6",
        "tertiary": "#D6C2FF", "on_tertiary": "#271B43", "focus": "#FFD60A",
        "disabled_text": "#B0B0B0", "disabled_surface": "#1F1F1F",
    }),
}


@lru_cache(maxsize=None)
def colors_for_scheme(scheme: ColorScheme) -> ThemeColors:
    return ColorTheme.for_scheme(scheme).colors


def resolve_scheme(
    appearance: str = "system", *, system_dark: bool = False, high_contrast: bool = False
) -> ColorScheme:
    if appearance == "system":
        dark = bool(system_dark)
    elif appearance in ("light", "dark"):
        dark = appearance == "dark"
    else:
        raise ValueError("appearance must be light, dark, or system")
    mode = "dark" if dark else "light"
    return cast(ColorScheme, f"{mode}-high-contrast" if high_contrast else mode)


@dataclass(frozen=True)
class ColorTheme:
    scheme: ColorScheme
    colors: ThemeColors
    palette: BrandPalette = "project"

    def to_dict(self) -> dict[str, object]:
        """Serialize semantic color roles in the versioned Yuktara token format."""
        return {
            "format": "yuktara-color-tokens",
            "version": 1,
            "palette": self.palette,
            "scheme": self.scheme,
            "colors": {
                item.name: getattr(self.colors, item.name).to_hex()
                for item in fields(ThemeColors)
            },
        }

    def to_json(self, *, indent: int = 2) -> str:
        """Export this theme as portable JSON."""
        if isinstance(indent, bool) or not isinstance(indent, int) or indent < 0:
            raise ValueError("indent must be a non-negative integer")
        return json.dumps(self.to_dict(), indent=indent, sort_keys=True)

    @classmethod
    def from_json(cls, source: str | bytes | bytearray) -> ColorTheme:
        """Load a theme JSON document after validating its schema and color roles."""
        if not isinstance(source, (str, bytes, bytearray)):
            raise TypeError("source must be str, bytes, or bytearray")
        if len(source) > MAX_THEME_JSON_BYTES:
            raise ValueError(f"color token JSON exceeds maximum size of {MAX_THEME_JSON_BYTES} bytes")
        try:
            payload = json.loads(source)
        except (TypeError, ValueError) as exc:
            raise ValueError("invalid color token JSON") from exc
        if not isinstance(payload, dict):
            raise ValueError("color token document must be a JSON object")
        if payload.get("format") != "yuktara-color-tokens" or payload.get("version") != 1:
            raise ValueError("unsupported color token format or version")
        scheme = payload.get("scheme")
        palette = payload.get("palette")
        if scheme not in ("light", "dark", "light-high-contrast", "dark-high-contrast"):
            raise ValueError("invalid color token scheme")
        if palette not in ("project", "indigo", "teal", "blue"):
            raise ValueError("invalid color token palette")
        base = cls.for_palette(cast(BrandPalette, palette), cast(ColorScheme, scheme))
        raw_colors = payload.get("colors")
        if not isinstance(raw_colors, dict) or set(raw_colors) != _THEME_COLOR_ROLES:
            raise ValueError("colors must define every known semantic role exactly once")
        try:
            parsed = {
                name: Color.from_hex(value)
                for name, value in raw_colors.items()
            }
        except (TypeError, ValueError) as exc:
            raise ValueError("colors must contain valid hexadecimal color values") from exc
        return cls(base.scheme, ThemeColors(**parsed), base.palette)

    @classmethod
    def for_scheme(cls, scheme: ColorScheme) -> ColorTheme:
        return cls.for_palette("project", scheme)

    @classmethod
    def for_palette(cls, palette: BrandPalette, scheme: ColorScheme = "light") -> ColorTheme:
        """Build a complete light/dark theme using a bundled brand palette."""
        if palette not in ("project", "indigo", "teal", "blue"):
            raise ValueError("palette must be 'project', 'indigo', 'teal' or 'blue'")
        if scheme not in ("light", "dark", "light-high-contrast", "dark-high-contrast"):
            raise ValueError("scheme must be light, dark, light-high-contrast, or dark-high-contrast")
        mode = scheme.split("-")[0]
        base = _load_tokens(mode)
        palette_fields = (
            "primary", "on_primary", "primary_soft", "secondary",
            "on_secondary", "secondary_soft", "tertiary", "on_tertiary",
            "tertiary_soft", "focus", "selection",
        )
        if palette == "project":
            project = DARK_COLORS if mode == "dark" else LIGHT_COLORS
            raw_values = {
                "primary": project.primary, "on_primary": project.on_primary,
                "primary_soft": project.primary_soft, "focus": project.primary,
                "secondary": project.secondary, "on_secondary": project.on_primary,
                "tertiary": project.tertiary, "on_tertiary": project.on_primary,
                "secondary_soft": project.primary_soft, "tertiary_soft": project.primary_soft,
                "selection": with_alpha(project.primary, 0.25 if mode == "dark" else 0.20),
            }
        elif palette == "indigo":
            source = _INDIGO_DARK if mode == "dark" else _INDIGO_LIGHT
            raw_values = {
                "primary": source.accent,
                "on_primary": source.text_on_accent,
                "primary_soft": source.accent_soft,
                "secondary": source.accent_hover,
                "on_secondary": source.text_on_accent,
                "secondary_soft": source.accent_soft,
                "tertiary": source.accent_pressed,
                "on_tertiary": source.text_on_accent,
                "tertiary_soft": source.accent_soft,
                "focus": source.focus_ring,
                "selection": with_alpha(source.accent, 0.25 if mode == "dark" else 0.20),
            }
        else:
            raw_values = {
                field_name: getattr(
                    tokens,
                    f"TOKEN_PALETTES_{palette.upper()}_{mode.upper()}_{field_name.upper()}",
                )
                for field_name in palette_fields
            }
        overrides = {
            field_name: _color_from_argb(raw)
            for field_name, raw in raw_values.items()
        }
        colors = replace(base, **overrides)
        if scheme.endswith("high-contrast"):
            contrast_overrides = _HIGH_CONTRAST_OVERRIDES[mode]
            if palette == "indigo":
                contrast_overrides = {
                    **contrast_overrides,
                    **_overrides({
                        "primary": "#312E81" if mode == "light" else "#C7D2FE",
                        "on_primary": "#FFFFFF" if mode == "light" else "#0E0E13",
                        "primary_soft": "#EEF0FF" if mode == "light" else "#22234A",
                        "secondary": "#3730A3" if mode == "light" else "#A5B4FC",
                        "on_secondary": "#FFFFFF" if mode == "light" else "#0E0E13",
                        "secondary_soft": "#EEF0FF" if mode == "light" else "#22234A",
                        "tertiary": "#1E1B4B" if mode == "light" else "#818CF8",
                        "on_tertiary": "#FFFFFF" if mode == "light" else "#0E0E13",
                        "tertiary_soft": "#EEF0FF" if mode == "light" else "#22234A",
                        "focus": "#312E81" if mode == "light" else "#C7D2FE",
                    }),
                }
            colors = replace(colors, **contrast_overrides)
        return cls(scheme, colors, palette)

    @classmethod
    def resolve(
        cls, appearance: str = "system", *, system_dark: bool = False, high_contrast: bool = False
    ) -> ColorTheme:
        return cls.for_scheme(
            resolve_scheme(appearance, system_dark=system_dark, high_contrast=high_contrast)
        )

    @property
    def is_dark(self) -> bool:
        return self.scheme.startswith("dark")

    @property
    def is_high_contrast(self) -> bool:
        return self.scheme.endswith("high-contrast")

    def elevation_style(self, level: int) -> tuple[Color, float]:
        surface = self.colors.surface_for_elevation(level)
        blur = 0.0 if self.is_dark or self.is_high_contrast else float(
            getattr(tokens, f"TOKEN_ELEVATION_LEVEL_{level}")
        )
        return surface, blur

    def to_native_theme(self):
        from core.theme import NativeTheme

        values = {
            item.name: getattr(self.colors, item.name).to_argb()
            for item in fields(ThemeColors)
            if item.name in NativeTheme.__dataclass_fields__
        }
        values.update(
            on_background=values["foreground"],
            on_surface=values["foreground"],
        )
        palette_name = self.palette.replace("_", "-")
        return NativeTheme(name=f"yuktara-{palette_name}-{self.scheme}", **values)


CONTRAST_PAIRS: tuple[tuple[str, str, float, str], ...] = (
    ("foreground", "background", CONTRAST_TEXT, "body text"),
    ("foreground", "surface", CONTRAST_TEXT, "body text"),
    ("foreground", "surface_variant", CONTRAST_TEXT, "body text"),
    ("foreground", "surface_container_low", CONTRAST_TEXT, "body text"),
    ("foreground", "surface_container", CONTRAST_TEXT, "body text"),
    ("foreground", "surface_container_high", CONTRAST_TEXT, "body text"),
    ("foreground", "surface_container_highest", CONTRAST_TEXT, "body text"),
    ("muted", "background", CONTRAST_TEXT, "secondary text"),
    ("muted", "surface", CONTRAST_TEXT, "secondary text"),
    ("muted", "surface_variant", CONTRAST_TEXT, "secondary text"),
    ("inverse_on_surface", "inverse_surface", CONTRAST_TEXT, "snackbar / tooltip text"),
    ("on_primary", "primary", CONTRAST_TEXT, "primary button label"),
    ("on_secondary", "secondary", CONTRAST_TEXT, "secondary button label"),
    ("on_tertiary", "tertiary", CONTRAST_TEXT, "tertiary button label"),
    ("on_success", "success", CONTRAST_TEXT, "success fill label"),
    ("on_warning", "warning", CONTRAST_TEXT, "warning fill label"),
    ("on_danger", "danger", CONTRAST_TEXT, "danger button label"),
    ("on_info", "info", CONTRAST_TEXT, "info fill label"),
    ("primary", "primary_soft", CONTRAST_TEXT, "text on primary tint"),
    ("secondary", "secondary_soft", CONTRAST_TEXT, "text on secondary tint"),
    ("tertiary", "tertiary_soft", CONTRAST_TEXT, "text on tertiary tint"),
    ("success", "success_soft", CONTRAST_TEXT, "text on success tint"),
    ("warning_text", "warning_soft", CONTRAST_TEXT, "text on warning tint"),
    ("danger", "danger_soft", CONTRAST_TEXT, "text on danger tint"),
    ("info", "info_soft", CONTRAST_TEXT, "text on info tint"),
    ("primary", "surface", CONTRAST_TEXT, "link / accent text"),
    ("success", "surface", CONTRAST_TEXT, "success text"),
    ("warning_text", "surface", CONTRAST_TEXT, "warning text"),
    ("danger", "surface", CONTRAST_TEXT, "error text"),
    ("info", "surface", CONTRAST_TEXT, "info text"),
    ("outline", "surface", CONTRAST_LARGE_UI, "input / control boundary"),
    ("outline", "background", CONTRAST_LARGE_UI, "input / control boundary"),
    ("focus", "surface", CONTRAST_LARGE_UI, "focus ring"),
    ("focus", "background", CONTRAST_LARGE_UI, "focus ring"),
    ("disabled_text", "disabled_surface", CONTRAST_LARGE_UI, "disabled label"),
)


@dataclass(frozen=True)
class ContrastResult:
    foreground: str
    background: str
    ratio: float
    required: float
    purpose: str

    @property
    def passed(self) -> bool:
        return self.ratio >= self.required


def audit_contrast(colors: ThemeColors) -> list[ContrastResult]:
    if not isinstance(colors, ThemeColors):
        raise TypeError("colors must be a ThemeColors instance")
    return [
        ContrastResult(
            fg, bg, contrast_ratio(getattr(colors, fg), getattr(colors, bg)), required, purpose
        )
        for fg, bg, required, purpose in CONTRAST_PAIRS
    ]


def contrast_failures(colors: ThemeColors) -> list[ContrastResult]:
    return [result for result in audit_contrast(colors) if not result.passed]


def fallback_argb(role: str, alpha: float | None = None) -> int:
    """Return a light-palette ARGB color for renderers without a resolved theme."""
    if not isinstance(role, str) or role not in _THEME_COLOR_ROLES:
        raise ValueError(f"{role!r} is not a semantic color role")
    color: Color = getattr(colors_for_scheme("light"), role)
    return color.to_argb() if alpha is None else color.with_alpha(alpha).to_argb()


__all__ = [
    "Appearance",
    "CONTRAST_LARGE_UI",
    "CONTRAST_PAIRS",
    "CONTRAST_TEXT",
    "Color",
    "ColorScheme",
    "ColorTheme",
    "ContrastResult",
    "Intent",
    "IntentColors",
    "InteractionState",
    "OKLCH",
    "STATE_LAYER_OPACITY",
    "ThemeColors",
    "apply_state_layer",
    "audit_contrast",
    "colors_for_scheme",
    "contrast_failures",
    "contrast_ratio",
    "fallback_argb",
    "oklch_scale",
    "resolve_scheme",
    "tonal_palette",
]