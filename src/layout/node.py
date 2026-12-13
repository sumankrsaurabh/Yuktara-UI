"""Backend-neutral layout tree nodes."""
from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite
from typing import Callable, Optional

from themes._generated_design_tokens import (
    TOKEN_COLOR_LIGHT_FOCUS,
    TOKEN_COLOR_LIGHT_FOREGROUND,
    TOKEN_COLOR_LIGHT_PRIMARY,
    TOKEN_COLOR_LIGHT_SELECTION,
    TOKEN_SHAPE_MD,
)
from .geometry import Alignment, Insets, MainAxisAlignment, Rect, Size

ACCESSIBILITY_ACTIONS = frozenset({
    "activate", "collapse", "decrement", "dismiss", "expand", "focus", "increment",
    "scroll_backward", "scroll_forward", "set_value", "show_menu",
})

_SUPPORTED_KINDS = frozenset({
    "box", "row", "column", "stack", "text", "scroll", "grid", "responsive", "adaptive",
})


def _is_finite_number(value, *, allow_negative: bool = False) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    num = float(value)
    return isfinite(num) and (allow_negative or num >= 0.0)


@dataclass
class LayoutNode:
    kind: str = "box"
    children: list["LayoutNode"] = field(default_factory=list)
    width: Optional[float | str] = None
    height: Optional[float | str] = None
    min_width: Optional[float | str] = None
    max_width: Optional[float | str] = None
    min_height: Optional[float | str] = None
    max_height: Optional[float | str] = None
    padding: Insets = field(default_factory=Insets)
    spacing: float = 0.0
    weight: float = 0.0
    align: Alignment = Alignment.START
    main_align: MainAxisAlignment = MainAxisAlignment.START
    cross_align: Alignment = Alignment.STRETCH
    align_self: Optional[Alignment] = None
    baseline: Optional[float] = None
    flex_basis: Optional[float | str] = None
    flex_wrap: bool = False
    wrap_spacing: float = 0.0
    align_content: Alignment = Alignment.START
    position: str = "flow"
    left: Optional[float | str] = None
    right: Optional[float | str] = None
    top: Optional[float | str] = None
    bottom: Optional[float | str] = None
    intrinsic_size: Size = field(default_factory=Size)
    background: Optional[object] = None
    radius: float = TOKEN_SHAPE_MD
    corner_radii: tuple[float, float, float, float] | None = None
    opacity: float = 1.0
    focus_ring_color: object = TOKEN_COLOR_LIGHT_FOCUS
    focus_ring_width: float = 2.0
    border_color: Optional[object] = None
    border_width: float = 0.0
    text: Optional[str] = None
    text_color: object = TOKEN_COLOR_LIGHT_FOREGROUND
    font_size: float = 16.0
    font_family: str = "Source Sans 3"
    font_weight: str = "normal"
    text_selection: Optional[tuple[int, int]] = None
    text_composition: Optional[tuple[int, int]] = None
    text_composition_color: object = TOKEN_COLOR_LIGHT_PRIMARY
    text_style_spans: tuple = ()
    text_paragraph_styles: tuple = ()
    text_cursor: Optional[int] = None
    text_selection_color: object = TOKEN_COLOR_LIGHT_SELECTION
    text_caret_color: object = TOKEN_COLOR_LIGHT_PRIMARY
    text_caret_width: float = 1.5
    text_clip: bool = False
    text_scroll_x: float = 0.0
    text_scroll_y: float = 0.0
    text_wrap: bool = True
    text_align: str = "start"
    text_line_height: Optional[float] = None
    text_max_lines: Optional[int] = None
    text_layout: object = field(default=None, init=False, repr=False)
    scroll_axis: str = "vertical"
    scroll_x: float = 0.0
    scroll_y: float = 0.0
    _spinner_phase: float = field(default=0.0, init=False, repr=False)
    content_size: Size = field(default_factory=Size, init=False)
    max_scroll_x: float = field(default=0.0, init=False)
    max_scroll_y: float = field(default=0.0, init=False)
    key: Optional[str] = None
    on_click: Optional[Callable] = None
    on_pointer_down: Optional[Callable] = None
    on_pointer_up: Optional[Callable] = None
    on_pointer_move: Optional[Callable] = None
    on_pointer_enter: Optional[Callable] = None
    on_pointer_leave: Optional[Callable] = None
    on_wheel: Optional[Callable] = None
    on_key_down: Optional[Callable] = None
    on_text_input: Optional[Callable] = None
    on_text_editing: Optional[Callable] = None
    on_text_layout: Optional[Callable] = field(default=None, repr=False)
    on_focus: Optional[Callable] = None
    on_blur: Optional[Callable] = None
    paint_callback: Optional[Callable] = field(default=None, repr=False)
    accessibility_role: Optional[str] = None
    accessibility_label: Optional[str] = None
    accessibility_value: Optional[str] = None
    accessibility_hint: Optional[str] = None
    accessibility_disabled: bool = False
    accessibility_checked: Optional[bool] = None
    accessibility_selected: Optional[bool] = None
    accessibility_expanded: Optional[bool] = None
    accessibility_focused: bool = False
    accessibility_identifier: Optional[str] = None
    accessibility_role_description: Optional[str] = None
    accessibility_orientation: Optional[str] = None
    accessibility_live: Optional[str] = None
    accessibility_hidden: bool = False
    accessibility_read_only: Optional[bool] = None
    accessibility_required: Optional[bool] = None
    accessibility_invalid: Optional[bool] = None
    accessibility_range_min: Optional[float] = None
    accessibility_range_max: Optional[float] = None
    accessibility_range_value: Optional[float] = None
    accessibility_actions: tuple[str, ...] = ()
    bounds: Rect = field(default_factory=Rect, init=False)
    content_bounds: Rect = field(default_factory=Rect, init=False)
    measured_size: Size = field(default_factory=Size, init=False)
    grid_columns: int = 2
    grid_min_column_width: float | None = None
    grid_column_gap: float = 8.0
    grid_row_gap: float = 8.0
    grid_actual_columns: int = field(default=2, init=False)
    grid_actual_rows: int = field(default=0, init=False)
    grid_column_widths: list[float] = field(default_factory=list, init=False, repr=False)
    grid_row_heights: list[float] = field(default_factory=list, init=False, repr=False)
    grid_row: Optional[int] = None
    grid_column: Optional[int] = None
    grid_row_span: int = 1
    grid_column_span: int = 1
    flex_lines: list = field(default_factory=list, init=False, repr=False)
    grid_placements: list = field(default_factory=list, init=False, repr=False)
    first_baseline: Optional[float] = field(default=None, init=False, repr=False)
    responsive_variants: tuple[tuple[float, "LayoutNode"], ...] = ()
    adaptive_variants: tuple[tuple[float, float, "LayoutNode"], ...] = ()
    responsive_active_index: int = field(default=-1, init=False)
    # Appended to preserve the positional constructor order of existing fields.
    clip_children: bool = False
    focus_visible: bool = False
    text_vertical_align: str = "start"
    fit_background_to_content: bool = False
    background_bounds: Rect = field(default_factory=Rect, init=False)
    blocks_touch_scroll: bool = False
    _slider_interaction_state: object = field(default=None, init=False, repr=False)
    backdrop_blur: float = 0.0
    text_letter_spacing: float = 0.0
    background_min_height: float = 0.0
    shadow_elevation: int = 0
    shadow_color: object = 0xFF000000

    def __post_init__(self):
        if not isinstance(self.kind, str):
            raise TypeError("kind must be a string")
        self.kind = self.kind.lower()
        if self.kind not in _SUPPORTED_KINDS:
            raise ValueError(f"unsupported layout node kind: {self.kind}")
        if (
            isinstance(self.background_min_height, bool)
            or not isinstance(self.background_min_height, (int, float))
            or not isfinite(float(self.background_min_height))
            or self.background_min_height < 0
        ):
            raise ValueError("background_min_height must be a finite non-negative number")
        if (isinstance(self.shadow_elevation, bool) or not isinstance(self.shadow_elevation, int) or not 0 <= self.shadow_elevation <= 5):
            raise ValueError("shadow_elevation must be an integer in 0..5")

        self.children = list(self.children)
        for child in self.children:
            if not isinstance(child, LayoutNode):
                raise TypeError("all children must be LayoutNode instances")
            scope = getattr(child, "_recompose_scope", None)
            if scope is not None:
                scope._parent = self

        if self.kind == "responsive":
            if not self.responsive_variants:
                raise ValueError("responsive nodes require at least one width variant")
            previous_width = -1.0
            for minimum_width, child in self.responsive_variants:
                if not _is_finite_number(minimum_width):
                    raise ValueError("responsive variant minimum widths must be finite and non-negative")
                if minimum_width <= previous_width:
                    raise ValueError("responsive variants must have strictly increasing minimum widths")
                if not isinstance(child, LayoutNode):
                    raise TypeError("responsive variant children must be LayoutNode instances")
                previous_width = float(minimum_width)
            if self.children:
                raise ValueError("responsive node children are selected from responsive_variants")
        elif self.responsive_variants:
            raise ValueError("responsive_variants are only valid on responsive nodes")

        if self.kind == "adaptive":
            if not self.adaptive_variants:
                raise ValueError("adaptive nodes require at least one width/height variant")
            seen_thresholds = set()
            for minimum_width, minimum_height, child in self.adaptive_variants:
                if not _is_finite_number(minimum_width) or not _is_finite_number(minimum_height):
                    raise ValueError("adaptive variant minimum dimensions must be finite and non-negative")
                current = (float(minimum_width), float(minimum_height))
                if current in seen_thresholds:
                    raise ValueError("adaptive variant thresholds must be unique")
                seen_thresholds.add(current)
                if not isinstance(child, LayoutNode):
                    raise TypeError("adaptive variant children must be LayoutNode instances")
            if self.children:
                raise ValueError("adaptive node children are selected from adaptive_variants")
        elif self.adaptive_variants:
            raise ValueError("adaptive_variants are only valid on adaptive nodes")

        self.align = Alignment(self.align)
        self.cross_align = Alignment(self.cross_align)
        self.main_align = MainAxisAlignment(self.main_align)
        self.align_content = Alignment(self.align_content)
        if self.align_self is not None:
            self.align_self = Alignment(self.align_self)

        if isinstance(self.padding, (int, float)) and not isinstance(self.padding, bool):
            if not isfinite(float(self.padding)) or self.padding < 0:
                raise ValueError("padding must be finite and non-negative")
            self.padding = Insets.all(float(self.padding))
        elif not isinstance(self.padding, Insets):
            raise TypeError("padding must be an Insets value or a non-negative number")

        if self.corner_radii is not None:
            if not isinstance(self.corner_radii, (tuple, list)) or len(self.corner_radii) != 4:
                raise ValueError("corner_radii must contain top-left, top-right, bottom-right, bottom-left")
            values = tuple(self.corner_radii)
            if any(not _is_finite_number(value) for value in values):
                raise ValueError("corner_radii values must be finite and non-negative")
            self.corner_radii = tuple(float(value) for value in values)
            self.radius = max(self.corner_radii)

        for name in (
            "spacing", "weight", "radius", "border_width", "focus_ring_width",
            "wrap_spacing", "grid_column_gap", "grid_row_gap", "backdrop_blur",
        ):
            if not _is_finite_number(getattr(self, name)):
                raise ValueError(f"{name} must be a finite non-negative number")

        if isinstance(self.grid_columns, bool) or not isinstance(self.grid_columns, int) or self.grid_columns < 1:
            raise ValueError("grid_columns must be a positive integer")
        if self.grid_min_column_width is not None and (
                not _is_finite_number(self.grid_min_column_width) or self.grid_min_column_width <= 0
        ):
            raise ValueError("grid_min_column_width must be finite and positive")
        for name in ("grid_row_span", "grid_column_span"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"grid row/column spans must be positive integers ({name})")
        for name in ("grid_row", "grid_column"):
            value = getattr(self, name)
            if value is not None and (isinstance(value, bool) or not isinstance(value, int) or value < 0):
                raise ValueError(f"{name} must be a non-negative integer or None")

        if not _is_finite_number(self.opacity) or not 0.0 <= self.opacity <= 1.0:
            raise ValueError("opacity must be finite and between 0 and 1")
        if self.scroll_axis not in {"vertical", "horizontal", "both"}:
            raise ValueError("scroll_axis must be vertical, horizontal or both")
        for name in ("scroll_x", "scroll_y", "text_scroll_x", "text_scroll_y"):
            if not _is_finite_number(getattr(self, name)):
                raise ValueError(f"{name} must be finite and non-negative")

        if self.text_align not in {"start", "center", "end"}:
            raise ValueError("text_align must be start, center or end")
        if self.text_vertical_align not in {"start", "center", "end"}:
            raise ValueError("text_vertical_align must be start, center or end")
        if self.text_line_height is not None and (
                not _is_finite_number(self.text_line_height) or self.text_line_height <= 0
        ):
            raise ValueError("text_line_height must be finite and positive")
        if not _is_finite_number(self.text_letter_spacing, allow_negative=True):
            raise ValueError("text_letter_spacing must be a finite number")
        if self.text_max_lines is not None and (
                isinstance(self.text_max_lines, bool) or not isinstance(self.text_max_lines, int)
                or self.text_max_lines < 1
        ):
            raise ValueError("text_max_lines must be a positive integer")
        if (not _is_finite_number(self.font_size) or self.font_size <= 0
                or not isinstance(self.font_family, str) or not self.font_family):
            raise ValueError("font_size must be finite and positive and font_family non-empty")
        if not _is_finite_number(self.text_caret_width) or self.text_caret_width <= 0:
            raise ValueError("text_caret_width must be finite and positive")
        if self.text_cursor is not None and (
                isinstance(self.text_cursor, bool) or not isinstance(self.text_cursor, int)
                or self.text_cursor < 0
        ):
            raise ValueError("text_cursor must be a non-negative integer")
        if self.text_selection is not None:
            if len(self.text_selection) != 2 or min(self.text_selection) < 0:
                raise ValueError("text_selection must be a non-negative (start, end) pair")
        if self.text_composition is not None:
            if (len(self.text_composition) != 2 or min(self.text_composition) < 0
                    or self.text_composition[1] < self.text_composition[0]):
                raise ValueError("text_composition must be an ordered non-negative (start, end) pair")
        if self.text_style_spans or self.text_paragraph_styles:
            from text.measure import TextMeasurer
            TextMeasurer._normalize_style_spans(self.text or "", self.text_style_spans)
            TextMeasurer._normalize_paragraph_styles(self.text or "", self.text_paragraph_styles)

        for name in ("width", "height", "min_width", "max_width", "min_height", "max_height", "flex_basis"):
            _validate_length(getattr(self, name), name)
        for name in ("left", "right", "top", "bottom"):
            _validate_length(getattr(self, name), name, allow_negative=True)
        for minimum, maximum, axis in ((self.min_width, self.max_width, "width"),
                                       (self.min_height, self.max_height, "height")):
            if isinstance(minimum, (int, float)) and isinstance(maximum, (int, float)) and minimum > maximum:
                raise ValueError(f"min_{axis} cannot exceed max_{axis}")

        if self.position not in {"flow", "absolute"}:
            raise ValueError("position must be 'flow' or 'absolute'")
        if self.baseline is not None and not _is_finite_number(self.baseline):
            raise ValueError("baseline must be finite and non-negative")
        if not isinstance(self.clip_children, bool):
            raise TypeError("clip_children must be a bool")
        if not isinstance(self.flex_wrap, bool):
            raise TypeError("flex_wrap must be a bool")
        if self.key is not None and not isinstance(self.key, str):
            raise TypeError("key must be a string or None")

        if self.accessibility_identifier is not None and (
                not isinstance(self.accessibility_identifier, str)
                or not self.accessibility_identifier.strip()
        ):
            raise ValueError("accessibility_identifier must be a non-empty string or None")
        if self.accessibility_role_description is not None and (
                not isinstance(self.accessibility_role_description, str)
                or not self.accessibility_role_description.strip()
        ):
            raise ValueError("accessibility_role_description must be a non-empty string or None")
        if self.accessibility_orientation not in (None, "horizontal", "vertical"):
            raise ValueError("accessibility_orientation must be horizontal, vertical or None")
        if self.accessibility_live not in (None, "off", "polite", "assertive"):
            raise ValueError("accessibility_live must be off, polite, assertive or None")
        for name in ("accessibility_hidden", "accessibility_focused", "accessibility_disabled"):
            if not isinstance(getattr(self, name), bool):
                raise TypeError(f"{name} must be a bool")
        for name in ("accessibility_read_only", "accessibility_required", "accessibility_invalid",
                     "accessibility_checked", "accessibility_selected", "accessibility_expanded"):
            value = getattr(self, name)
            if value is not None and not isinstance(value, bool):
                raise TypeError(f"{name} must be a bool or None")
        for name in ("accessibility_range_min", "accessibility_range_max", "accessibility_range_value"):
            value = getattr(self, name)
            if value is not None and not _is_finite_number(value, allow_negative=True):
                raise ValueError(f"{name} must be a finite number or None")
        if (self.accessibility_range_min is not None
                and self.accessibility_range_max is not None
                and self.accessibility_range_min > self.accessibility_range_max):
            raise ValueError("accessibility_range_min cannot exceed accessibility_range_max")
        if self.accessibility_range_value is not None:
            if (self.accessibility_range_min is not None
                    and self.accessibility_range_value < self.accessibility_range_min):
                raise ValueError("accessibility_range_value is below accessibility_range_min")
            if (self.accessibility_range_max is not None
                    and self.accessibility_range_value > self.accessibility_range_max):
                raise ValueError("accessibility_range_value exceeds accessibility_range_max")
        try:
            actions = tuple(self.accessibility_actions)
        except TypeError as exc:
            raise TypeError("accessibility_actions must be an iterable of action names") from exc
        if any(not isinstance(action, str) or action not in ACCESSIBILITY_ACTIONS
               for action in actions):
            raise ValueError(f"accessibility_actions must use supported actions: {sorted(ACCESSIBILITY_ACTIONS)}")
        if len(actions) != len(set(actions)):
            raise ValueError("accessibility_actions must not contain duplicates")
        self.accessibility_actions = actions

        if self.kind == "text" and self.intrinsic_size == Size():
            self.intrinsic_size = Size(max(0, len(self.text or "") * 8), 18)

    @classmethod
    def box(cls, child=None, **kwargs):
        return cls("box", [child] if child is not None else [], **kwargs)

    @classmethod
    def row(cls, *children, **kwargs):
        return cls("row", list(children), **kwargs)

    @classmethod
    def column(cls, *children, **kwargs):
        return cls("column", list(children), **kwargs)

    @classmethod
    def stack(cls, *children, **kwargs):
        return cls("stack", list(children), **kwargs)

    @classmethod
    def scroll(cls, child=None, **kwargs):
        return cls("scroll", [child] if child is not None else [], **kwargs)


@dataclass(frozen=True, slots=True)
class LayoutResult:
    size: Size
    bounds: Rect


def _validate_length(value, name: str, *, allow_negative: bool = False) -> None:
    """Validate finite logical-pixel or percentage lengths."""

    if value is None:
        return
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if not isfinite(float(value)) or (value < 0 and not allow_negative):
            qualifier = "finite" if allow_negative else "finite and non-negative"
            raise ValueError(f"{name} must be {qualifier}")
        return
    if isinstance(value, str) and value.strip().endswith("%"):
        raw = value.strip()[:-1].strip()
        try:
            number = float(raw)
        except ValueError as exc:
            raise ValueError(f"{name} must be a number or percentage") from exc
        if not isfinite(number) or (number < 0 and not allow_negative):
            qualifier = "finite" if allow_negative else "finite and non-negative"
            raise ValueError(f"{name} percentage must be {qualifier}")
        return
    raise TypeError(f"{name} must be a number, percentage string, or None")
