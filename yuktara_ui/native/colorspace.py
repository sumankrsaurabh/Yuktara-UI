"""Perceptual OKLCH color utilities for Yuktara's native design system.

OKLCH is the authoring space; sRGB is the interchange/rendering space. Conversion
uses the Björn Ottosson OKLab matrices and chroma reduction for sRGB gamut mapping.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import atan2, cos, degrees, isfinite, pi, sin


def _linear_to_srgb(value: float) -> float:
    return 12.92 * value if value <= 0.0031308 else 1.055 * max(0.0, value) ** (1 / 2.4) - 0.055


def _srgb_to_linear(value: float) -> float:
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def _oklab_to_linear_rgb(L: float, a: float, b: float) -> tuple[float, float, float]:
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b
    l, m, s = l_ ** 3, m_ ** 3, s_ ** 3
    return (
        4.0767416621*l - 3.3077115913*m + 0.2309699292*s,
        -1.2684380046*l + 2.6097574011*m - 0.3413193965*s,
        -0.0041960863*l - 0.7034186147*m + 1.7076147010*s,
    )


def _in_gamut(rgb: tuple[float, float, float]) -> bool:
    return all(-1e-7 <= channel <= 1.0000001 for channel in rgb)


@dataclass(frozen=True, slots=True)
class OKLCH:
    """Perceptual color: L in 0..1, C in 0..0.4, hue in degrees, alpha in 0..1."""
    lightness: float
    chroma: float
    hue: float
    alpha: float = 1.0

    def __post_init__(self) -> None:
        if any(not isfinite(value) for value in (self.lightness, self.chroma, self.hue, self.alpha)):
            raise ValueError("OKLCH components must be finite")
        if not 0.0 <= self.lightness <= 1.0:
            raise ValueError("lightness must be in 0..1")
        if not 0.0 <= self.chroma <= 0.5:
            raise ValueError("chroma must be in 0..0.5")
        if not 0.0 <= self.alpha <= 1.0:
            raise ValueError("alpha must be in 0..1")

    def to_srgb(self, *, gamut_map: bool = True) -> tuple[int, int, int, int]:
        angle = (self.hue % 360.0) * pi / 180.0
        a, b = self.chroma * cos(angle), self.chroma * sin(angle)
        rgb = _oklab_to_linear_rgb(self.lightness, a, b)
        if gamut_map and not _in_gamut(rgb):
            low, high = 0.0, self.chroma
            for _ in range(24):
                mid = (low + high) / 2
                candidate = _oklab_to_linear_rgb(
                    self.lightness, mid * cos(angle), mid * sin(angle)
                )
                if _in_gamut(candidate):
                    low = mid
                else:
                    high = mid
            rgb = _oklab_to_linear_rgb(
                self.lightness, low * cos(angle), low * sin(angle)
            )
        encoded = tuple(max(0.0, min(1.0, _linear_to_srgb(c))) for c in rgb)
        return tuple(round(c * 255) for c in (*encoded, self.alpha))  # type: ignore[return-value]

    def to_hex(self) -> str:
        r, g, b, a = self.to_srgb()
        return f"#{r:02X}{g:02X}{b:02X}" + (f"{a:02X}" if a < 255 else "")

    @classmethod
    def from_srgb(cls, red: int, green: int, blue: int, alpha: int = 255) -> "OKLCH":
        if any(isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= 255
               for v in (red, green, blue, alpha)):
            raise ValueError("sRGB channels must be integer values in 0..255")
        r, g, b = (_srgb_to_linear(v / 255) for v in (red, green, blue))
        l = 0.4122214708*r + 0.5363325363*g + 0.0514459929*b
        m = 0.2119034982*r + 0.6806995451*g + 0.1073969566*b
        s = 0.0883024619*r + 0.2817188376*g + 0.6299787005*b
        l_, m_, s_ = l ** (1/3), m ** (1/3), s ** (1/3)
        L = 0.2104542553*l_ + 0.7936177850*m_ - 0.0040720468*s_
        a = 1.9779984951*l_ - 2.4285922050*m_ + 0.4505937099*s_
        bb = 0.0259040371*l_ + 0.7827717662*m_ - 0.8086757660*s_
        chroma = (a*a + bb*bb) ** 0.5
        hue = (0.0 if chroma < 1e-9 else degrees(atan2(bb, a))) % 360
        return cls(L, chroma, hue, alpha / 255)


def oklch_scale(hue: float, chroma: float, lightness: tuple[float, ...]) -> tuple[str, ...]:
    """Build a perceptually ordered sRGB-safe palette from OKLCH coordinates."""
    if not isfinite(hue) or not isfinite(chroma):
        raise ValueError("hue and chroma must be finite")
    if not 0.0 <= chroma <= 0.5:
        raise ValueError("chroma must be in 0..0.5")
    if any(not isfinite(value) or not 0.0 <= value <= 1.0 for value in lightness):
        raise ValueError("palette lightness values must be finite and in 0..1")
    if tuple(sorted(lightness)) != lightness:
        raise ValueError("palette lightness values must be ascending")
    return tuple(OKLCH(L, chroma, hue).to_hex() for L in lightness)


@dataclass(frozen=True, slots=True)
class TonalPalette:
    """A reusable OKLCH hue/chroma pair that derives tones 0..100 on demand."""

    hue: float
    chroma: float

    def __post_init__(self) -> None:
        if not isfinite(self.hue) or not isfinite(self.chroma):
            raise ValueError("palette hue and chroma must be finite")
        if not 0.0 <= self.chroma <= 0.5:
            raise ValueError("palette chroma must be in 0..0.5")

    def tone(self, tone: int) -> str:
        """Return an sRGB-gamut-mapped hex color for a perceptual tone 0..100."""
        if isinstance(tone, bool) or not isinstance(tone, int) or not 0 <= tone <= 100:
            raise ValueError("tone must be an integer in 0..100")
        return OKLCH(tone / 100.0, self.chroma, self.hue).to_hex()

    def scale(self, tones: tuple[int, ...] = tuple(range(0, 101, 10))) -> dict[int, str]:
        """Generate a tone-keyed palette; input tones must be unique and ascending."""
        if not tones or any(
            isinstance(tone, bool) or not isinstance(tone, int) or not 0 <= tone <= 100
            for tone in tones
        ):
            raise ValueError("tones must be non-empty integers in 0..100")
        if tuple(sorted(set(tones))) != tones:
            raise ValueError("tones must be unique and ascending")
        return {tone: self.tone(tone) for tone in tones}


def generate_tonal_palette(
    hue: float,
    chroma: float,
    tones: tuple[int, ...] = tuple(range(0, 101, 10)),
) -> dict[int, str]:
    """Generate an sRGB-safe OKLCH tonal palette with deterministic tone keys."""
    return TonalPalette(hue, chroma).scale(tones)


__all__ = ["OKLCH", "TonalPalette", "generate_tonal_palette", "oklch_scale"]
