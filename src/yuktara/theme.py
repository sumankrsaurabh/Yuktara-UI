"""Canonical theme, typography, layout rules, and unit APIs."""
from __future__ import annotations

from importlib import import_module
from typing import Any

_LAZY_IMPORTS: dict[str, tuple[str, str]] = {
    "LIGHT_COLORS": ("themes.project", "LIGHT_COLORS"),
    "DARK_COLORS": ("themes.project", "DARK_COLORS"),
    "TYPOGRAPHY": ("themes.project", "TYPOGRAPHY"),
    "SHAPES": ("themes.project", "SHAPES"),
    "FONT_FAMILY": ("themes.project", "FONT_FAMILY"),
    "ProjectColors": ("themes.project", "ProjectColors"),
    "Dp": ("core.units", "Dp"),
    "Duration": ("core.units", "Duration"),
    "FontConfig": ("core.typography", "FontConfig"),
    "LayoutRules": ("core.design_rules", "LayoutRules"),
    "NativeTheme": ("core.theme", "NativeTheme"),
    "Percent": ("core.units", "Percent"),
    "RectangleShape": ("core.shapes", "RectangleShape"),
    "CircleShape": ("core.shapes", "CircleShape"),
    "PillShape": ("core.shapes", "PillShape"),
    "OvalShape": ("core.shapes", "OvalShape"),
    "SquircleShape": ("core.shapes", "SquircleShape"),
    "RoundedCornerShape": ("core.shapes", "RoundedCornerShape"),
    "AbsoluteRoundedCornerShape": ("core.shapes", "AbsoluteRoundedCornerShape"),
    "CutCornerShape": ("core.shapes", "CutCornerShape"),
    "AbsoluteCutCornerShape": ("core.shapes", "AbsoluteCutCornerShape"),
    "GenericShape": ("core.shapes", "GenericShape"),
    "PolygonShape": ("core.shapes", "PolygonShape"),
    "StarShape": ("core.shapes", "StarShape"),
    "Shape": ("core.shapes", "Shape"),
    "Shapes": ("core.shapes", "Shapes"),
    "SystemThemeObserver": ("core.theme", "SystemThemeObserver"),
    "TextUnit": ("core.units", "TextUnit"),
    "detect_system_dark": ("core.theme", "detect_system_dark"),
    "dp": ("core.units", "dp"),
    "duration_seconds": ("core.units", "duration_seconds"),
    "milliseconds": ("core.units", "milliseconds"),
    "percent": ("core.units", "percent"),
    "seconds": ("core.units", "seconds"),
    "sp": ("core.units", "sp"),
}

__all__ = sorted(_LAZY_IMPORTS)


def __getattr__(name: str) -> Any:
    target = _LAZY_IMPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attr_name = target
    value = getattr(import_module(module_name), attr_name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return list(__all__)
