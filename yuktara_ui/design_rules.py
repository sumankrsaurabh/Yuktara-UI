"""Deterministic UI design rules: 4pt spatial grid, golden-ratio proportions,
modular scales, ergonomic hit targets, and responsive layout invariants."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

PHI: float = 1.618033988749895
INV_PHI: float = 1.0 / PHI                 # ~0.6180 (major section)
INV_PHI_COMPLEMENT: float = 1.0 - INV_PHI  # ~0.3820 (minor section)


def snap_to_grid(value: float, unit: float = 4.0) -> float:
    """Round a positive dimension onto the nearest spatial grid increment."""
    if not isfinite(value) or value <= 0.0:
        return 0.0
    return round(value / unit) * unit


def golden_split(total: float, *, grid_unit: float = 4.0) -> tuple[float, float]:
    """Divide ``total`` into (major ~61.8%, minor ~38.2%) snapped to the grid."""
    if not isfinite(total) or total <= 0.0:
        return (0.0, 0.0)
    major = snap_to_grid(total * INV_PHI, grid_unit)
    minor = max(0.0, total - major)
    return (major, minor)


def golden_rect(
    short_side: float, *, landscape: bool = True, grid_unit: float = 4.0
) -> tuple[float, float]:
    """Compute a golden-ratio (width, height) pair from the shorter edge."""
    long_side = snap_to_grid(short_side * PHI, grid_unit)
    short_snapped = snap_to_grid(short_side, grid_unit)
    return (long_side, short_snapped) if landscape else (short_snapped, long_side)


def modular_scale(base: float, step: int, ratio: float = 1.25) -> float:
    """Compute a typographic or spacing step using a harmonic ratio (Major Third 1.25)."""
    return round(base * (ratio ** step), 1)


@dataclass(frozen=True)
class LayoutRules:
    """Single source of truth for spacing, sizing, ergonomics, and breakpoints."""
    grid_unit: float = 4.0
    density: str = "regular"  # "compact" | "regular" | "spacious"

    # Ergonomic hit targets & control heights
    min_touch_target: float = 44.0
    min_pointer_target: float = 36.0
    control_height_sm: float = 32.0
    control_height_md: float = 40.0
    control_height_lg: float = 48.0

    # Canonical pane & overlay widths (snapped to 8pt grid)
    rail_width: float = 72.0
    sidebar_width: float = 248.0
    inspector_width: float = 280.0
    list_pane_width: float = 320.0
    popover_width: float = 264.0
    context_menu_width: float = 224.0
    calendar_width: float = 280.0
    dialog_width_sm: float = 360.0
    dialog_width_md: float = 448.0
    dialog_width_lg: float = 584.0  # ~360 * PHI

    # AppBar heights
    appbar_height_compact: float = 56.0
    appbar_height_regular: float = 64.0
    appbar_height_prominent: float = 88.0

    # Typography measure (readable prose line length in px at 14-16px body)
    min_prose_width: float = 320.0
    optimal_prose_width: float = 608.0
    max_prose_width: float = 720.0

    # Window breakpoints
    compact_max_width: float = 600.0
    medium_max_width: float = 1024.0
    expanded_min_width: float = 1280.0
    expanded_min_height: float = 680.0

    def __post_init__(self):
        if self.density not in {"compact", "regular", "spacious"}:
            raise ValueError("LayoutRules density must be compact, regular, or spacious")
        if self.grid_unit <= 0:
            raise ValueError("LayoutRules grid_unit must be positive")

    @property
    def density_factor(self) -> float:
        return {"compact": 0.85, "regular": 1.0, "spacious": 1.15}[self.density]

    def space(self, units: float) -> float:
        """Return ``units * grid_unit`` scaled by active UI density."""
        if units <= 0:
            return 0.0
        return max(self.grid_unit, snap_to_grid(units * self.grid_unit * self.density_factor, self.grid_unit))

    def control_height(self, size: str = "medium") -> float:
        raw = {
            "small": self.control_height_sm,
            "medium": self.control_height_md,
            "large": self.control_height_lg,
        }.get(size, self.control_height_md)
        return snap_to_grid(raw * self.density_factor, self.grid_unit)

    def split_panes(self, container_width: float) -> tuple[float, float]:
        """Return (primary_pane, secondary_pane) widths honoring minimum pane bounds."""
        major, minor = golden_split(container_width, grid_unit=self.grid_unit)
        if minor < self.sidebar_width:
            minor = min(self.sidebar_width, container_width * 0.4)
            major = max(0.0, container_width - minor)
        return major, minor