"""Immutable, order-sensitive modifiers for native layout nodes."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Callable, cast

from core.design_rules import LayoutRules
from core.theme import NativeTheme
from layout import Alignment, Insets, LayoutNode, Rect, Size
from themes.visual_effects import GlassStyle, ShadowStyle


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

    # --- Sizing ---
    def width(self, value: float | str) -> Modifier:
        resolved = _dimension(value, "width")
        return self._then(lambda n, _t: _set(n, width=resolved))

    def height(self, value: float | str) -> Modifier:
        resolved = _dimension(value, "height")
        return self._then(lambda n, _t: _set(n, height=resolved))

    def size(self, width: float | str, height: float | str | None = None) -> Modifier:
        resolved_width = _dimension(width, "width")
        resolved_height = _dimension(width if height is None else height, "height")
        return self._then(lambda n, _t: _set(n, width=resolved_width, height=resolved_height))

    def fill_max_width(self) -> Modifier:
        """Fill the available parent width."""
        return self.width("100%")

    def fill_max_height(self) -> Modifier:
        """Fill the available parent height."""
        return self.height("100%")

    def fill_max_size(self) -> Modifier:
        """Fill both available parent dimensions."""
        return self.size("100%", "100%")

    def weight(self, value: float, *, basis: float | str | None = None) -> Modifier:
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

    def min_width(self, value: float | str) -> Modifier:
        resolved = _dimension(value, "min_width")
        return self._then(lambda n, _t: _set(n, min_width=resolved))

    def max_width(self, value: float | str) -> Modifier:
        resolved = _dimension(value, "max_width")
        return self._then(lambda n, _t: _set(n, max_width=resolved))

    def min_height(self, value: float | str) -> Modifier:
        resolved = _dimension(value, "min_height")
        return self._then(lambda n, _t: _set(n, min_height=resolved))

    def max_height(self, value: float | str) -> Modifier:
        resolved = _dimension(value, "max_height")
        return self._then(lambda n, _t: _set(n, max_height=resolved))

    # --- Spacing (Order-dependent: outer margin vs inner padding) ---
    def padding(
        self,
        all: float | Insets | None = None,
        *,
        horizontal: float = 0.0,
        vertical: float = 0.0,
        top: float | None = None,
        right: float | None = None,
        bottom: float | None = None,
        left: float | None = None,
    ) -> Modifier:
        """Add an inner inset layer; repeated calls intentionally nest."""
        if isinstance(all, Insets):
            if any(value is not None for value in (top, right, bottom, left)):
                raise ValueError("edge padding cannot be combined with an Insets value")
            insets = all
        else:
            base = _effect_number(all, "padding") if all is not None else None
            horiz = _effect_number(horizontal, "horizontal padding")
            vert = _effect_number(vertical, "vertical padding")
            insets = Insets(
                _effect_number(top, "top padding") if top is not None else (base if base is not None else vert),
                _effect_number(right, "right padding") if right is not None else (base if base is not None else horiz),
                _effect_number(bottom, "bottom padding") if bottom is not None else (base if base is not None else vert),
                _effect_number(left, "left padding") if left is not None else (base if base is not None else horiz),
            )
        return self._then(lambda node, _t: LayoutNode.box(node, padding=insets))

    def margin(
        self,
        all: float | Insets | None = None,
        *,
        horizontal: float = 0.0,
        vertical: float = 0.0,
        top: float | None = None,
        right: float | None = None,
        bottom: float | None = None,
        left: float | None = None,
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

        return self._then(apply)

    def offset(self, x: float = 0.0, y: float = 0.0) -> Modifier:
        """Shift the child while preserving its original parent layout slot."""
        dx = _finite_number(x, "offset x")
        dy = _finite_number(y, "offset y")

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

        return self._then(apply)

    def scrollable(self, axis: str = "vertical") -> Modifier:
        """Wrap content in a scroll viewport. Apply viewport sizing after this step."""
        if axis not in ("vertical", "horizontal", "both"):
            raise ValueError("axis must be vertical, horizontal or both")
        return self._then(lambda node, _theme: LayoutNode.scroll(node, scroll_axis=axis))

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
        self, color: int, radius: float | tuple[float, float, float, float] = 0.0
    ) -> Modifier:
        resolved_color = _argb_color(color, "background")
        scalar, corners = _corner_radius(radius)
        return self._then(
            lambda n, _t: _set(n, background=resolved_color, radius=scalar, corner_radii=corners)
        )

    def border(
        self,
        width: float,
        color: int,
        radius: float | tuple[float, float, float, float] = 0.0,
    ) -> Modifier:
        resolved_width = _effect_number(width, "border width")
        resolved_color = _argb_color(color, "border color")
        scalar, corners = _corner_radius(radius)
        return self._then(
            lambda n, _t: _set(
                n,
                border_width=resolved_width,
                border_color=resolved_color,
                radius=scalar,
                corner_radii=corners,
            )
        )

    def clip(self, radius: float | tuple[float, float, float, float] = 0.0) -> Modifier:
        scalar, corners = _corner_radius(radius)
        return self._then(
            lambda n, _t: _set(
                n,
                text_clip=True,
                clip_children=True,
                radius=scalar,
                corner_radii=corners,
            )
        )

    def corner_radius(
        self,
        top_left: float | tuple[float, float, float, float],
        top_right: float | None = None,
        bottom_right: float | None = None,
        bottom_left: float | None = None,
    ) -> Modifier:
        """Set radii in top-left, top-right, bottom-right, bottom-left order."""
        value: float | tuple[float, float, float, float]
        if isinstance(top_left, (tuple, list)):
            if any(item is not None for item in (top_right, bottom_right, bottom_left)):
                raise ValueError("Pass either one four-corner tuple or four radius values")
            value = top_left
        elif all(item is None for item in (top_right, bottom_right, bottom_left)):
            value = top_left
        elif all(item is not None for item in (top_right, bottom_right, bottom_left)):
            value = (
                top_left,
                cast(float, top_right),
                cast(float, bottom_right),
                cast(float, bottom_left),
            )
        else:
            raise ValueError("Provide either one radius or all four corner radii")
        scalar, corners = _corner_radius(value)
        return self._then(lambda n, _t: _set(n, radius=scalar, corner_radii=corners))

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

    def blur(self, sigma: float) -> Modifier:
        amount = _effect_number(sigma, "blur sigma")
        return self._then(lambda n, _t: _set(n, backdrop_blur=amount, clip_children=True))

    def glass(self, style: GlassStyle | None = None, **kwargs) -> Modifier:
        if style is not None and kwargs:
            raise ValueError("Pass either GlassStyle or glass keyword arguments")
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


def _corner_radius(
    value: float | tuple[float, float, float, float],
) -> tuple[float, tuple[float, float, float, float] | None]:
    if isinstance(value, (tuple, list)):
        if len(value) != 4:
            raise ValueError(
                "corner radius must contain top-left, top-right, bottom-right, bottom-left"
            )
        values = tuple(_effect_number(item, "corner radius") for item in value)
        return max(values), (values[0], values[1], values[2], values[3])
    resolved = _effect_number(value, "corner radius")
    return resolved, None


def _dimension(value: float | str, name: str) -> float | str:
    if isinstance(value, bool):
        raise TypeError(f"{name} must be a non-negative number or percentage string")
    if isinstance(value, str):
        raw = value.strip()
        if not raw.endswith("%"):
            raise ValueError(f"{name} string values must be percentages such as '50%'")
        try:
            amount = float(raw[:-1].strip())
        except ValueError:
            raise ValueError(f"{name} must be a valid percentage") from None
        if not isfinite(amount) or not 0.0 <= amount <= 100.0:
            raise ValueError(f"{name} percentage must be between 0 and 100")
        return f"{amount:g}%"
    return _nonnegative(value, name)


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


def _finite_number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite number")
    result = float(value)
    if not isfinite(result):
        raise ValueError(f"{name} must be a finite number")
    return result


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