"""Compatibility exports for the package-wide deterministic design rules."""

from ..design_rules import (
    INV_PHI,
    INV_PHI_COMPLEMENT,
    PHI,
    LayoutRules,
    golden_rect,
    golden_split,
    modular_scale,
    snap_to_grid,
)

__all__ = [
    "PHI",
    "INV_PHI",
    "INV_PHI_COMPLEMENT",
    "LayoutRules",
    "snap_to_grid",
    "golden_split",
    "golden_rect",
    "modular_scale",
]