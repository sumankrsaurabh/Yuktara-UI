"""Yuktara Clarity design tokens: an original, restrained native design language."""
from __future__ import annotations

from dataclasses import dataclass, replace
from math import isfinite
from typing import Any

from core.design_rules import LayoutRules
from core.units import SpValue, require_sp, sp
from themes import _generated_design_tokens as tokens
from themes.colors import DARK as BRAND_DARK, LIGHT as BRAND_LIGHT, with_alpha
from .typography import FontConfig

MAX_THEME_NAME_LENGTH = 128

_DEFAULT_FONT = FontConfig()
_DEFAULT_RULES = LayoutRules()

_COLOR_FIELDS = frozenset({
    "background",
    "surface",
    "surface_variant",
    "foreground",
    "muted",
    "selection",
    "border",
    "primary",
    "primary_soft",
    "on_primary",
    "success",
    "success_soft",
    "on_success",
    "warning",
    "warning_text",
    "warning_soft",
    "on_warning",
    "danger",
    "danger_soft",
    "on_danger",
    "info",
    "info_soft",
    "on_info",
    "disabled_surface",
    "disabled_text",
    "focus",
    "secondary",
    "on_secondary",
    "secondary_soft",
    "tertiary",
    "on_tertiary",
    "tertiary_soft",
    "on_background",
    "on_surface",
    "surface_container_lowest",
    "surface_container_low",
    "surface_container",
    "surface_container_high",
    "surface_container_highest",
    "glass_surface",
    "glass_border",
    "outline",
    "outline_variant",
    "inverse_surface",
    "inverse_on_surface",
    "scrim",
})

_NON_NEGATIVE_FIELDS = frozenset({
    "radius_extra_small", "radius_small", "radius_medium",
    "radius_large", "radius_extra_large", "radius_2xl", "radius_pill",
    "space_1", "space_2", "space_3", "space_4", "space_5",
    "space_6", "space_7", "space_8", "space_9",
    "elevation_0", "elevation_1", "elevation_2", "elevation_3", "elevation_4",
})

_POSITIVE_FIELDS = frozenset({
    "control_height_small", "control_height_medium", "control_height_large",
    "icon_button_size_small", "icon_button_size_medium", "icon_button_size_large",
    "minimum_touch_target", "type_display_line_height", "type_h1_line_height",
    "type_h2_line_height", "type_h3_line_height", "type_h4_line_height",
    "type_body_large_line_height", "type_body_line_height",
    "type_body_small_line_height", "type_caption_line_height",
    "type_display_large", "type_display_medium",
    "type_headline_large", "type_headline_medium",
    "type_title_large", "type_title_medium",
    "type_body_large", "type_body_medium", "type_body_small",
    "type_label_large", "type_label_medium", "type_label_small",
})


@dataclass(frozen=True, slots=True)
class NativeTheme:
    """Immutable semantic tokens shared by every native component.

    The visual direction favors quiet neutral surfaces, crisp indigo actions
    and generous geometry. Colors are ARGB integers.
    Source Sans 3 is the sole typeface family; FontConfig controls its style.
    """
    name: str = "yuktara-indigo-light"

    # Semantic color roles — light appearance
    background: int = tokens.TOKEN_COLOR_LIGHT_BACKGROUND
    surface: int = tokens.TOKEN_COLOR_LIGHT_SURFACE
    surface_variant: int = tokens.TOKEN_COLOR_LIGHT_SURFACE_VARIANT
    foreground: int = tokens.TOKEN_COLOR_LIGHT_FOREGROUND
    muted: int = tokens.TOKEN_COLOR_LIGHT_MUTED
    selection: int = with_alpha(BRAND_LIGHT.accent, 0.20)
    border: int = tokens.TOKEN_COLOR_LIGHT_BORDER
    primary: int = BRAND_LIGHT.accent
    primary_soft: int = BRAND_LIGHT.accent_soft
    on_primary: int = BRAND_LIGHT.text_on_accent
    success: int = tokens.TOKEN_COLOR_LIGHT_SUCCESS
    success_soft: int = tokens.TOKEN_COLOR_LIGHT_SUCCESS_SOFT
    on_success: int = tokens.TOKEN_COLOR_LIGHT_ON_SUCCESS
    warning: int = tokens.TOKEN_COLOR_LIGHT_WARNING
    warning_text: int = tokens.TOKEN_COLOR_LIGHT_WARNING_TEXT
    warning_soft: int = tokens.TOKEN_COLOR_LIGHT_WARNING_SOFT
    on_warning: int = tokens.TOKEN_COLOR_LIGHT_ON_WARNING
    danger: int = tokens.TOKEN_COLOR_LIGHT_DANGER
    danger_soft: int = tokens.TOKEN_COLOR_LIGHT_DANGER_SOFT
    on_danger: int = tokens.TOKEN_COLOR_LIGHT_ON_DANGER
    info: int = tokens.TOKEN_COLOR_LIGHT_INFO
    info_soft: int = tokens.TOKEN_COLOR_LIGHT_INFO_SOFT
    on_info: int = tokens.TOKEN_COLOR_LIGHT_ON_INFO
    disabled_surface: int = tokens.TOKEN_COLOR_LIGHT_DISABLED_SURFACE
    disabled_text: int = tokens.TOKEN_COLOR_LIGHT_DISABLED_TEXT
    focus: int = BRAND_LIGHT.focus_ring

    # Extended semantic roles; names remain stable for API compatibility.
    secondary: int = BRAND_LIGHT.accent_hover
    on_secondary: int = tokens.TOKEN_COLOR_LIGHT_ON_SECONDARY
    secondary_soft: int = BRAND_LIGHT.accent_soft
    tertiary: int = BRAND_LIGHT.accent_pressed
    on_tertiary: int = tokens.TOKEN_COLOR_LIGHT_ON_TERTIARY
    tertiary_soft: int = BRAND_LIGHT.accent_soft
    on_background: int = tokens.TOKEN_COLOR_LIGHT_FOREGROUND
    on_surface: int = tokens.TOKEN_COLOR_LIGHT_FOREGROUND
    surface_container_lowest: int = tokens.TOKEN_COLOR_LIGHT_SURFACE_CONTAINER_LOWEST
    surface_container_low: int = tokens.TOKEN_COLOR_LIGHT_SURFACE_CONTAINER_LOW
    surface_container: int = tokens.TOKEN_COLOR_LIGHT_SURFACE_CONTAINER
    surface_container_high: int = tokens.TOKEN_COLOR_LIGHT_SURFACE_CONTAINER_HIGH
    surface_container_highest: int = tokens.TOKEN_COLOR_LIGHT_SURFACE_CONTAINER_HIGHEST
    glass_surface: int = tokens.TOKEN_COLOR_LIGHT_GLASS_SURFACE
    glass_border: int = tokens.TOKEN_COLOR_LIGHT_GLASS_BORDER
    outline: int = tokens.TOKEN_COLOR_LIGHT_OUTLINE
    outline_variant: int = tokens.TOKEN_COLOR_LIGHT_OUTLINE_VARIANT
    inverse_surface: int = tokens.TOKEN_COLOR_LIGHT_INVERSE_SURFACE
    inverse_on_surface: int = tokens.TOKEN_COLOR_LIGHT_INVERSE_ON_SURFACE
    scrim: int = tokens.TOKEN_COLOR_LIGHT_SCRIM

    # Soft rounded-rectangle scale; pills remain for capsule controls.
    radius_extra_small: float = tokens.TOKEN_SHAPE_XS
    radius_small: float = tokens.TOKEN_SHAPE_SM
    radius_medium: float = tokens.TOKEN_SHAPE_MD
    radius_large: float = tokens.TOKEN_SHAPE_LG
    radius_extra_large: float = tokens.TOKEN_SHAPE_XL
    radius_2xl: float = tokens.TOKEN_SHAPE_XXL
    radius_pill: float = tokens.TOKEN_SHAPE_FULL

    # 4-point spacing scale
    space_1: float = tokens.TOKEN_SPACING_1
    space_2: float = tokens.TOKEN_SPACING_2
    space_3: float = tokens.TOKEN_SPACING_3
    space_4: float = tokens.TOKEN_SPACING_4
    space_5: float = tokens.TOKEN_SPACING_5
    space_6: float = tokens.TOKEN_SPACING_6
    space_7: float = tokens.TOKEN_SPACING_7
    space_8: float = tokens.TOKEN_SPACING_8
    space_9: float = tokens.TOKEN_SPACING_9

    # Shared control metrics
    control_height_small: float = tokens.TOKEN_CONTROL_HEIGHT_SM
    control_height_medium: float = tokens.TOKEN_CONTROL_HEIGHT_MD
    control_height_large: float = tokens.TOKEN_CONTROL_HEIGHT_LG
    icon_button_size_small: float = tokens.TOKEN_CONTROL_HEIGHT_SM
    icon_button_size_medium: float = tokens.TOKEN_CONTROL_HEIGHT_MD
    icon_button_size_large: float = tokens.TOKEN_CONTROL_HEIGHT_LG
    minimum_touch_target: float = tokens.TOKEN_CONTROL_TARGET_TOUCH

    # Typography roles, in logical pixels. Source Sans 3 is the implicit font.
    type_display_large: float = tokens.TOKEN_TYPOGRAPHY_DISPLAY
    type_display_medium: float = tokens.TOKEN_TYPOGRAPHY_H1
    type_headline_large: float = tokens.TOKEN_TYPOGRAPHY_H1
    type_headline_medium: float = tokens.TOKEN_TYPOGRAPHY_H2
    type_title_large: float = tokens.TOKEN_TYPOGRAPHY_H3
    type_title_medium: float = tokens.TOKEN_TYPOGRAPHY_H4
    type_body_large: float = tokens.TOKEN_TYPOGRAPHY_BODY_LG
    type_body_medium: float = tokens.TOKEN_TYPOGRAPHY_BODY
    type_body_small: float = tokens.TOKEN_TYPOGRAPHY_BODY_SM
    type_label_large: float = tokens.TOKEN_TYPOGRAPHY_BODY_SM
    type_label_medium: float = tokens.TOKEN_TYPOGRAPHY_CAPTION
    type_label_small: float = tokens.TOKEN_TYPOGRAPHY_CAPTION
    type_display_line_height: float = tokens.TOKEN_TYPOGRAPHY_DISPLAY_LINE_HEIGHT
    type_h1_line_height: float = tokens.TOKEN_TYPOGRAPHY_H1_LINE_HEIGHT
    type_h2_line_height: float = tokens.TOKEN_TYPOGRAPHY_H2_LINE_HEIGHT
    type_h3_line_height: float = tokens.TOKEN_TYPOGRAPHY_H3_LINE_HEIGHT
    type_h4_line_height: float = tokens.TOKEN_TYPOGRAPHY_H4_LINE_HEIGHT
    type_body_large_line_height: float = tokens.TOKEN_TYPOGRAPHY_BODY_LG_LINE_HEIGHT
    type_body_line_height: float = tokens.TOKEN_TYPOGRAPHY_BODY_LINE_HEIGHT
    type_body_small_line_height: float = tokens.TOKEN_TYPOGRAPHY_BODY_SM_LINE_HEIGHT
    type_caption_line_height: float = tokens.TOKEN_TYPOGRAPHY_CAPTION_LINE_HEIGHT

    # Semantic elevation levels. Actual shadow compositor remains renderer work.
    elevation_0: float = tokens.TOKEN_ELEVATION_LEVEL_0
    elevation_1: float = tokens.TOKEN_ELEVATION_LEVEL_1
    elevation_2: float = tokens.TOKEN_ELEVATION_LEVEL_2
    elevation_3: float = tokens.TOKEN_ELEVATION_LEVEL_3
    elevation_4: float = tokens.TOKEN_ELEVATION_LEVEL_4

    font: FontConfig = _DEFAULT_FONT
    rules: LayoutRules = _DEFAULT_RULES

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("NativeTheme.name must be a non-empty string")
        if "\x00" in self.name or len(self.name) > MAX_THEME_NAME_LENGTH:
            raise ValueError(
                f"NativeTheme.name must be at most {MAX_THEME_NAME_LENGTH} chars without null bytes"
            )
        if not isinstance(self.font, FontConfig):
            raise TypeError("NativeTheme.font must be a FontConfig instance")
        if not isinstance(self.rules, LayoutRules):
            raise TypeError("NativeTheme.rules must be a LayoutRules instance")
        for field_name in _COLOR_FIELDS:
            value = getattr(self, field_name)
            if type(value) is not int or not 0 <= value <= 0xFFFFFFFF:
                raise ValueError(
                    f"NativeTheme.{field_name} must be a packed 32-bit unsigned ARGB int, got {value!r}"
                )
        for field_name in _NON_NEGATIVE_FIELDS:
            value = getattr(self, field_name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError(f"NativeTheme.{field_name} must be a finite non-negative number")
            number = float(value)
            if not isfinite(number) or number < 0.0:
                raise ValueError(f"NativeTheme.{field_name} must be finite and non-negative")
            object.__setattr__(self, field_name, number)
        for field_name in _POSITIVE_FIELDS:
            value = getattr(self, field_name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError(f"NativeTheme.{field_name} must be a finite positive number")
            number = float(value)
            if not isfinite(number) or number <= 0.0:
                raise ValueError(f"NativeTheme.{field_name} must be finite and positive")
            object.__setattr__(self, field_name, number)

    @property
    def is_dark(self) -> bool:
        return "dark" in self.name.lower()

    @property
    def toast_duration_ms(self) -> int:
        """Canonical passive-feedback duration."""
        return int(tokens.TOKEN_FEEDBACK_TOAST_DURATION)

    @property
    def motion_base_ms(self) -> int:
        """Canonical base motion duration."""
        return int(tokens.TOKEN_MOTION_BASE)

    @property
    def easing_standard(self) -> str:
        """Canonical standard easing curve."""
        return str(tokens.TOKEN_MOTION_EASING_STANDARD)

    @property
    def scheme(self) -> str:
        """Return the semantic color scheme represented by this theme."""
        name = self.name.lower()
        for scheme in (
            "light-high-contrast",
            "dark-high-contrast",
            "light",
            "dark",
        ):
            if scheme in name:
                return scheme
        return "dark" if self.is_dark else "light"

    def text_font(self, size: SpValue | None = None, *, weight: str = "normal") -> FontConfig:
        """Derive a FontConfig preserving registered font paths and fallbacks."""
        target_size = self.font.size if size is None else require_sp(size, "text_font.size")
        if target_size == self.font.size and weight == self.font.weight:
            return self.font
        cache_key = (self.font, target_size, weight)
        cached = _TEXT_FONT_CACHE.get(cache_key)
        if cached is not None:
            return cached
        derived = FontConfig(
            family=self.font.family, fallback_families=self.font.fallback_families,
            size=sp(target_size), weight=weight, italic=self.font.italic,
            font_path=self.font.font_path, font_files=self.font.font_files,
        )
        if len(_TEXT_FONT_CACHE) < 256:
            _TEXT_FONT_CACHE[cache_key] = derived
        return derived

    def with_overrides(self, **changes: Any) -> "NativeTheme":
        """Return a copy of this theme with selected token overrides."""
        return replace(self, **changes)

    @classmethod
    def light(cls) -> "NativeTheme":
        """Return the default high-clarity light palette."""
        return cls()

    @classmethod
    def dark(cls) -> "NativeTheme":
        """Return a purpose-designed dark palette, not an inverted light theme."""
        return cls(
            name="yuktara-indigo-dark",
            background=tokens.TOKEN_COLOR_DARK_BACKGROUND,
            surface=tokens.TOKEN_COLOR_DARK_SURFACE,
            surface_variant=tokens.TOKEN_COLOR_DARK_SURFACE_VARIANT,
            foreground=tokens.TOKEN_COLOR_DARK_FOREGROUND,
            muted=tokens.TOKEN_COLOR_DARK_MUTED,
            selection=with_alpha(BRAND_DARK.accent, 0.25),
            border=tokens.TOKEN_COLOR_DARK_BORDER,
            primary=BRAND_DARK.accent,
            primary_soft=BRAND_DARK.accent_soft,
            on_primary=BRAND_DARK.text_on_accent,
            success=tokens.TOKEN_COLOR_DARK_SUCCESS,
            success_soft=tokens.TOKEN_COLOR_DARK_SUCCESS_SOFT,
            on_success=tokens.TOKEN_COLOR_DARK_ON_SUCCESS,
            warning=tokens.TOKEN_COLOR_DARK_WARNING,
            warning_text=tokens.TOKEN_COLOR_DARK_WARNING_TEXT,
            warning_soft=tokens.TOKEN_COLOR_DARK_WARNING_SOFT,
            on_warning=tokens.TOKEN_COLOR_DARK_ON_WARNING,
            danger=tokens.TOKEN_COLOR_DARK_DANGER,
            danger_soft=tokens.TOKEN_COLOR_DARK_DANGER_SOFT,
            on_danger=tokens.TOKEN_COLOR_DARK_ON_DANGER,
            info=tokens.TOKEN_COLOR_DARK_INFO,
            info_soft=tokens.TOKEN_COLOR_DARK_INFO_SOFT,
            on_info=tokens.TOKEN_COLOR_DARK_ON_INFO,
            disabled_surface=tokens.TOKEN_COLOR_DARK_DISABLED_SURFACE,
            disabled_text=tokens.TOKEN_COLOR_DARK_DISABLED_TEXT,
            focus=BRAND_DARK.focus_ring,
            secondary=BRAND_DARK.accent_hover,
            on_secondary=BRAND_DARK.text_on_accent,
            secondary_soft=BRAND_DARK.accent_soft,
            tertiary=BRAND_DARK.accent_pressed,
            on_tertiary=BRAND_DARK.text_on_accent,
            tertiary_soft=BRAND_DARK.accent_soft,
            on_background=tokens.TOKEN_COLOR_DARK_FOREGROUND,
            on_surface=tokens.TOKEN_COLOR_DARK_FOREGROUND,
            surface_container_lowest=tokens.TOKEN_COLOR_DARK_SURFACE_CONTAINER_LOWEST,
            surface_container_low=tokens.TOKEN_COLOR_DARK_SURFACE_CONTAINER_LOW,
            surface_container=tokens.TOKEN_COLOR_DARK_SURFACE_CONTAINER,
            surface_container_high=tokens.TOKEN_COLOR_DARK_SURFACE_CONTAINER_HIGH,
            surface_container_highest=tokens.TOKEN_COLOR_DARK_SURFACE_CONTAINER_HIGHEST,
            glass_surface=getattr(tokens, "TOKEN_COLOR_DARK_GLASS_SURFACE", 0x681D2636),
            glass_border=getattr(tokens, "TOKEN_COLOR_DARK_GLASS_BORDER", 0x42FFFFFF),
            outline=tokens.TOKEN_COLOR_DARK_OUTLINE,
            outline_variant=tokens.TOKEN_COLOR_DARK_OUTLINE_VARIANT,
            inverse_surface=tokens.TOKEN_COLOR_DARK_INVERSE_SURFACE,
            inverse_on_surface=tokens.TOKEN_COLOR_DARK_INVERSE_ON_SURFACE,
            scrim=tokens.TOKEN_COLOR_DARK_SCRIM,
        )

    @classmethod
    def for_scheme(cls, scheme: str) -> "NativeTheme":
        """Build a native theme from a semantic color scheme."""
        from typing import cast
        from core.colors import ColorTheme

        return ColorTheme.for_scheme(cast(Any, scheme)).to_native_theme()

    @classmethod
    def for_palette(cls, palette: str = "indigo", scheme: str = "light") -> "NativeTheme":
        """Build a native theme from the indigo, teal or blue brand palette."""
        from typing import cast
        from core.colors import ColorTheme

        return ColorTheme.for_palette(cast(Any, palette), cast(Any, scheme)).to_native_theme()

    @classmethod
    def resolve(
        cls,
        appearance: str = "system",
        *,
        system_dark: bool = False,
        high_contrast: bool = False,
    ) -> "NativeTheme":
        """Resolve an appearance preference into a native theme."""
        from core.colors import resolve_scheme

        return cls.for_scheme(
            resolve_scheme(
                appearance,
                system_dark=system_dark,
                high_contrast=high_contrast,
            )
        )

    @classmethod
    def high_contrast(cls) -> "NativeTheme":
        """Return the light high-contrast theme."""
        return cls.for_scheme("light-high-contrast")

    @classmethod
    def system(cls, *, high_contrast: bool = False) -> "NativeTheme":
        """Return the theme matching the current operating-system appearance."""
        return cls.resolve("system", system_dark=detect_system_dark(), high_contrast=high_contrast)

    @classmethod
    def type_role(cls, role: str) -> tuple[float, float]:
        """Return a typography role's size and line-height pair."""
        from core.design_rules import TYPE_ROLES

        try:
            return TYPE_ROLES[role]
        except KeyError:
            raise ValueError(
                f"unknown type role {role!r}; expected one of {sorted(TYPE_ROLES)}"
            ) from None


def detect_system_dark() -> bool:
    """Best-effort OS dark-mode detection with no mandatory external packages."""
    import os
    import subprocess
    import sys

    env_override = os.environ.get("YUKTARA_UI_SYSTEM_DARK")
    if env_override is not None:
        return env_override.strip().lower() in {"1", "true", "yes", "dark"}
    if sys.platform == "win32":
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
            ) as key:
                value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
                return int(value) == 0
        except OSError:
            return False
    if sys.platform == "darwin":
        try:
            out = subprocess.check_output(
                ["defaults", "read", "-g", "AppleInterfaceStyle"],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=1.0,
            )
            return out.strip().lower() == "dark"
        except (OSError, subprocess.SubprocessError):
            return False
    gtk_theme = os.environ.get("GTK_THEME", "")
    if "dark" in gtk_theme.lower():
        return True
    try:
        out = subprocess.check_output(
            ["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=1.0,
        )
        return "prefer-dark" in out.lower()
    except (OSError, subprocess.SubprocessError):
        return False


class SystemThemeObserver:
    """Track OS dark/light appearance changes and notify registered callbacks."""

    def __init__(self, *, detector=detect_system_dark) -> None:
        self._detector = detector
        self._dark = bool(detector())
        self._listeners: list = []

    @property
    def is_dark(self) -> bool:
        return self._dark

    @property
    def theme(self) -> NativeTheme:
        return NativeTheme.dark() if self._dark else NativeTheme.light()

    def subscribe(self, callback):
        if not callable(callback):
            raise TypeError("theme observer callback must be callable")
        self._listeners.append(callback)
        return lambda: self._listeners.remove(callback) if callback in self._listeners else None

    def poll(self) -> bool:
        """Check OS appearance once; return True if it changed."""
        current = bool(self._detector())
        if current == self._dark:
            return False
        self._dark = current
        theme = self.theme
        for listener in tuple(self._listeners):
            listener(theme)
        return True


_TEXT_FONT_CACHE: dict[tuple[FontConfig, float, str], FontConfig] = {}

__all__ = ["NativeTheme", "SystemThemeObserver", "detect_system_dark"]