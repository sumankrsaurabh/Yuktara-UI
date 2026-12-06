"""Layout containers: row, column, Grid and GoldenSplit."""
from __future__ import annotations

from ..composition_local import LocalTheme

from dataclasses import dataclass, field
from math import isfinite
from typing import Sequence

from ..design_rules import INV_PHI, INV_PHI_COMPLEMENT, LayoutRules
from ..layout import Alignment, Insets, LayoutNode, MainAxisAlignment
from ..theme import NativeTheme
from ._base import _insets, _node


def _rules(theme: NativeTheme) -> LayoutRules:
    if not isinstance(theme, NativeTheme):
        raise TypeError("theme must be a NativeTheme instance")
    return getattr(theme, "rules", LayoutRules())


def _nonnegative_number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite non-negative number")
    result = float(value)
    if not isfinite(result) or result < 0.0:
        raise ValueError(f"{name} must be a finite non-negative number")
    return result


def row(
    *children: object,
    spacing: float | None = None,
    padding: float | Insets = 0,
    main_align: MainAxisAlignment = MainAxisAlignment.START,
    cross_align: Alignment = Alignment.CENTER,
    width: float | None = None,
    height: float | None = None,
    background: int | None = None,
    radius: float = 0,
    wrap: bool = False,
    flex_wrap: bool | None = None,
    wrap_spacing: float = 0,
    theme: NativeTheme | None = None,
    key: str | None = None,
) -> LayoutNode:
    """Horizontal flex container snapped to theme spatial rules."""
    resolved_theme = LocalTheme.current if theme is None else theme
    rules = _rules(resolved_theme)
    resolved_spacing = (
        rules.space(2) if spacing is None
        else _nonnegative_number(spacing, "row spacing")
    )
    if flex_wrap is not None:
        if not isinstance(flex_wrap, bool):
            raise TypeError("row flex_wrap must be a boolean")
        if wrap and not flex_wrap:
            raise ValueError("wrap and flex_wrap specify conflicting values")
        wrap = flex_wrap
    if not isinstance(wrap, bool):
        raise TypeError("row wrap must be a boolean")
    return LayoutNode.row(
        *[_node(child) for child in children],
        spacing=resolved_spacing,
        padding=_insets(padding, "row padding"),
        main_align=main_align,
        cross_align=cross_align,
        width=width,
        height=height,
        background=background,
        radius=radius,
        flex_wrap=wrap,
        wrap_spacing=_nonnegative_number(wrap_spacing, "row wrap_spacing"),
        key=key,
    )


def column(
    *children: object,
    spacing: float | None = None,
    padding: float | Insets = 0,
    main_align: MainAxisAlignment = MainAxisAlignment.START,
    cross_align: Alignment = Alignment.STRETCH,
    width: float | None = None,
    height: float | None = None,
    background: int | None = None,
    radius: float = 0,
    wrap: bool = False,
    flex_wrap: bool | None = None,
    wrap_spacing: float = 0,
    theme: NativeTheme | None = None,
    key: str | None = None,
) -> LayoutNode:
    """Vertical flex container snapped to theme spatial rules."""
    resolved_theme = LocalTheme.current if theme is None else theme
    rules = _rules(resolved_theme)
    resolved_spacing = (
        rules.space(2) if spacing is None
        else _nonnegative_number(spacing, "column spacing")
    )
    if flex_wrap is not None:
        if not isinstance(flex_wrap, bool):
            raise TypeError("column flex_wrap must be a boolean")
        if wrap and not flex_wrap:
            raise ValueError("wrap and flex_wrap specify conflicting values")
        wrap = flex_wrap
    if not isinstance(wrap, bool):
        raise TypeError("column wrap must be a boolean")
    return LayoutNode.column(
        *[_node(child) for child in children],
        spacing=resolved_spacing,
        padding=_insets(padding, "column padding"),
        main_align=main_align,
        cross_align=cross_align,
        width=width,
        height=height,
        background=background,
        radius=radius,
        flex_wrap=wrap,
        wrap_spacing=_nonnegative_number(wrap_spacing, "column wrap_spacing"),
        key=key,
    )


def stack(
    *children: object,
    width: float | None = None,
    height: float | None = None,
    padding: float | Insets = 0,
    background: int | None = None,
    key: str | None = None,
) -> LayoutNode:
    """Overlay children in the same available area."""
    return LayoutNode.stack(
        *[_node(child) for child in children],
        width=width,
        height=height,
        padding=_insets(padding, "stack padding"),
        background=background,
        key=key,
    )


@dataclass
class Grid:
    """Responsive multi-column grid container aligned to the spatial grid."""
    children: Sequence[object] = ()
    columns: int = 2
    column_gap: float | None = None
    row_gap: float | None = None
    min_column_width: float | None = None
    width: float | None = None
    padding: float | Insets = 0
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    accessibility_label: str = "Grid"
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        r = _rules(self.theme)
        if isinstance(self.children, (str, bytes)):
            raise TypeError("Grid children must be a sequence of widgets or LayoutNodes")
        object.__setattr__(self, "children", tuple(self.children))
        if self.min_column_width is not None and (
            isinstance(self.min_column_width, bool)
            or not isinstance(self.min_column_width, (int, float))
            or not isfinite(float(self.min_column_width))
            or self.min_column_width <= 0
        ):
            raise ValueError("Grid min_column_width must be finite and positive")
        if isinstance(self.columns, bool) or not isinstance(self.columns, int) or self.columns < 1:
            raise ValueError("Grid columns must be a positive integer")
        object.__setattr__(
            self,
            "column_gap",
            _nonnegative_number(r.space(2) if self.column_gap is None else self.column_gap, "Grid column_gap"),
        )
        object.__setattr__(
            self,
            "row_gap",
            _nonnegative_number(r.space(2) if self.row_gap is None else self.row_gap, "Grid row_gap"),
        )
        object.__setattr__(self, "padding", _insets(self.padding, "Grid padding"))

    def _effective_columns(self) -> int:
        if self.min_column_width is None or self.width is None:
            return self.columns
        insets = self.padding
        usable = max(0.0, self.width - insets.left - insets.right)
        if usable <= 0.0:
            return 1
        fit = int((usable + self.column_gap) // (self.min_column_width + self.column_gap))
        return max(1, min(self.columns, fit))

    def build(self) -> LayoutNode:
        return LayoutNode(
            "grid",
            children=[_node(child) for child in self.children],
            grid_columns=self.columns,
            grid_min_column_width=self.min_column_width,
            grid_column_gap=self.column_gap,
            grid_row_gap=self.row_gap,
            padding=self.padding,
            width=self.width,
            key=self.key,
            accessibility_role="group",
            accessibility_label=self.accessibility_label,
        )


@dataclass
class FlowRow:
    """Horizontal wrapping layout for chips, tags and responsive action groups."""
    children: Sequence[object] = ()
    spacing: float | None = None
    wrap_spacing: float | None = None
    width: float | None = None
    padding: float | Insets = 0
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if isinstance(self.children, (str, bytes)):
            raise TypeError("FlowRow children must be a sequence of widgets")
        self.children = tuple(self.children)
        if any(child is None for child in self.children):
            raise ValueError("FlowRow children cannot contain None")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("FlowRow theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        rules = _rules(self.theme)
        return LayoutNode.row(
            *[_node(child) for child in self.children],
            spacing=rules.space(2) if self.spacing is None else _nonnegative_number(self.spacing, "FlowRow spacing"),
            wrap_spacing=rules.space(2) if self.wrap_spacing is None else _nonnegative_number(self.wrap_spacing, "FlowRow wrap_spacing"),
            flex_wrap=True,
            width=self.width,
            padding=_insets(self.padding, "FlowRow padding"),
            cross_align=Alignment.CENTER,
            key=self.key,
            accessibility_role="group",
            accessibility_label="Flow row",
        )


@dataclass
class FlowColumn:
    """Vertical wrapping layout for compact content in narrow viewports."""
    children: Sequence[object] = ()
    spacing: float | None = None
    wrap_spacing: float | None = None
    width: float | None = None
    padding: float | Insets = 0
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if isinstance(self.children, (str, bytes)):
            raise TypeError("FlowColumn children must be a sequence of widgets")
        self.children = tuple(self.children)
        if any(child is None for child in self.children):
            raise ValueError("FlowColumn children cannot contain None")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("FlowColumn theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        rules = _rules(self.theme)
        return LayoutNode.column(
            *[_node(child) for child in self.children],
            spacing=rules.space(2) if self.spacing is None else _nonnegative_number(self.spacing, "FlowColumn spacing"),
            wrap_spacing=rules.space(2) if self.wrap_spacing is None else _nonnegative_number(self.wrap_spacing, "FlowColumn wrap_spacing"),
            flex_wrap=True,
            width=self.width,
            padding=_insets(self.padding, "FlowColumn padding"),
            cross_align=Alignment.CENTER,
            key=self.key,
            accessibility_role="group",
            accessibility_label="Flow column",
        )


@dataclass
class GridItem:
    """A child with optional explicit placement and spanning in a ``Grid``."""
    child: object
    row: int | None = None
    column: int | None = None
    row_span: int = 1
    column_span: int = 1

    def __post_init__(self):
        if self.child is None:
            raise ValueError("GridItem requires a child")
        for name in ("row", "column"):
            value = getattr(self, name)
            if value is not None and (
                isinstance(value, bool) or not isinstance(value, int) or value < 0
            ):
                raise ValueError(f"GridItem {name} must be a non-negative integer or None")
        for name in ("row_span", "column_span"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"GridItem {name} must be a positive integer")

    def build(self) -> LayoutNode:
        # Keep placement metadata on a wrapper so source widgets can be reused
        # without mutating their own retained layout node.
        return LayoutNode.box(
            _node(self.child),
            align=Alignment.STRETCH,
            grid_row=self.row,
            grid_column=self.column,
            grid_row_span=self.row_span,
            grid_column_span=self.column_span,
        )


@dataclass
class Positioned:
    """Position a child against the edges of its parent without affecting flow."""
    child: object
    left: float | str | None = None
    right: float | str | None = None
    top: float | str | None = None
    bottom: float | str | None = None
    width: float | str | None = None
    height: float | str | None = None

    def __post_init__(self):
        if self.child is None:
            raise ValueError("Positioned requires a child")

    def build(self) -> LayoutNode:
        # Construct with positional fields so LayoutNode validates dimensions
        # and offsets before the layout engine resolves them.
        return LayoutNode.box(
            _node(self.child),
            align=Alignment.STRETCH,
            position="absolute",
            left=self.left,
            right=self.right,
            top=self.top,
            bottom=self.bottom,
            width=self.width,
            height=self.height,
        )



@dataclass
class Align:
    """Align one child independently on the horizontal and vertical axes."""
    child: object
    horizontal: Alignment = Alignment.CENTER
    vertical: Alignment = Alignment.CENTER
    width: float | str | None = None
    height: float | str | None = None
    key: str | None = None

    def __post_init__(self):
        if self.child is None:
            raise ValueError("Align requires a child")
        if not isinstance(self.horizontal, Alignment) or not isinstance(self.vertical, Alignment):
            raise TypeError("Align horizontal and vertical must be Alignment values")
        if self.horizontal == Alignment.BASELINE or self.vertical == Alignment.BASELINE:
            raise ValueError(
                "Align does not support BASELINE; use row(cross_align=Alignment.BASELINE) "
                "for text baseline alignment"
            )

    def build(self) -> LayoutNode:
        node = LayoutNode.box(_node(self.child), width=self.width, height=self.height, key=self.key)
        node.align_horizontal = self.horizontal
        node.align_vertical = self.vertical
        return node


@dataclass
class SizedBox:
    """Give a child an explicit or constrained size without changing its content."""
    child: object | None = None
    width: float | str | None = None
    height: float | str | None = None
    min_width: float | str | None = None
    max_width: float | str | None = None
    min_height: float | str | None = None
    max_height: float | str | None = None
    key: str | None = None

    def build(self) -> LayoutNode:
        return LayoutNode.box(
            *([] if self.child is None else [_node(self.child)]),
            width=self.width, height=self.height,
            min_width=self.min_width, max_width=self.max_width,
            min_height=self.min_height, max_height=self.max_height,
            key=self.key,
        )


@dataclass
class GridOverlay:
    """Optional visual layout guides for tuning columns, gutters and baselines.

    Compose this above content in a Stack during development; it is a drawing
    layer only and does not participate in hit testing or layout sizing.
    """
    columns: int = 12
    gutter: float = 24.0
    margin: float = 24.0
    baseline_step: float = 8.0
    color: int = 0x33808080
    width: float | str = "100%"
    height: float | str = "100%"

    def __post_init__(self):
        if isinstance(self.columns, bool) or not isinstance(self.columns, int) or self.columns < 1:
            raise ValueError("GridOverlay columns must be a positive integer")
        for name in ("gutter", "margin", "baseline_step"):
            value = _nonnegative_number(getattr(self, name), f"GridOverlay {name}")
            if name == "baseline_step" and value <= 0:
                raise ValueError("GridOverlay baseline_step must be positive")
            object.__setattr__(self, name, value)
        if isinstance(self.color, bool) or not isinstance(self.color, int) or not 0 <= self.color <= 0xFFFFFFFF:
            raise ValueError("GridOverlay color must be a 32-bit ARGB integer")

    def build(self) -> LayoutNode:
        from ..graphics import CustomPaint, Paint

        def paint_guides(canvas):
            bounds = canvas.bounds
            # Keep every guide inside its viewport, even when a desktop grid
            # preset is temporarily previewed in a very narrow window.
            margin = min(self.margin, bounds.width / 2)
            inner_width = max(0.0, bounds.width - margin * 2)
            gutter = (
                min(self.gutter, inner_width / (self.columns - 1))
                if self.columns > 1 else 0.0
            )
            track = max(0.0, inner_width - gutter * (self.columns - 1)) / self.columns
            guide = Paint(color=self.color, style="stroke", stroke_width=1)
            vertical_edges = set()
            for index in range(self.columns):
                start = margin + index * (track + gutter)
                vertical_edges.add(start)
                vertical_edges.add(start + track)
            for x in sorted(vertical_edges):
                canvas.draw_line(x, 0, x, bounds.height, guide)
            y = self.baseline_step
            while y < bounds.height:
                canvas.draw_line(0, y, bounds.width, y, guide)
                y += self.baseline_step

        node = CustomPaint(
            painter=paint_guides,
            width=self.width,
            height=self.height,
            accessibility_label="Layout grid guides",
        ).build()
        # Debug guides are decorative: don't steal pointer input or clutter
        # the accessibility tree from the content beneath this layer.
        node.hit_test_enabled = False
        node.accessibility_hidden = True
        return node


@dataclass
class Container:
    """A styled box that applies margin, padding, constraints and semantics."""
    child: object | None = None
    children: Sequence[object] = ()
    width: float | str | None = None
    height: float | str | None = None
    min_width: float | str | None = None
    max_width: float | str | None = None
    min_height: float | str | None = None
    max_height: float | str | None = None
    padding: float | Insets = 0
    margin: float | Insets = 0
    background: object | None = None
    border_color: object | None = None
    border_width: float = 0
    radius: float = 0
    key: str | None = None
    accessibility_label: str | None = None

    def build(self) -> LayoutNode:
        if self.child is not None and self.children:
            raise ValueError("Container accepts either child or children, not both")
        content = (self.child,) if self.child is not None else tuple(self.children)
        styled = LayoutNode.box(
            *[_node(item) for item in content],
            padding=_insets(self.padding, "Container padding"),
            background=self.background,
            border_color=self.border_color,
            border_width=self.border_width,
            radius=self.radius,
        )
        return LayoutNode.box(
            styled,
            width=self.width,
            height=self.height,
            min_width=self.min_width,
            max_width=self.max_width,
            min_height=self.min_height,
            max_height=self.max_height,
            padding=_insets(self.margin, "Container margin"),
            key=self.key,
            accessibility_role="group",
            accessibility_label=self.accessibility_label,
        )


@dataclass
class Spacer:
    """Flexible empty space for row and column layouts."""
    flex: float = 1.0
    width: float | None = None
    height: float | None = None

    def build(self) -> LayoutNode:
        if isinstance(self.flex, bool) or not isinstance(self.flex, (int, float)):
            raise TypeError("Spacer flex must be a finite non-negative number")
        if not isfinite(float(self.flex)) or self.flex < 0:
            raise ValueError("Spacer flex must be a finite non-negative number")
        return LayoutNode.box(width=self.width, height=self.height, weight=float(self.flex))


@dataclass
class GoldenSplit:
    """Two-pane layout dividing space by the golden ratio (61.8% major / 38.2% minor)."""
    major: object
    minor: object
    major_first: bool = True
    spacing: float | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if self.major is None or self.minor is None:
            raise ValueError("GoldenSplit requires both major and minor children")
        if not isinstance(self.major_first, bool):
            raise TypeError("major_first must be a boolean")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        r = _rules(self.theme)
        gap = r.space(4) if self.spacing is None else _nonnegative_number(self.spacing, "GoldenSplit spacing")
        major_box = LayoutNode.box(
            _node(self.major),
            weight=INV_PHI,
            accessibility_role="region",
            accessibility_label="Primary pane",
        )
        minor_box = LayoutNode.box(
            _node(self.minor),
            weight=INV_PHI_COMPLEMENT,
            accessibility_role="complementary",
            accessibility_label="Secondary pane",
        )
        ordered = (major_box, minor_box) if self.major_first else (minor_box, major_box)
        return LayoutNode.row(
            *ordered,
            spacing=gap,
            cross_align=Alignment.STRETCH,
            key=self.key,
            accessibility_role="group",
            accessibility_label="Golden split",
        )