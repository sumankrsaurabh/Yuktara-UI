"""Deterministic UI design rules: 4px spatial grid, golden-ratio proportions,
modular scales, ergonomic hit targets, and responsive layout invariants.

Values come from ``yuktara_ui/native/design_tokens.json`` (via the generated
constants) wherever a token exists. Layout-only constants that have no token
(pane widths, app bar heights, prose measures) live here and stay on the 4px
grid.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import floor, isfinite

from . import _generated_design_tokens as tokens

PHI: float = 1.618033988749895
INV_PHI: float = 1.0 / PHI                 # ~0.6180 (major section)
INV_PHI_COMPLEMENT: float = 1.0 - INV_PHI  # ~0.3820 (minor section)

# Type roles: name -> (font_size, line_height), straight from the tokens.
TYPE_ROLES: dict[str, tuple[float, float]] = {
    "display": (tokens.TOKEN_TYPOGRAPHY_DISPLAY, tokens.TOKEN_TYPOGRAPHY_DISPLAY_LINE_HEIGHT),
    "h1": (tokens.TOKEN_TYPOGRAPHY_H1, tokens.TOKEN_TYPOGRAPHY_H1_LINE_HEIGHT),
    "h2": (tokens.TOKEN_TYPOGRAPHY_H2, tokens.TOKEN_TYPOGRAPHY_H2_LINE_HEIGHT),
    "h3": (tokens.TOKEN_TYPOGRAPHY_H3, tokens.TOKEN_TYPOGRAPHY_H3_LINE_HEIGHT),
    "h4": (tokens.TOKEN_TYPOGRAPHY_H4, tokens.TOKEN_TYPOGRAPHY_H4_LINE_HEIGHT),
    "body-lg": (tokens.TOKEN_TYPOGRAPHY_BODY_LG, tokens.TOKEN_TYPOGRAPHY_BODY_LG_LINE_HEIGHT),
    "body": (tokens.TOKEN_TYPOGRAPHY_BODY, tokens.TOKEN_TYPOGRAPHY_BODY_LINE_HEIGHT),
    "body-sm": (tokens.TOKEN_TYPOGRAPHY_BODY_SM, tokens.TOKEN_TYPOGRAPHY_BODY_SM_LINE_HEIGHT),
    "caption": (tokens.TOKEN_TYPOGRAPHY_CAPTION, tokens.TOKEN_TYPOGRAPHY_CAPTION_LINE_HEIGHT),
    "overline": (tokens.TOKEN_TYPOGRAPHY_OVERLINE, tokens.TOKEN_TYPOGRAPHY_OVERLINE_LINE_HEIGHT),
}

_DENSITY_FACTORS: dict[str, float] = {
    "compact": 0.75,
    "regular": 1.0,
    "default": 1.0,
    "spacious": 1.25,
    "comfortable": 1.25,
}


def _round_half_up(value: float) -> float:
    """Round halves upward so grid snapping is deterministic (no banker's rounding)."""
    return float(floor(value + 0.5))


def snap_to_grid(value: float, unit: float = 4.0) -> float:
    """Round a positive dimension onto the nearest spatial grid increment."""
    if not isfinite(value) or value <= 0.0 or not isfinite(unit) or unit <= 0.0:
        return 0.0
    return _round_half_up(value / unit) * unit


def golden_split(total: float, *, grid_unit: float = 4.0) -> tuple[float, float]:
    """Divide ``total`` into (major ~61.8%, minor ~38.2%) snapped to the grid."""
    if not isfinite(total) or total <= 0.0:
        return (0.0, 0.0)
    major = snap_to_grid(total * INV_PHI, grid_unit)
    minor = max(0.0, snap_to_grid(total - major, grid_unit))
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


def _check_non_negative(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite non-negative number")
    if not isfinite(float(value)) or value < 0:
        raise ValueError(f"{name} must be a finite non-negative number")
    return float(value)



@dataclass(frozen=True)
class ColumnGridMetrics:
    """Resolved responsive column-grid geometry in logical pixels.

    Column tracks may be fractional because arbitrary viewport widths cannot
    always be divided into equal integer-pixel tracks. Track edges are snapped
    by the renderer at the active device scale, never by rounding each track
    width independently.
    """

    viewport_width: float
    breakpoint: str
    columns: int
    margin: float
    gutter: float
    content_width: float
    column_width: float

    def column_x(self, index: int) -> float:
        """Return the logical x-coordinate of a column's leading edge."""
        if isinstance(index, bool) or not isinstance(index, int):
            raise TypeError("column index must be an integer")
        if not 0 <= index < self.columns:
            raise ValueError("column index is outside the resolved grid")
        return self.margin + index * (self.column_width + self.gutter)

    def span_width(self, span: int) -> float:
        """Return the width of a span, including internal gutters."""
        if isinstance(span, bool) or not isinstance(span, int):
            raise TypeError("column span must be an integer")
        if not 1 <= span <= self.columns:
            raise ValueError("column span must be within the resolved grid")
        return span * self.column_width + (span - 1) * self.gutter

    def span_bounds(self, start: int, span: int) -> tuple[float, float]:
        """Return (x, width) for a zero-based contiguous column span."""
        if isinstance(start, bool) or not isinstance(start, int):
            raise TypeError("column start must be an integer")
        if isinstance(span, bool) or not isinstance(span, int):
            raise TypeError("column span must be an integer")
        if start < 0 or span < 1 or start + span > self.columns:
            raise ValueError("column span is outside the resolved grid")
        return self.column_x(start), self.span_width(span)

def nested_radius(inner_radius: float, inset: float) -> float:
    """Keep nested surface corners concentric: outer radius = inner radius + inset."""
    inner = _check_non_negative(inner_radius, "inner_radius")
    gap = _check_non_negative(inset, "inset")
    return inner + gap


def inner_radius(outer_radius: float, inset: float, *, minimum: float = 0.0) -> float:
    """Derive a concentric child radius from its parent radius and inset.

    The child curve is inset by the same distance as the child surface.
    Large insets clamp to the caller's minimum rather than producing a
    negative radius. All values are logical pixels.
    """
    outer = _check_non_negative(outer_radius, "outer_radius")
    gap = _check_non_negative(inset, "inset")
    floor_radius = _check_non_negative(minimum, "minimum")
    return max(floor_radius, outer - gap)


def nested_radius_for_insets(inner_radius: float, *insets: float) -> float:
    """Nested radius when the padding differs per side: use the smallest inset."""
    if not insets:
        raise ValueError("at least one inset is required")
    smallest = min(_check_non_negative(inset, "inset") for inset in insets)
    return nested_radius(inner_radius, smallest)


@dataclass(frozen=True)
class LayoutRules:
    """Single source of truth for spacing, sizing, ergonomics, and breakpoints."""
    grid_unit: float = tokens.TOKEN_SPACING_1
    density: str = "regular"  # "compact" | "regular" | "spacious"

    # Ergonomic hit targets & control heights (density never changes these)
    min_touch_target: float = tokens.TOKEN_CONTROL_TARGET_TOUCH
    min_pointer_target: float = tokens.TOKEN_CONTROL_TARGET_POINTER
    control_height_sm: float = tokens.TOKEN_CONTROL_HEIGHT_SM
    control_height_md: float = tokens.TOKEN_CONTROL_HEIGHT_MD
    control_height_lg: float = tokens.TOKEN_CONTROL_HEIGHT_LG
    focus_outline_width: float = 2.0

    # Component contracts
    button_padding_x: float = 16.0
    toggle_visual_size: float = 20.0
    chip_height: float = 32.0
    switch_target: float = 48.0
    table_row_height: float = 48.0
    table_row_height_compact: float = 32.0

    # Icon optical sizes
    icon_sm: float = tokens.TOKEN_ICON_SM
    icon_md: float = tokens.TOKEN_ICON_MD
    icon_lg: float = tokens.TOKEN_ICON_LG
    icon_xl: float = tokens.TOKEN_ICON_XL

    # Continuous shape scale. Legacy "none" resolves to the minimum 4px radius.
    radius_none: float = tokens.TOKEN_SHAPE_NONE
    radius_xs: float = tokens.TOKEN_SHAPE_XS
    radius_sm: float = tokens.TOKEN_SHAPE_SM
    radius_md: float = tokens.TOKEN_SHAPE_MD
    radius_lg: float = tokens.TOKEN_SHAPE_LG
    radius_lg_plus: float = tokens.TOKEN_SHAPE_LG_PLUS
    radius_xl: float = tokens.TOKEN_SHAPE_XL
    radius_xl_plus: float = tokens.TOKEN_SHAPE_XL_PLUS
    radius_xxl: float = tokens.TOKEN_SHAPE_XXL
    radius_full: float = tokens.TOKEN_SHAPE_FULL

    # Canonical pane & overlay widths (all on the 4px grid)
    rail_width: float = 72.0
    sidebar_width: float = 248.0
    inspector_width: float = 280.0
    list_pane_width: float = 320.0
    popover_width: float = 264.0
    context_menu_width: float = 224.0
    calendar_width: float = 376.0\n    date_picker_width: float = 280.0
    dialog_width_sm: float = 360.0
    dialog_width_md: float = 448.0
    dialog_width_lg: float = 560.0
    modal_max_width: float = 560.0
    drawer_max_width: float = 400.0

    # AppBar heights
    appbar_height_compact: float = 56.0
    appbar_height_regular: float = 64.0
    appbar_height_prominent: float = 88.0

    # Typography measure (readable prose line length in px at 14-16px body)
    min_prose_width: float = 320.0
    optimal_prose_width: float = 608.0
    max_prose_width: float = 720.0
    min_font_size: float = 12.0
    min_mobile_body_font_size: float = 14.0

    # Window breakpoints.
    # Size classes and token breakpoints are intentionally distinct.
    compact_max_width: float = tokens.TOKEN_BREAKPOINT_SM
    medium_max_width: float = tokens.TOKEN_BREAKPOINT_MD
    expanded_min_width: float = tokens.TOKEN_BREAKPOINT_LG
    extra_large_min_width: float = tokens.TOKEN_BREAKPOINT_XL
    expanded_min_height: float = 680.0

    # Content width caps for wide windows
    max_content_width_lg: float = 1200.0
    max_content_width_xl: float = 1440.0

    def __post_init__(self):
        if self.density not in _DENSITY_FACTORS:
            raise ValueError(
                "LayoutRules density must be compact, regular/default, or spacious/comfortable"
            )
        if self.grid_unit <= 0:
            raise ValueError("LayoutRules grid_unit must be positive")

    @property
    def density_factor(self) -> float:
        return _DENSITY_FACTORS[self.density]

    def space(self, units: float) -> float:
        """Return spacing units scaled by density, snapped to the grid."""
        if not isfinite(units) or units <= 0:
            return 0.0
        return snap_to_grid(units * self.grid_unit * self.density_factor, self.grid_unit)

    def control_height(self, size: str = "medium") -> float:
        """Return the canonical visual control height; density affects spacing only."""
        return {
            "small": self.control_height_sm,
            "medium": self.control_height_md,
            "large": self.control_height_lg,
        }.get(size, self.control_height_md)

    def hit_target(self, visual_size: float, *, touch: bool = False) -> float:
        """Ensure interactive hit-box meets pointer or touch accessibility bounds."""
        floor_ = self.min_touch_target if touch else self.min_pointer_target
        return max(visual_size, floor_)

    def icon_button_target(self) -> float:
        """Icon-only controls always get the full touch target; the icon stays centered."""
        return self.min_touch_target

    def row_height(self, *, compact: bool = False) -> float:
        """Return the default (48px) or compact (32px) table row height."""
        return self.table_row_height_compact if compact else self.table_row_height

    def type_role(self, role: str) -> tuple[float, float]:
        """Return (font_size, line_height) for a named type role from the tokens."""
        try:
            return TYPE_ROLES[role]
        except KeyError:
            raise ValueError(
                f"unknown type role {role!r}; expected one of {sorted(TYPE_ROLES)}"
            ) from None

    def type_metrics(self, step: int, base: float = 14.0) -> tuple[float, float]:
        """Return (font_size, 4px-snapped line_height) for a modular scale.

        Font size never drops below ``min_font_size``.
        """
        size = max(modular_scale(base, step), self.min_font_size)
        line_height = snap_to_grid(size * 1.4, self.grid_unit)
        return size, max(line_height, size + self.grid_unit)

    def window_size_class(self, width: float) -> str:
        """Classify viewport width into 'compact', 'medium', or 'expanded'."""
        if not isfinite(width) or width < 0:
            raise ValueError("width must be a finite non-negative number")
        if width < self.compact_max_width:
            return "compact"
        if width < self.medium_max_width:
            return "medium"
        return "expanded"

    def breakpoint(self, width: float) -> str:
        """Classify viewport width into the token breakpoints: xs, sm, md, lg, xl."""
        if not isfinite(width) or width < 0:
            raise ValueError("width must be a finite non-negative number")
        if width < self.compact_max_width:
            return "xs"
        if width < self.medium_max_width:
            return "sm"
        if width < self.expanded_min_width:
            return "md"
        if width < self.extra_large_min_width:
            return "lg"
        return "xl"

    def max_content_width(self, width: float) -> float | None:
        """Cap wide content at 1200px (lg) or 1440px (xl)."""
        name = self.breakpoint(width)
        if name == "lg":
            return self.max_content_width_lg
        if name == "xl":
            return self.max_content_width_xl
        return None


    def column_grid(self, width: float) -> ColumnGridMetrics:
        """Resolve the shared 4/8/12-column page grid for a logical viewport.

        Profiles follow the canonical token breakpoints: xs < 600, sm < 905,
        md < 1240, lg < 1600, and xl thereafter. Wide content is centered and
        capped by max_content_width(); all gutters and base margins remain on
        the 4px spatial grid.
        """
        viewport = _check_non_negative(width, "width")
        name = self.breakpoint(viewport)
        profiles = {
            "xs": (4, 16.0, 16.0),
            "sm": (8, 24.0, 16.0),
            "md": (12, 24.0, 24.0),
            "lg": (12, 32.0, 24.0),
            "xl": (12, 32.0, 24.0),
        }
        columns, base_margin, gutter = profiles[name]
        content_width = max(0.0, viewport - 2.0 * base_margin)
        maximum = self.max_content_width(viewport)
        if maximum is not None:
            content_width = min(content_width, maximum)
        margin = (viewport - content_width) / 2.0
        if columns > 1:
            gutter = min(gutter, content_width / (columns - 1))
        else:
            gutter = 0.0
        track_space = max(0.0, content_width - gutter * (columns - 1))
        column_width = track_space / columns
        return ColumnGridMetrics(
            viewport_width=viewport,
            breakpoint=name,
            columns=columns,
            margin=margin,
            gutter=gutter,
            content_width=content_width,
            column_width=column_width,
        )

    def split_panes(self, container_width: float) -> tuple[float, float]:
        """Return grid-snapped (primary, secondary) widths honoring minimum bounds."""
        major, minor = golden_split(container_width, grid_unit=self.grid_unit)
        if minor < self.sidebar_width:
            minor = snap_to_grid(
                min(self.sidebar_width, container_width * 0.4), self.grid_unit
            )
            major = max(0.0, snap_to_grid(container_width - minor, self.grid_unit))
        return major, minor
