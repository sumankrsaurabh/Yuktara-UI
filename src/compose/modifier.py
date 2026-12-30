"""Immutable, order-sensitive modifiers for native layout nodes."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Callable, cast

from core.design_rules import LayoutRules
from core.shapes import Shape
from core.theme import NativeTheme
from core.units import DpValue, Percent, dp, percent, require_dp
from layout import Alignment, Insets, LayoutNode, Rect, Size
from themes.visual_effects import GlassStyle, ShadowStyle


@dataclass(frozen=True)
class PaddingValues:
    top: DpValue = dp(0)
    right: DpValue = dp(0)
    bottom: DpValue = dp(0)
    left: DpValue = dp(0)

    def __post_init__(self) -> None:
        for side in ("top", "right", "bottom", "left"):
            require_dp(getattr(self, side), side)

    @classmethod
    def all(cls, value: DpValue) -> PaddingValues:
        return cls(value, value, value, value)

    @classmethod
    def symmetric(cls, vertical: DpValue = dp(0), horizontal: DpValue = dp(0)) -> PaddingValues:
        return cls(vertical, horizontal, vertical, horizontal)

    def to_insets(self) -> Insets:
        return Insets(*(require_dp(v, "padding") for v in (self.top, self.right, self.bottom, self.left)))


@dataclass(frozen=True)
class _Size:
    width: float | str | None = None
    height: float | str | None = None

    def __call__(self, node: LayoutNode, theme: NativeTheme) -> LayoutNode:
        if self.width is not None:
            node.width = self.width
        if self.height is not None:
            node.height = self.height
        return node


@dataclass(frozen=True)
class _Wrapper:
    apply: Callable[[LayoutNode, NativeTheme], LayoutNode]

    def __call__(self, node: LayoutNode, theme: NativeTheme) -> LayoutNode:
        return self.apply(node, theme)


@dataclass(frozen=True)
class Modifier:
    """Chainable layout, drawing, input, and accessibility modifier."""

    _steps: tuple[Callable[[LayoutNode, NativeTheme], LayoutNode], ...] = ()

    def then(self, other: Modifier) -> Modifier:
        """Compose another Modifier after this one."""
        if not isinstance(other, Modifier):
            raise TypeError("other must be a Modifier")
        return Modifier(self._steps + other._steps)

    def _then(self, step: Callable[[LayoutNode, NativeTheme], LayoutNode]) -> Modifier:
        return Modifier(self._steps + (step,))

    def content_size(self) -> tuple[float | str | None, float | str | None]:
        """Read the innermost size without executing drawing or input steps."""
        width = height = None
        for step in self._steps:
            if isinstance(step, _Wrapper):
                break
            if isinstance(step, _Size):
                if step.width is not None:
                    width = step.width
                if step.height is not None:
                    height = step.height
        return width, height

    # --- Sizing ---
    def width(self, value: DpValue | Percent) -> Modifier:
        resolved = _dimension(value, "width")
        return self._then(_Size(width=resolved))

    def height(self, value: DpValue | Percent) -> Modifier:
        resolved = _dimension(value, "height")
        return self._then(_Size(height=resolved))

    def size(self, width: DpValue | Percent, height: DpValue | Percent | None = None) -> Modifier:
        resolved_width = _dimension(width, "width")
        resolved_height = _dimension(width if height is None else height, "height")
        return self._then(_Size(resolved_width, resolved_height))

    def fillMaxWidth(self=None) -> Modifier:
        """Fill the available parent width."""
        return (self or Modifier()).width(percent(100))

    def fillMaxHeight(self=None) -> Modifier:
        """Fill the available parent height."""
        return (self or Modifier()).height(percent(100))

    def fillMaxSize(self=None) -> Modifier:
        """Fill both available parent dimensions."""
        return (self or Modifier()).size(percent(100), percent(100))

    def weight(self, value: float, *, basis: DpValue | Percent | None = None) -> Modifier:
        """Allocate remaining linear-layout space proportionally."""
        amount = _nonnegative(value, "weight")
        resolved_basis = None if basis is None else _dimension(basis, "flex_basis")
        return self._then(lambda n, _t: _set(n, weight=amount, flex_basis=resolved_basis))

    def align(self, alignment: Alignment | str) -> Modifier:
        """Set this child's cross-axis alignment in a parent layout."""
        try:
            resolved = alignment if isinstance(alignment, Alignment) else Alignment(alignment)
        except ValueError as exc:
            raise ValueError(f"unsupported alignment: {alignment!r}") from exc
        return self._then(lambda node, _theme: _set(node, align_self=resolved))

    def min_width(self, value: DpValue | Percent) -> Modifier:
        resolved = _dimension(value, "min_width")
        return self._then(lambda n, _t: _set(n, min_width=resolved))

    def max_width(self, value: DpValue | Percent) -> Modifier:
        resolved = _dimension(value, "max_width")
        return self._then(lambda n, _t: _set(n, max_width=resolved))

    def min_height(self, value: DpValue | Percent) -> Modifier:
        resolved = _dimension(value, "min_height")
        return self._then(lambda n, _t: _set(n, min_height=resolved))

    def max_height(self, value: DpValue | Percent) -> Modifier:
        resolved = _dimension(value, "max_height")
        return self._then(lambda n, _t: _set(n, max_height=resolved))

    # --- Spacing (Order-dependent: outer margin vs inner padding) ---
    def padding(
        self,
        all: DpValue | PaddingValues | None = None,
        *,
        horizontal: DpValue = dp(0),
        vertical: DpValue = dp(0),
        top: DpValue | None = None,
        right: DpValue | None = None,
        bottom: DpValue | None = None,
        left: DpValue | None = None,
    ) -> Modifier:
        """Add an inner inset layer; repeated calls intentionally nest."""
        if isinstance(all, PaddingValues):
            if any(value is not None for value in (top, right, bottom, left)):
                raise ValueError("edge padding cannot be combined with PaddingValues")
            insets = all.to_insets()
        else:
            base = require_dp(all, "padding") if all is not None else None
            horiz = require_dp(horizontal, "horizontal padding")
            vert = require_dp(vertical, "vertical padding")
            insets = Insets(
                require_dp(top, "top padding") if top is not None else (base if base is not None else vert),
                require_dp(right, "right padding") if right is not None else (base if base is not None else horiz),
                require_dp(bottom, "bottom padding") if bottom is not None else (base if base is not None else vert),
                require_dp(left, "left padding") if left is not None else (base if base is not None else horiz),
            )
        return self._then(_Wrapper(lambda node, _t: LayoutNode.box(node, padding=insets)))

    def margin(
        self,
        all: DpValue | PaddingValues | None = None,
        *,
        horizontal: DpValue = dp(0),
        vertical: DpValue = dp(0),
        top: DpValue | None = None,
        right: DpValue | None = None,
        bottom: DpValue | None = None,
        left: DpValue | None = None,
    ) -> Modifier:
        """Add an outer spacing layer around this node."""
        return self.padding(
            all,
            horizontal=horizontal,
            vertical=vertical,
            top=top,
            right=right,
            bottom=bottom,
            left=left,
        )

    def spacing_units(self, units: float) -> Modifier:
        """Apply density-scaled padding using theme.rules.space(units)."""
        resolved_units = _nonnegative(units, "spacing_units")

        def apply(node: LayoutNode, theme: NativeTheme) -> LayoutNode:
            rules = getattr(theme, "rules", LayoutRules())
            return LayoutNode.box(node, padding=Insets.all(rules.space(resolved_units)))

        return self._then(_Wrapper(apply))

    def offset(self, x: DpValue = dp(0), y: DpValue = dp(0)) -> Modifier:
        """Shift the child while preserving its original parent layout slot."""
        dx = require_dp(x, "offset x", signed=True)
        dy = require_dp(y, "offset y", signed=True)

        def apply(node: LayoutNode, _theme: NativeTheme) -> LayoutNode:
            offset_node = LayoutNode(
                "custom",
                [node],
                custom_layout=_OffsetLayout(dx, dy),
                width=node.width,
                height=node.height,
                min_width=node.min_width,
                max_width=node.max_width,
                min_height=node.min_height,
                max_height=node.max_height,
                weight=node.weight,
                flex_basis=node.flex_basis,
                align_self=node.align_self,
            )
            offset_node._native_offset = (dx, dy)
            return offset_node

        return self._then(_Wrapper(apply))

    def scrollable(self, axis: str = "vertical") -> Modifier:
        """Wrap content in a scroll viewport. Apply viewport sizing after this step."""
        if axis not in ("vertical", "horizontal", "both"):
            raise ValueError("axis must be vertical, horizontal or both")
        return self._then(_Wrapper(lambda node, _theme: LayoutNode.scroll(node, scroll_axis=axis)))

    # --- Drawing & Shape ---
    def foreground(self, color: int) -> Modifier:
        """Set the default text color for the current subtree."""
        resolved_color = _argb_color(color, "foreground")

        def apply(node: LayoutNode, _theme: NativeTheme) -> LayoutNode:
            pending = [node]
            while pending:
                current = pending.pop()
                if current.kind == "text":
                    current.text_color = resolved_color
                pending.extend(current.children)
            return node

        return self._then(apply)

    def background(
        self, color: int, radius: DpValue | tuple[DpValue, DpValue, DpValue, DpValue] | Shape | None = None
    ) -> Modifier:
        resolved_color = _argb_color(color, "background")
        geometry = _geometry(radius)
        return self._then(
            lambda n, _t: _set(n, background=resolved_color, **geometry)
        )

    def border(
        self,
        width: DpValue,
        color: int,
        radius: DpValue | tuple[DpValue, DpValue, DpValue, DpValue] | Shape | None = None,
    ) -> Modifier:
        resolved_width = require_dp(width, "border width")
        resolved_color = _argb_color(color, "border color")
        geometry = _geometry(radius)
        return self._then(
            lambda n, _t: _set(
                n,
                border_width=resolved_width,
                border_color=resolved_color,
                **geometry,
            )
        )

    def clip(self, radius: DpValue | tuple[DpValue, DpValue, DpValue, DpValue] | Shape = dp(0)) -> Modifier:
        scalar, corners = _corner_radius(radius)
        outline = radius.outline if isinstance(radius, Shape) else None
        return self._then(
            lambda n, _t: _set(
                n,
                text_clip=True,
                clip_children=True,
                radius=scalar,
                corner_radii=corners,
                outline=outline,
            )
        )

    def shape(self, shape: Shape) -> Modifier:
        """Apply a shape without changing the existing fill or stroke."""
        return self._then(lambda n, _t: _set(n, radius=shape.radius, corner_radii=shape.corner_radii, outline=shape.outline))

    def corner_radius(
        self,
        top_left: DpValue | tuple[DpValue, DpValue, DpValue, DpValue],
        top_right: DpValue | None = None,
        bottom_right: DpValue | None = None,
        bottom_left: DpValue | None = None,
    ) -> Modifier:
        """Set radii in top-left, top-right, bottom-right, bottom-left order."""
        value: DpValue | tuple[DpValue, DpValue, DpValue, DpValue]
        if isinstance(top_left, (tuple, list)):
            if any(item is not None for item in (top_right, bottom_right, bottom_left)):
                raise ValueError("Pass either one four-corner tuple or four radius values")
            value = top_left
        elif all(item is None for item in (top_right, bottom_right, bottom_left)):
            value = top_left
        elif all(item is not None for item in (top_right, bottom_right, bottom_left)):
            value = (
                top_left,
                cast(DpValue, top_right),
                cast(DpValue, bottom_right),
                cast(DpValue, bottom_left),
            )
        else:
            raise ValueError("Provide either one radius or all four corner radii")
        scalar, corners = _corner_radius(value)
        return self._then(lambda n, _t: _set(n, radius=scalar, corner_radii=corners, outline=None))

    # --- Visual effects ---
    def opacity(self, value: float | str) -> Modifier:
        if isinstance(value, str):
            raw = value.strip()
            if not raw.endswith("%"):
                raise ValueError("opacity string values must be percentages such as '50%'")
            try:
                amount = float(raw[:-1].strip()) / 100.0
            except ValueError:
                raise ValueError("opacity must be a valid percentage") from None
            amount = _effect_number(amount, "opacity")
        else:
            amount = _effect_number(value, "opacity")
        if amount > 1:
            raise ValueError("opacity must be between 0 and 1")
        return self._then(lambda n, _t: _set(n, opacity=amount))

    def alpha(self, value: float | str) -> Modifier:
        return self.opacity(value)

    def shadow(self, elevation: int | ShadowStyle = 1, *, color: int | None = None) -> Modifier:
        if color is not None and isinstance(elevation, ShadowStyle):
            raise ValueError("Pass color in ShadowStyle or as color, not both")
        resolved_color = 0xFF000000 if color is None else _argb_color(color, "shadow color")
        style = (
            elevation
            if isinstance(elevation, ShadowStyle)
            else ShadowStyle(elevation=elevation, color=resolved_color)
        )
        return self._then(
            lambda n, _t: _set(n, shadow_elevation=style.elevation, shadow_color=style.color)
        )

    def blur(self, sigma: DpValue) -> Modifier:
        amount = require_dp(sigma, "blur sigma")
        return self._then(lambda n, _t: _set(n, backdrop_blur=amount, clip_children=True))

    def glass(self, style: GlassStyle | None = None, **kwargs) -> Modifier:
        if style is not None and kwargs:
            raise ValueError("Pass either GlassStyle or glass keyword arguments")
        for name in ("radius", "blur", "border_width"):
            if name in kwargs:
                kwargs[name] = require_dp(kwargs[name], name)
        resolved = style if style is not None else GlassStyle(**kwargs)
        return self._then(
            lambda n, _t: _set(
                n,
                backdrop_blur=resolved.blur,
                background=resolved.tint,
                border_color=resolved.border_color,
                border_width=resolved.border_width,
                radius=resolved.radius,
                clip_children=True,
                backdrop_refraction=True,
            )
        )

    # --- Interaction & Semantics ---
    def clickable(
        self,
        on_click: Callable | None,
        *,
        enabled: bool = True,
        role: str = "button",
        label: str | None = None,
    ) -> Modifier:
        if not isinstance(enabled, bool):
            raise TypeError("enabled must be a bool")
        if on_click is not None and not callable(on_click):
            raise TypeError("on_click must be callable or None")
        if not isinstance(role, str) or not role.strip():
            raise ValueError("role must be a non-empty string")
        if label is not None and (not isinstance(label, str) or not label.strip()):
            raise ValueError("label must be a non-empty string or None")

        def apply(node: LayoutNode, _t: NativeTheme) -> LayoutNode:
            node.accessibility_role = role
            if label is not None:
                node.accessibility_label = label
            node.accessibility_disabled = not enabled
            node.on_click = on_click if enabled else None
            return node

        return self._then(apply)

    def pointer_input(
        self,
        *,
        on_down: Callable | None = None,
        on_up: Callable | None = None,
        on_cancel: Callable | None = None,
        on_move: Callable | None = None,
        on_enter: Callable | None = None,
        on_leave: Callable | None = None,
        on_wheel: Callable | None = None,
        on_double_click: Callable | None = None,
        on_long_press: Callable | None = None,
    ) -> Modifier:
        """Attach normalized pointer handlers to the modified node."""
        handlers = {
            "on_pointer_down": on_down,
            "on_pointer_up": on_up,
            "on_pointer_cancel": on_cancel,
            "on_pointer_move": on_move,
            "on_pointer_enter": on_enter,
            "on_pointer_leave": on_leave,
            "on_wheel": on_wheel,
            "on_double_click": on_double_click,
            "on_long_press": on_long_press,
        }
        for name, callback in handlers.items():
            if callback is not None and not callable(callback):
                raise TypeError(f"{name} handler must be callable or None")

        def apply(node: LayoutNode, _theme: NativeTheme) -> LayoutNode:
            for name, callback in handlers.items():
                if callback is not None:
                    setattr(node, name, callback)
            return node

        return self._then(apply)

    def focusable(
        self,
        *,
        enabled: bool = True,
        role: str = "button",
        label: str | None = None,
        on_key_down: Callable | None = None,
    ) -> Modifier:
        """Expose a custom node to keyboard focus and activation semantics."""
        if not isinstance(enabled, bool):
            raise TypeError("enabled must be a bool")
        if not isinstance(role, str) or not role.strip():
            raise ValueError("role must be a non-empty string")
        if label is not None and (not isinstance(label, str) or not label.strip()):
            raise ValueError("label must be a non-empty string or None")
        if on_key_down is not None and not callable(on_key_down):
            raise TypeError("on_key_down must be callable or None")

        def apply(node: LayoutNode, _theme: NativeTheme) -> LayoutNode:
            node.accessibility_role = role
            node.accessibility_disabled = not enabled
            if label is not None:
                node.accessibility_label = label
            if on_key_down is not None:
                node.on_key_down = on_key_down
            return node

        return self._then(apply)

    def semantics(
        self,
        *,
        role: str | None = None,
        label: str | None = None,
        hint: str | None = None,
        test_tag: str | None = None,
    ) -> Modifier:
        def apply(node: LayoutNode, _t: NativeTheme) -> LayoutNode:
            if role is not None:
                node.accessibility_role = role
            if label is not None:
                node.accessibility_label = label
            if hint is not None:
                node.accessibility_hint = hint
            if test_tag is not None:
                node.key = test_tag
            return node

        return self._then(apply)

    def apply(self, node: LayoutNode, theme: NativeTheme | None = None) -> LayoutNode:
        resolved_theme = theme or NativeTheme()
        current = node
        # Apply modifiers in chain order; later draw modifiers wrap earlier padding.
        for step in self._steps:
            current = step(current, resolved_theme)
        return current


def _argb_color(color: int, name: str) -> int:
    if type(color) is not int or not 0 <= color <= 0xFFFFFFFF:
        raise ValueError(f"{name} must be a 32-bit ARGB color")
    return color


def _effect_number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite number")
    result = float(value)
    if not isfinite(result) or result < 0:
        raise ValueError(f"{name} must be finite and non-negative")
    return result


def _geometry(radius: DpValue | tuple[DpValue, DpValue, DpValue, DpValue] | Shape | None) -> dict[str, object]:
    if radius is None:
        return {}
    scalar, corners = _corner_radius(radius)
    return dict(radius=scalar, corner_radii=corners, outline=radius.outline if isinstance(radius, Shape) else None)


def _corner_radius(
    value: DpValue | tuple[DpValue, DpValue, DpValue, DpValue] | Shape,
) -> tuple[float, tuple[float, float, float, float] | None]:
    if isinstance(value, Shape):
        return value.radius, value.corner_radii
    if isinstance(value, (tuple, list)):
        if len(value) != 4:
            raise ValueError(
                "corner radius must contain top-left, top-right, bottom-right, bottom-left"
            )
        values = tuple(require_dp(item, "corner radius") for item in value)
        return max(values), (values[0], values[1], values[2], values[3])
    resolved = require_dp(value, "corner radius")
    return resolved, None


def _dimension(value: DpValue | Percent, name: str) -> float | str:
    if isinstance(value, Percent):
        if not 0 <= value.value <= 100:
            raise ValueError(f"{name} percentage must be between 0 and 100")
        return f"{value.value:g}%"
    return require_dp(value, name)


def _nonnegative(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite non-negative number")
    amount = float(value)
    if not isfinite(amount) or amount < 0:
        raise ValueError(f"{name} must be finite and non-negative")
    return amount


def _set(node: LayoutNode, **attrs) -> LayoutNode:
    for key, value in attrs.items():
        setattr(node, key, value)
    return node


class _OffsetLayout:
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y

    @staticmethod
    def measure(children, constraints, measure_child) -> Size:
        return measure_child(children[0], constraints.loosen())

    def place(self, children, bounds: Rect) -> tuple[Rect, ...]:
        return (
            Rect(
                bounds.x + self.x,
                bounds.y + self.y,
                bounds.width,
                bounds.height,
            ),
        )
