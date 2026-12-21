"""Font configuration, typeface fallback and Unicode glyph-run resolution."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Any

DEFAULT_FONT_FAMILY = "Source Sans 3"
FALLBACK_FONT_FAMILIES: tuple[str, ...] = ()

_SUPPORTED_WEIGHTS = frozenset({"normal", "medium", "semibold", "bold"})


@dataclass(frozen=True, slots=True)
class FontConfig:
    """Font configuration shared by native text components."""

    family: str = DEFAULT_FONT_FAMILY
    fallback_families: tuple[str, ...] = FALLBACK_FONT_FAMILIES
    size: float = 14.0
    weight: str = "normal"
    italic: bool = False
    font_path: str | None = None
    font_files: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not self.family or not isinstance(self.family, str):
            raise TypeError("Font family must be a non-empty string.")
        if isinstance(self.size, bool) or not isinstance(self.size, (int, float)):
            raise TypeError("Font size must be a finite number greater than zero.")
        size = float(self.size)
        if not isfinite(size) or size <= 0.0:
            raise ValueError("Font size must be a finite number greater than zero.")
        object.__setattr__(self, "size", size)
        if self.weight not in _SUPPORTED_WEIGHTS:
            raise ValueError("Unsupported font weight.")
        if not isinstance(self.italic, bool):
            raise TypeError("Font italic flag must be a bool.")
        if isinstance(self.fallback_families, (str, bytes)):
            raise TypeError("fallback_families must be a sequence of font family names.")
        fallbacks = tuple(self.fallback_families)
        if any(not isinstance(family, str) or not family for family in fallbacks):
            raise ValueError("Fallback font families must be non-empty strings.")
        object.__setattr__(self, "fallback_families", fallbacks)
        if self.font_path is not None and (not isinstance(self.font_path, str) or not self.font_path):
            raise ValueError("font_path must be a non-empty path string or None.")
        normalized_files = []
        seen = set()
        for item in self.font_files:
            if not isinstance(item, (tuple, list)) or len(item) != 2:
                raise ValueError("font_files entries must be (family, path) pairs.")
            family, path = item
            if not isinstance(family, str) or not family or not isinstance(path, str) or not path:
                raise ValueError("font_files families and paths must be non-empty strings.")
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


