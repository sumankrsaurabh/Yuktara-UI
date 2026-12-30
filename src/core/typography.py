"""Font configuration, typeface fallback and Unicode glyph-run resolution."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from themes.project import FONT_FAMILY as DEFAULT_FONT_FAMILY, TYPOGRAPHY
from .units import SpValue, require_sp

FALLBACK_FONT_FAMILIES: tuple[str, ...] = (
    "Source Sans 3",
    "Segoe UI Emoji",
    "Segoe UI Symbol",
    "Noto Color Emoji",
    "Noto Sans Symbols 2",
    "Noto Sans",
    "Noto Sans CJK SC",
    "Noto Sans CJK TC",
    "Noto Sans CJK JP",
    "Noto Sans CJK KR",
    "Apple Symbols",
    "Apple Color Emoji",
    "Arial Unicode MS",
    "DejaVu Sans",
    "Symbola",
)

_SUPPORTED_WEIGHTS = frozenset({"normal", "medium", "semibold", "bold"})
MAX_FONT_NAME_LENGTH = 256
MAX_PATH_LENGTH = 4096
MAX_FALLBACK_FAMILIES = 64


_VALID_FAMILIES: set[str] = set()


def _validate_family(value: object, label: str = "Font family") -> str:
    if type(value) is str and value in _VALID_FAMILIES:
        return value
    if not isinstance(value, str):
        raise TypeError(f"{label} must be a non-empty string.")
    if not value or not value.strip() or "\x00" in value or len(value) > MAX_FONT_NAME_LENGTH:
        raise ValueError(
            f"{label} must be a non-empty string up to {MAX_FONT_NAME_LENGTH} chars without null bytes."
        )
    if len(_VALID_FAMILIES) < 256:
        _VALID_FAMILIES.add(value)
    return value


def _validate_path(value: object, label: str = "Font path") -> str:
    if not isinstance(value, str):
        raise TypeError(f"{label} must be a non-empty path string.")
    if not value or "\x00" in value or len(value) > MAX_PATH_LENGTH:
        raise ValueError(
            f"{label} must be a non-empty path string up to {MAX_PATH_LENGTH} chars without null bytes."
        )
    return value


@dataclass(frozen=True, slots=True, init=False)
class FontConfig:
    """Font configuration shared by native text components."""

    family: str
    fallback_families: tuple[str, ...]
    size: float
    weight: str
    italic: bool
    font_path: str | None
    font_files: tuple[tuple[str, str], ...]

    def __init__(
        self,
        family: str = DEFAULT_FONT_FAMILY,
        fallback_families: tuple[str, ...] = FALLBACK_FONT_FAMILIES,
        size: SpValue = TYPOGRAPHY["body-sm"][0],
        weight: str = "normal",
        italic: bool = False,
        font_path: str | None = None,
        font_files: tuple[tuple[str, str], ...] = (),
    ) -> None:
        object.__setattr__(self, "family", _validate_family(family, "Font family"))
        object.__setattr__(self, "size", require_sp(size, "FontConfig.size"))
        object.__setattr__(self, "weight", weight)
        object.__setattr__(self, "italic", italic)
        object.__setattr__(self, "font_path", font_path)
        if not isinstance(self.weight, str) or self.weight not in _SUPPORTED_WEIGHTS:
            raise ValueError(f"Unsupported font weight {self.weight!r}.")
        if not isinstance(self.italic, bool):
            raise TypeError("Font italic flag must be a bool.")
        if isinstance(fallback_families, (str, bytes)):
            raise TypeError("fallback_families must be a sequence of font family names.")
        fallbacks = tuple(fallback_families)
        if len(fallbacks) > MAX_FALLBACK_FAMILIES:
            raise ValueError(f"fallback_families exceeds maximum length of {MAX_FALLBACK_FAMILIES}.")
        for family in fallbacks:
            _validate_family(family, "Fallback font family")
        object.__setattr__(self, "fallback_families", fallbacks)
        if self.font_path is not None:
            _validate_path(self.font_path, "font_path")
        if isinstance(font_files, (str, bytes)):
            raise TypeError("font_files must be a sequence of (family, path) pairs.")
        normalized_files = []
        seen: set[str] = set()
        for item in font_files:
            if not isinstance(item, (tuple, list)) or len(item) != 2:
                raise ValueError("font_files entries must be (family, path) pairs.")
            family, path = item
            _validate_family(family, "font_files family")
            _validate_path(path, "font_files path")
            if family in seen:
                raise ValueError(f"A font file was configured more than once for {family!r}.")
            seen.add(family)
            normalized_files.append((family, path))
        object.__setattr__(self, "font_files", tuple(normalized_files))

    def path_for_family(self, family: str) -> str | None:
        """Return the explicitly configured font file for a resolved family."""
        if family == self.family and self.font_path:
            return self.font_path
        for configured_family, path in self.font_files:
            if configured_family == family:
                return path
        return None


@dataclass(frozen=True, slots=True)
class FontRun:
    """A contiguous text range rendered with one resolved typeface."""

    text: str
    start: int
    end: int
    family: str
    typeface: Any

    def __post_init__(self) -> None:
        if not isinstance(self.text, str):
            raise TypeError("FontRun.text must be a string.")
        if isinstance(self.start, bool) or not isinstance(self.start, int):
            raise TypeError("FontRun.start must be an int.")
        if isinstance(self.end, bool) or not isinstance(self.end, int):
            raise TypeError("FontRun.end must be an int.")
        if self.start < 0 or self.end < self.start:
            raise ValueError("FontRun must satisfy 0 <= start <= end.")
        _validate_family(self.family, "FontRun.family")


__all__ = [
    "DEFAULT_FONT_FAMILY",
    "FALLBACK_FONT_FAMILIES",
    "FontConfig",
    "FontRun",
]