"""Compatibility exports for the package-wide deterministic design rules."""

from ..design_rules import (
    ColumnGridMetrics,
    INV_PHI,
    INV_PHI_COMPLEMENT,
    PHI,
    LayoutRules,
    golden_rect,
    golden_split,
    inner_radius,
    modular_scale,
    nested_radius,
    nested_radius_for_insets,
    snap_to_grid,
)

__all__ = [
    "PHI",
    "INV_PHI",
    "INV_PHI_COMPLEMENT",
    "LayoutRules",
    "ColumnGridMetrics",
    "snap_to_grid",
    "golden_split",
    "golden_rect",
    "inner_radius",
    "modular_scale",
    "nested_radius",
    "nested_radius_for_insets",
]