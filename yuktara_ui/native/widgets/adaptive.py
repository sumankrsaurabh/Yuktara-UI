"""Responsive layout selection based on available viewport width and height."""
from __future__ import annotations

from ..composition_local import LocalTheme

from dataclasses import dataclass, field
from math import isfinite
from typing import Sequence

from ..design_rules import LayoutRules
from ..layout import Alignment, LayoutNode
from ..theme import NativeTheme
from ._base import _node


@dataclass(frozen=True)
class AdaptiveVariant:
    """A layout branch active when viewport >= (min_width, min_height)."""
    min_width: float
    min_height: float
    child: object

    def __post_init__(self):
        for name, val in (("min_width", self.min_width), ("min_height", self.min_height)):
            if isinstance(val, bool) or not isinstance(val, (int, float)) or not isfinite(float(val)) or val < 0:
                raise ValueError(f"AdaptiveVariant {name} must be finite non-negative")
        if self.child is None:
            raise ValueError("AdaptiveVariant child cannot be None")


@dataclass
class AdaptiveLayout:
    """Selects the best matching layout variant for the current viewport bounds."""
    variants: Sequence[AdaptiveVariant]
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("AdaptiveLayout theme must be a NativeTheme instance")
        if isinstance(self.variants, (str, bytes)):
            raise TypeError("AdaptiveLayout variants must be a sequence of AdaptiveVariant")
        normalized = []
        for variant in self.variants:
            if isinstance(variant, AdaptiveVariant):
                normalized.append(variant)
                continue
            try:
                min_width, min_height, child = variant
            except (TypeError, ValueError):
                raise TypeError(
                    "AdaptiveLayout variants must be AdaptiveVariant instances or width/height/child tuples"
                ) from None
            for name, threshold in (("min_width", min_width), ("min_height", min_height)):
                if (
                    isinstance(threshold, bool)
                    or not isinstance(threshold, (int, float))
                    or not isfinite(float(threshold))
                    or threshold < 0
                ):
                    raise ValueError(
                        f"AdaptiveLayout {name} must be finite and non-negative"
                    )
            normalized.append(AdaptiveVariant(min_width, min_height, child))
        if not normalized:
            raise ValueError("AdaptiveLayout requires at least one variant")
        ordered = sorted(normalized, key=lambda v: (v.min_width, v.min_height))
        thresholds = [(v.min_width, v.min_height) for v in ordered]
        if len(thresholds) != len(set(thresholds)):
            raise ValueError("AdaptiveLayout variant thresholds must be unique")
        object.__setattr__(self, "variants", tuple(ordered))

    @classmethod
    def from_rules(
        cls,
        *,
        compact: object,
        medium: object | None = None,
        expanded: object | None = None,
        theme: NativeTheme | None = None,
        key: str | None = None,
    ) -> AdaptiveLayout:
        """Build a canonical 1-, 2-, or 3-tier responsive layout from theme LayoutRules."""
        resolved_theme = theme or NativeTheme()
        r = getattr(resolved_theme, "rules", LayoutRules())
        variants = [AdaptiveVariant(0.0, 0.0, compact)]
        if medium is not None:
            variants.append(AdaptiveVariant(r.compact_max_width, 0.0, medium))
        if expanded is not None:
            variants.append(AdaptiveVariant(r.expanded_min_width, r.expanded_min_height, expanded))
        return cls(variants=variants, theme=resolved_theme, key=key)

    def select(self, width: float, height: float) -> AdaptiveVariant:
        for name, value in (("width", width), ("height", height)):
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError(f"AdaptiveLayout {name} must be a finite non-negative number")
            if not isfinite(float(value)) or value < 0:
                raise ValueError(f"AdaptiveLayout {name} must be a finite non-negative number")
        chosen = self.variants[0]
        for variant in self.variants:
            if width >= variant.min_width and height >= variant.min_height:
                chosen = variant
        return chosen

    def build(self) -> LayoutNode:
        variants = tuple(
            (variant.min_width, variant.min_height, _node(variant.child))
            for variant in self.variants
        )
        return LayoutNode(
            "adaptive",
            adaptive_variants=variants,
            key=self.key,
            accessibility_role="group",
            align=Alignment.STRETCH,
        )


@dataclass(frozen=True)
class ResponsiveVariant:
    """Legacy width-only responsive branch."""

    min_width: float
    child: LayoutNode

    def __post_init__(self):
        if (
            isinstance(self.min_width, bool)
            or not isinstance(self.min_width, (int, float))
            or not isfinite(float(self.min_width))
            or self.min_width < 0
        ):
            raise ValueError("ResponsiveVariant min_width must be finite and non-negative")
        if not isinstance(self.child, LayoutNode):
            raise TypeError("ResponsiveVariant child must be a LayoutNode")


@dataclass
class Responsive:
    """Compatibility wrapper for width-based responsive layout variants."""

    variants: Sequence[ResponsiveVariant | tuple[float, LayoutNode]]
    key: str | None = None

    def __post_init__(self):
        if isinstance(self.variants, (str, bytes)):
            raise TypeError("Responsive variants must be a sequence of width/child pairs")
        normalized = []
        for variant in self.variants:
            if isinstance(variant, ResponsiveVariant):
                normalized.append(variant)
            else:
                try:
                    minimum_width, child = variant
                except (TypeError, ValueError):
                    raise TypeError(
                        "Responsive variants must be ResponsiveVariant instances or width/child pairs"
                    ) from None
                normalized.append(ResponsiveVariant(minimum_width, child))
        if not normalized:
            raise ValueError("Responsive requires at least one variant")
        previous_width = -1.0
        for variant in normalized:
            if variant.min_width <= previous_width:
                raise ValueError("Responsive variants must have strictly increasing minimum widths")
            previous_width = variant.min_width
        self.variants = tuple(normalized)

    def build(self) -> LayoutNode:
        return LayoutNode(
            "responsive",
            responsive_variants=tuple(
                (variant.min_width, variant.child) for variant in self.variants
            ),
            key=self.key,
            align=Alignment.STRETCH,
        )