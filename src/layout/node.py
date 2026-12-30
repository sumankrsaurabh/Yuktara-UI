"""Backend-neutral layout tree nodes."""
from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite
from typing import Callable, Optional

from core.shapes import Shape
from core.typography import DEFAULT_FONT_FAMILY
from core.units import Dp, Duration, Percent, TextUnit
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
    "box", "row", "column", "stack", "text", "scroll", "grid", "responsive", "adaptive", "custom",
})


def _is_finite_number(value, *, allow_negative: bool = False) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    num = float(value)
    return isfinite(num) and (allow_negative or num >= 0.0)


_ZERO_RECT = Rect()
_ZERO_SIZE = Size()
_ZERO_INSETS = Insets()


@dataclass(slots=True)
class LayoutGeometry:
    """Measured and arranged state owned by the layout pipeline.

    ``LayoutNode`` exposes compatibility properties for these values while
    callers migrate to the explicit geometry owner.  Declarative component
    configuration must not be reconciled into this record.
    """

    bounds: Rect = _ZERO_RECT
    content_bounds: Rect = _ZERO_RECT
    measured_size: Size = _ZERO_SIZE
    background_bounds: Rect = _ZERO_RECT
    content_size: Size = _ZERO_SIZE
    max_scroll_x: float = 0.0
    max_scroll_y: float = 0.0
    grid_actual_columns: int = 2
    grid_actual_rows: int = 0
    grid_column_widths: list[float] = field(default_factory=list)
    grid_row_heights: list[float] = field(default_factory=list)
    flex_lines: list = field(default_factory=list)
    grid_placements: list = field(default_factory=list)
    first_baseline: Optional[float] = None
    responsive_active_index: int = -1


@dataclass(slots=True)
class LayoutRuntimeState:
    """Transient interaction and animation state owned by the runtime."""

    scroll_x: float = 0.0
    scroll_y: float = 0.0
    text_scroll_x: float = 0.0
    text_scroll_y: float = 0.0
    text_cursor: int | None = None
    text_selection: tuple[int, int] | None = None
    text_composition: tuple[int, int] | None = None
    accessibility_focused: bool = False
    focus_visible: bool = False
    spinner_phase: float = 0.0
    slider_interaction_state: object = None
    background_animation_handle: object = None
    border_animation_handle: object = None
    spring_handles: dict = field(default_factory=dict)
    spring_velocities: dict = field(default_factory=dict)


@dataclass(slots=True)
class LayoutPaintCache:
    """Derived renderer data that is invalidated independently of configuration."""

    text_layout: object = None
    text_layout_key: object = None


_GLOBAL_NODE_MUTATION_ID = 0


def get_node_mutation_id() -> int:
    return _GLOBAL_NODE_MUTATION_ID


_RUNTIME_FIELD_MAP = {
    "scroll_x": "scroll_x",
    "scroll_y": "scroll_y",
    "text_scroll_x": "text_scroll_x",
    "text_scroll_y": "text_scroll_y",
    "text_cursor": "text_cursor",
    "text_selection": "text_selection",
    "text_composition": "text_composition",
    "accessibility_focused": "accessibility_focused",
    "focus_visible": "focus_visible",
    "_spinner_phase": "spinner_phase",
    "_slider_interaction_state": "slider_interaction_state",
    "_bg_anim_handle": "background_animation_handle",
    "_border_anim_handle": "border_animation_handle",
    "_spring_handles": "spring_handles",
    "_spring_velocities": "spring_velocities",
}

_LAYOUT_CONFIG_FIELDS = frozenset({
    "kind", "children", "width", "height", "min_width", "max_width",
    "min_height", "max_height", "padding", "spacing", "weight", "align",
    "main_align", "cross_align", "align_self", "align_content", "baseline",
    "flex_basis", "flex_wrap", "wrap_spacing", "position", "intrinsic_size", "text_style_spans",
    "grid_columns", "grid_min_column_width", "grid_column_gap", "grid_row_gap",
    "grid_row", "grid_column", "grid_row_span", "grid_column_span",
    "responsive_variants", "adaptive_variants",
    "_native_offset",
    "_native_zoom",
    "scroll_axis",
    "text_paragraph_styles", "text_clip", "text_line_height",
    "text_letter_spacing", "text_layout_provider", "on_text_layout",
    "custom_layout", "fit_background_to_content", "_lazy_collection",
})


_OBJECT_SETATTR = object.__setattr__
_OBJECT_GETATTR = object.__getattribute__

_LAYOUT_LENGTH_FIELDS = frozenset({
    "width", "height", "min_width", "max_width", "min_height", "max_height",
    "left", "right", "top", "bottom", "flex_basis", "grid_min_column_width",
})
_LAYOUT_DP_FIELDS = frozenset({
    "spacing", "wrap_spacing", "grid_column_gap", "grid_row_gap", "radius",
    "border_width", "focus_ring_width", "backdrop_blur", "background_min_height",
    "text_line_height", "text_letter_spacing", "text_caret_width", "baseline",
})


def _coerce_layout_unit(name, value):
    if name == "padding":
        if isinstance(value, Dp):
            return Insets.all(value.value)
        if isinstance(value, (TextUnit, Percent, Duration)):
            raise TypeError("padding requires Dp, Insets, or a numeric dimension")
    elif name in _LAYOUT_LENGTH_FIELDS:
        if isinstance(value, Dp):
            return value.value
        if isinstance(value, Percent):
            return f"{value.value:g}%"
        if isinstance(value, (TextUnit, Duration)):
            raise TypeError(f"{name} requires Dp or Percent, not {type(value).__name__}")
    elif name in _LAYOUT_DP_FIELDS:
        if isinstance(value, Dp):
            return value.value
        if isinstance(value, (TextUnit, Percent, Duration)):
            raise TypeError(f"{name} requires Dp, not {type(value).__name__}")
    elif name == "font_size":
        if isinstance(value, TextUnit):
            return value.value
        if isinstance(value, (Dp, Percent, Duration)):
            raise TypeError("font_size requires TextUnit")
    elif name == "corner_radii" and value is not None:
        if not isinstance(value, (tuple, list)) or len(value) != 4:
            return value
        if any(isinstance(item, (TextUnit, Percent, Duration)) for item in value):
            raise TypeError("corner_radii values require Dp")
        return tuple(item.value if isinstance(item, Dp) else item for item in value)
    elif isinstance(value, (Dp, TextUnit, Percent, Duration)):
        raise TypeError(f"{name} does not accept a unit value")
    return value


@dataclass(slots=True)
class LayoutNode:
    runtime: LayoutRuntimeState = field(default_factory=LayoutRuntimeState, init=False, repr=False)
    layout: LayoutGeometry = field(default_factory=LayoutGeometry, init=False, repr=False)
    paint_cache: LayoutPaintCache = field(default_factory=LayoutPaintCache, init=False, repr=False)
    kind: str = "box"
    children: list["LayoutNode"] = field(default_factory=list)
    width: Optional[float | str] = None
    height: Optional[float | str] = None
    min_width: Optional[float | str] = None
    max_width: Optional[float | str] = None
    min_height: Optional[float | str] = None
    max_height: Optional[float | str] = None
    padding: Insets = _ZERO_INSETS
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
    intrinsic_size: Size = _ZERO_SIZE
    background: Optional[object] = None
    radius: float = TOKEN_SHAPE_MD
    corner_radii: tuple[float, float, float, float] | None = None
    outline: Shape | None = field(default=None, kw_only=True)
    opacity: float = 1.0
    paint_transform: tuple[float, float, float, float] | None = None
    focus_ring_color: object = TOKEN_COLOR_LIGHT_FOCUS
    focus_ring_width: float = 2.0
    border_color: Optional[object] = None
    border_width: float = 0.0
    text: Optional[str] = None
    text_color: object = TOKEN_COLOR_LIGHT_FOREGROUND
    font_size: float = 16.0
    font_family: str = DEFAULT_FONT_FAMILY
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
    scroll_axis: str = "vertical"
    scroll_x: float = 0.0
    scroll_y: float = 0.0
    key: Optional[str] = None
    on_click: Optional[Callable] = None
    on_pointer_down: Optional[Callable] = None
    on_pointer_up: Optional[Callable] = None
    on_pointer_cancel: Optional[Callable] = None
    drag_handler: Optional[Callable] = field(default=None, repr=False)
    on_drag: Optional[Callable] = field(default=None, repr=False)
    on_pointer_move: Optional[Callable] = None
    on_pointer_enter: Optional[Callable] = None
    on_pointer_leave: Optional[Callable] = None
    on_wheel: Optional[Callable] = None
    on_double_click: Optional[Callable] = None
    on_long_press: Optional[Callable] = None
    on_key_down: Optional[Callable] = None
    on_shortcut: Optional[Callable] = None
    on_text_input: Optional[Callable] = None
    on_text_editing: Optional[Callable] = None
    on_text_layout: Optional[Callable] = field(default=None, repr=False)
    text_layout_provider: Optional[Callable] = field(default=None, repr=False)
    custom_layout: object = field(default=None, repr=False)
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
    grid_columns: int = 2
    grid_min_column_width: float | None = None
    grid_column_gap: float = 8.0
    grid_row_gap: float = 8.0
    grid_row: Optional[int] = None
    grid_column: Optional[int] = None
    grid_row_span: int = 1
    grid_column_span: int = 1
    responsive_variants: tuple[tuple[float, "LayoutNode"], ...] = ()
    adaptive_variants: tuple[tuple[float, float, "LayoutNode"], ...] = ()
    # Appended to preserve the positional constructor order of existing fields.
    clip_children: bool = False
    focus_visible: bool = False
    text_vertical_align: str = "start"
    fit_background_to_content: bool = False
    blocks_touch_scroll: bool = False
    backdrop_blur: float = 0.0
    text_letter_spacing: float = 0.0
    background_min_height: float = 0.0
    shadow_elevation: int = 0
    shadow_color: object = 0xFF000000
    backdrop_refraction: bool = False
    _lazy_collection: object = field(default=None, init=False, repr=False)
    _native_offset: tuple[float, float] | None = field(default=None, init=False, repr=False)
    _native_zoom: tuple[float, float, float] | None = field(default=None, init=False, repr=False)
    _layout_revision: int = field(default=0, init=False, repr=False, compare=False)
    _cached_node_spec: object = field(default=None, init=False, repr=False, compare=False)
    _extras: dict[str, object] | None = field(default=None, init=False, repr=False, compare=False)

    # Runtime sidecar fields are exposed via @property descriptors attached below
    # so normal attribute reads avoid __getattribute__ overhead.

    def __getattr__(self, name: str):
        if name == "_extras":
            raise AttributeError(f"{type(self).__name__!r} object has no attribute {name!r}")
        extras = object.__getattribute__(self, "_extras")
        if extras is not None and name in extras:
            return extras[name]
        raise AttributeError(f"{type(self).__name__!r} object has no attribute {name!r}")

    def __setattr__(self, name: str, value) -> None:
        global _GLOBAL_NODE_MUTATION_ID
        value = _coerce_layout_unit(name, value)
        if name in _RUNTIME_FIELD_MAP:
            runtime = _OBJECT_GETATTR(self, "runtime")
            setattr(runtime, _RUNTIME_FIELD_MAP[name], value)
            return
        if name == "custom_layout":
            try:
                if _OBJECT_GETATTR(self, "_native_offset") is not None:
                    _OBJECT_SETATTR(self, "_native_offset", None)
                if _OBJECT_GETATTR(self, "_native_zoom") is not None:
                    _OBJECT_SETATTR(self, "_native_zoom", None)
            except AttributeError:
                pass
        if name in _LAYOUT_CONFIG_FIELDS:
            try:
                revision = _OBJECT_GETATTR(self, "_layout_revision")
            except AttributeError:
                _OBJECT_SETATTR(self, name, value)
                return
            _OBJECT_SETATTR(self, "_layout_revision", revision + 1)
            _GLOBAL_NODE_MUTATION_ID += 1
            _OBJECT_SETATTR(self, name, value)
            return
        try:
            _OBJECT_SETATTR(self, name, value)
        except AttributeError:
            extras = _OBJECT_GETATTR(self, "_extras")
            if extras is None:
                extras = {}
                _OBJECT_SETATTR(self, "_extras", extras)
            extras[name] = value
        _GLOBAL_NODE_MUTATION_ID += 1

    def __delattr__(self, name: str) -> None:
        try:
            object.__delattr__(self, name)
        except AttributeError:
            extras = object.__getattribute__(self, "_extras")
            if extras is not None and name in extras:
                del extras[name]
                return
            raise

    @property
    def text_layout(self):
        return self.paint_cache.text_layout

    @text_layout.setter
    def text_layout(self, value) -> None:
        self.paint_cache.text_layout = value

    @property
    def bounds(self) -> Rect:
        return self.layout.bounds

    @bounds.setter
    def bounds(self, value: Rect) -> None:
        self.layout.bounds = value

    @property
    def content_bounds(self) -> Rect:
        return self.layout.content_bounds

    @content_bounds.setter
    def content_bounds(self, value: Rect) -> None:
        self.layout.content_bounds = value

    @property
    def measured_size(self) -> Size:
        return self.layout.measured_size

    @measured_size.setter
    def measured_size(self, value: Size) -> None:
        self.layout.measured_size = value

    @property
    def background_bounds(self) -> Rect:
        return self.layout.background_bounds

    @background_bounds.setter
    def background_bounds(self, value: Rect) -> None:
        self.layout.background_bounds = value

    @property
    def content_size(self) -> Size:
        return self.layout.content_size

    @content_size.setter
    def content_size(self, value: Size) -> None:
        self.layout.content_size = value

    @property
    def max_scroll_x(self) -> float:
        return self.layout.max_scroll_x

    @max_scroll_x.setter
    def max_scroll_x(self, value: float) -> None:
        self.layout.max_scroll_x = value

    @property
    def max_scroll_y(self) -> float:
        return self.layout.max_scroll_y

    @max_scroll_y.setter
    def max_scroll_y(self, value: float) -> None:
        self.layout.max_scroll_y = value

    @property
    def grid_actual_columns(self) -> int:
        return self.layout.grid_actual_columns

    @grid_actual_columns.setter
    def grid_actual_columns(self, value: int) -> None:
        self.layout.grid_actual_columns = value

    @property
    def grid_actual_rows(self) -> int:
        return self.layout.grid_actual_rows

    @grid_actual_rows.setter
    def grid_actual_rows(self, value: int) -> None:
        self.layout.grid_actual_rows = value

    @property
    def grid_column_widths(self) -> list[float]:
        return self.layout.grid_column_widths

    @grid_column_widths.setter
    def grid_column_widths(self, value: list[float]) -> None:
        self.layout.grid_column_widths = value

    @property
    def grid_row_heights(self) -> list[float]:
        return self.layout.grid_row_heights

    @grid_row_heights.setter
    def grid_row_heights(self, value: list[float]) -> None:
        self.layout.grid_row_heights = value

    @property
    def flex_lines(self) -> list:
        return self.layout.flex_lines

    @flex_lines.setter
    def flex_lines(self, value: list) -> None:
        self.layout.flex_lines = value

    @property
    def grid_placements(self) -> list:
        return self.layout.grid_placements

    @grid_placements.setter
    def grid_placements(self, value: list) -> None:
        self.layout.grid_placements = value

    @property
    def first_baseline(self) -> Optional[float]:
        return self.layout.first_baseline

    @first_baseline.setter
    def first_baseline(self, value: Optional[float]) -> None:
        self.layout.first_baseline = value

    @property
    def responsive_active_index(self) -> int:
        return self.layout.responsive_active_index

    @responsive_active_index.setter
    def responsive_active_index(self, value: int) -> None:
        self.layout.responsive_active_index = value

    @property
    def _spinner_phase(self) -> float:
        return self.runtime.spinner_phase

    @_spinner_phase.setter
    def _spinner_phase(self, value: float) -> None:
        self.runtime.spinner_phase = value

    @property
    def _slider_interaction_state(self) -> object:
        return self.runtime.slider_interaction_state

    @_slider_interaction_state.setter
    def _slider_interaction_state(self, value: object) -> None:
        self.runtime.slider_interaction_state = value

    def __post_init__(self):
        _s = _OBJECT_SETATTR
        _s(self, "_layout_revision", 0)
        _s(self, "_cached_node_spec", None)
        _s(self, "_extras", None)
        for name in (
            "width", "height", "min_width", "max_width", "min_height",
            "max_height", "left", "right", "top", "bottom", "flex_basis",
            "grid_min_column_width", "spacing", "wrap_spacing", "grid_column_gap",
            "grid_row_gap", "radius", "border_width", "focus_ring_width",
            "backdrop_blur", "background_min_height", "text_line_height",
            "text_letter_spacing", "text_caret_width", "baseline", "padding",
            "font_size", "corner_radii",
        ):
            value = _OBJECT_GETATTR(self, name)
            normalized = _coerce_layout_unit(name, value)
            if normalized is not value:
                _s(self, name, normalized)
        if _OBJECT_GETATTR(self, "runtime") is None:
            _s(self, "runtime", LayoutRuntimeState())

        kind = self.kind
        if not isinstance(kind, str):
            raise TypeError("kind must be a string")
        if kind not in _SUPPORTED_KINDS:
            kind = kind.lower()
            if kind not in _SUPPORTED_KINDS:
                raise ValueError(f"unsupported layout node kind: {kind}")
            _s(self, "kind", kind)
        if kind == "custom" and self.custom_layout is None:
            raise ValueError("custom nodes require a custom_layout policy")
        if kind != "custom" and self.custom_layout is not None:
            raise ValueError("custom_layout is only valid for custom nodes")
        bmh = self.background_min_height
        if bmh != 0.0 and not _is_finite_number(bmh):
            raise ValueError("background_min_height must be a finite non-negative number")
        se = self.shadow_elevation
        if se != 0 and (isinstance(se, bool) or not isinstance(se, int) or not 0 <= se <= 5):
            raise ValueError("shadow_elevation must be an integer in 0..5")

        children = self.children
        if type(children) is not list:
            children = list(children)
            _s(self, "children", children)
        if children:
            for child in children:
                if not isinstance(child, LayoutNode):
                    raise TypeError("all children must be LayoutNode instances")
                extras = _OBJECT_GETATTR(child, "_extras")
                if extras is not None:
                    scope = extras.get("_recompose_scope")
                    if scope is not None:
                        scope._parent = self

        if kind == "responsive" or self.responsive_variants:
            if kind == "responsive":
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
                if children:
                    raise ValueError("responsive node children are selected from responsive_variants")
            else:
                raise ValueError("responsive_variants are only valid on responsive nodes")

        if kind == "adaptive" or self.adaptive_variants:
            if kind == "adaptive":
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
                if children:
                    raise ValueError("adaptive node children are selected from adaptive_variants")
            else:
                raise ValueError("adaptive_variants are only valid on adaptive nodes")

        if type(self.align) is not Alignment:
            _s(self, "align", Alignment(self.align))
        if type(self.cross_align) is not Alignment:
            _s(self, "cross_align", Alignment(self.cross_align))
        if type(self.main_align) is not MainAxisAlignment:
            _s(self, "main_align", MainAxisAlignment(self.main_align))
        if type(self.align_content) is not Alignment:
            _s(self, "align_content", Alignment(self.align_content))
        if self.align_self is not None and type(self.align_self) is not Alignment:
            _s(self, "align_self", Alignment(self.align_self))

        padding = self.padding
        if type(padding) is not Insets:
            if isinstance(padding, (int, float)) and not isinstance(padding, bool):
                if not isfinite(float(padding)) or padding < 0:
                    raise ValueError("padding must be finite and non-negative")
                _s(self, "padding", Insets.all(float(padding)))
            else:
                raise TypeError("padding must be an Insets value or a non-negative number")

        if self.corner_radii is not None:
            if not isinstance(self.corner_radii, (tuple, list)) or len(self.corner_radii) != 4:
                raise ValueError("corner_radii must contain top-left, top-right, bottom-right, bottom-left")
            values = tuple(self.corner_radii)
            if any(not _is_finite_number(value) for value in values):
                raise ValueError("corner_radii values must be finite and non-negative")
            cr = tuple(float(value) for value in values)
            _s(self, "corner_radii", cr)
            _s(self, "radius", max(cr))

        if (
            not _is_finite_number(self.spacing)
            or not _is_finite_number(self.weight)
            or not _is_finite_number(self.radius)
            or not _is_finite_number(self.border_width)
            or not _is_finite_number(self.focus_ring_width)
            or not _is_finite_number(self.wrap_spacing)
            or not _is_finite_number(self.grid_column_gap)
            or not _is_finite_number(self.grid_row_gap)
            or not _is_finite_number(self.backdrop_blur)
        ):
            for name in (
                "spacing", "weight", "radius", "border_width", "focus_ring_width",
                "wrap_spacing", "grid_column_gap", "grid_row_gap", "backdrop_blur",
            ):
                if not _is_finite_number(getattr(self, name)):
                    raise ValueError(f"{name} must be a finite non-negative number")
        if type(self.backdrop_refraction) is not bool:
            raise TypeError("backdrop_refraction must be a boolean")

        if self.grid_columns != 2 and (isinstance(self.grid_columns, bool) or not isinstance(self.grid_columns, int) or self.grid_columns < 1):
            raise ValueError("grid_columns must be a positive integer")
        if self.grid_min_column_width is not None and (
                not _is_finite_number(self.grid_min_column_width) or self.grid_min_column_width <= 0
        ):
            raise ValueError("grid_min_column_width must be finite and positive")
        if self.grid_row_span != 1 and (isinstance(self.grid_row_span, bool) or not isinstance(self.grid_row_span, int) or self.grid_row_span < 1):
            raise ValueError("grid row/column spans must be positive integers (grid_row_span)")
        if self.grid_column_span != 1 and (isinstance(self.grid_column_span, bool) or not isinstance(self.grid_column_span, int) or self.grid_column_span < 1):
            raise ValueError("grid row/column spans must be positive integers (grid_column_span)")
        if self.grid_row is not None and (isinstance(self.grid_row, bool) or not isinstance(self.grid_row, int) or self.grid_row < 0):
            raise ValueError("grid_row must be a non-negative integer or None")
        if self.grid_column is not None and (isinstance(self.grid_column, bool) or not isinstance(self.grid_column, int) or self.grid_column < 0):
            raise ValueError("grid_column must be a non-negative integer or None")

        opacity = self.opacity
        if opacity != 1.0 and (not _is_finite_number(opacity) or not 0.0 <= opacity <= 1.0):
            raise ValueError("opacity must be finite and between 0 and 1")
        if self.scroll_axis != "vertical" and self.scroll_axis not in {"vertical", "horizontal", "both"}:
            raise ValueError("scroll_axis must be vertical, horizontal or both")
        rt = _OBJECT_GETATTR(self, "runtime")
        if rt.scroll_x != 0.0 and not _is_finite_number(rt.scroll_x):
            raise ValueError("scroll_x must be finite and non-negative")
        if rt.scroll_y != 0.0 and not _is_finite_number(rt.scroll_y):
            raise ValueError("scroll_y must be finite and non-negative")
        if rt.text_scroll_x != 0.0 and not _is_finite_number(rt.text_scroll_x):
            raise ValueError("text_scroll_x must be finite and non-negative")
        if rt.text_scroll_y != 0.0 and not _is_finite_number(rt.text_scroll_y):
            raise ValueError("text_scroll_y must be finite and non-negative")

        if self.text_align != "start" and self.text_align not in {"start", "center", "end"}:
            raise ValueError("text_align must be start, center or end")
        if self.text_vertical_align != "start" and self.text_vertical_align not in {"start", "center", "end"}:
            raise ValueError("text_vertical_align must be start, center or end")
        if self.text_line_height is not None and (
                not _is_finite_number(self.text_line_height) or self.text_line_height <= 0
        ):
            raise ValueError("text_line_height must be finite and positive")
        if self.text_letter_spacing != 0.0 and not _is_finite_number(self.text_letter_spacing, allow_negative=True):
            raise ValueError("text_letter_spacing must be a finite number")
        if self.text_max_lines is not None and (
                isinstance(self.text_max_lines, bool) or not isinstance(self.text_max_lines, int)
                or self.text_max_lines < 1
        ):
            raise ValueError("text_max_lines must be a positive integer")
        if (not _is_finite_number(self.font_size) or self.font_size <= 0
                or not isinstance(self.font_family, str) or not self.font_family):
            raise ValueError("font_size must be finite and positive and font_family non-empty")
        if self.text_caret_width != 1.5 and (not _is_finite_number(self.text_caret_width) or self.text_caret_width <= 0):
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


def _make_runtime_property(runtime_attr: str) -> property:
    def getter(self):
        return getattr(self.runtime, runtime_attr)

    def setter(self, value) -> None:
        runtime = object.__getattribute__(self, "runtime")
        if runtime is None:
            runtime = LayoutRuntimeState()
            object.__setattr__(self, "runtime", runtime)
        else:
            global _GLOBAL_NODE_MUTATION_ID
            _GLOBAL_NODE_MUTATION_ID += 1
        setattr(runtime, runtime_attr, value)

    return property(getter, setter)


for _public_name, _runtime_name in _RUNTIME_FIELD_MAP.items():
    if _public_name not in LayoutNode.__dict__ or not _public_name.startswith("_"):
        setattr(LayoutNode, _public_name, _make_runtime_property(_runtime_name))


def _install_fast_node_init(cls) -> None:
    """Replace dataclass __init__ with direct object.__setattr__ slot initialization."""
    from dataclasses import MISSING, fields

    ns: dict[str, object] = {
        "_set": object.__setattr__,
        "_LayoutRuntimeState": LayoutRuntimeState,
        "_LayoutGeometry": LayoutGeometry,
        "_LayoutPaintCache": LayoutPaintCache,
    }
    params = ["self"]
    body = [
        "    _s = _set",
        "    _rt = _LayoutRuntimeState()",
        '    _s(self, "runtime", _rt)',
        '    _s(self, "layout", _LayoutGeometry())',
        '    _s(self, "paint_cache", _LayoutPaintCache())',
        '    _s(self, "_lazy_collection", None)',
        '    _s(self, "_native_offset", None)',
        '    _s(self, "_native_zoom", None)',
    ]
    for f in fields(cls):
        if not f.init:
            continue
        name = f.name
        if f.default is not MISSING:
            default_key = f"_d_{name}"
            ns[default_key] = f.default
            params.append(f"{name}={default_key}")
            expr = name
        elif f.default_factory is not MISSING:
            factory_key = f"_f_{name}"
            ns[factory_key] = f.default_factory
            params.append(f"{name}=None")
            expr = f"{factory_key}() if {name} is None else {name}"
        else:
            params.append(name)
            expr = name
        runtime_attr = _RUNTIME_FIELD_MAP.get(name)
        if runtime_attr is not None:
            body.append(f"    _s(_rt, {runtime_attr!r}, {expr})")
        else:
            body.append(f"    _s(self, {name!r}, {expr})")
    body.append("    self.__post_init__()")
    src = f"def __init__({', '.join(params)}):\n" + "\n".join(body) + "\n"
    exec(src, ns)
    cls.__init__ = ns["__init__"]


_install_fast_node_init(LayoutNode)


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
