"""Immutable, order-sensitive modifiers for native layout nodes."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Callable

from ..design_rules import LayoutRules
from ..layout import Insets, LayoutNode
from ..core.theme import NativeTheme
from ..visual_effects import GlassStyle, ShadowStyle


@dataclass(frozen=True)
class Modifier:
    """Chainable layout, drawing, input, and accessibility modifier."""

    _steps: tuple[Callable[[LayoutNode, NativeTheme], LayoutNode], ...] = ()

    def _then(self, step: Callable[[LayoutNode, NativeTheme], LayoutNode]) -> Modifier:
        return Modifier(self._steps + (step,))

    # --- Sizing ---
    def width(self, value: float) -> Modifier:
        return self._then(lambda n, _t: _set(n, width=float(value)))

    def height(self, value: float) -> Modifier:
        return self._then(lambda n, _t: _set(n, height=float(value)))

    def size(self, width: float, height: float | None = None) -> Modifier:
        h = float(width if height is None else height)
        return self._then(lambda n, _t: _set(n, width=float(width), height=h))

    def fill_max_width(self, weight: float = 1.0) -> Modifier:
        return self._then(lambda n, _t: _set(n, weight=float(weight)))

    def fill_max_size(self, weight: float = 1.0) -> Modifier:
        return self._then(lambda n, _t: _set(n, weight=float(weight)))

    # --- Spacing (Order-dependent: outer margin vs inner padding) ---
    def padding(
        self,
        all: float | Insets | None = None,
        *,
        horizontal: float = 0.0,
        vertical: float = 0.0,
    ) -> Modifier:
        def apply(node: LayoutNode, _t: NativeTheme) -> LayoutNode:
            insets = (
                all if isinstance(all, Insets)
                else Insets.all(float(all)) if all is not None
                else Insets.symmetric(horizontal=float(horizontal), vertical=float(vertical))
            )
            return LayoutNode.box(node, padding=insets)
        return self._then(apply)

    def spacing_units(self, units: float) -> Modifier:
        """Apply density-scaled padding using theme.rules.space(units)."""
        def apply(node: LayoutNode, theme: NativeTheme) -> LayoutNode:
            rules = getattr(theme, "rules", LayoutRules())
            return LayoutNode.box(node, padding=Insets.all(rules.space(units)))
        return self._then(apply)

    # --- Drawing & Shape ---
    def background(self, color: int, radius: float = 0.0) -> Modifier:
        return self._then(lambda n, _t: _set(n, background=color, radius=float(radius)))

    def border(self, width: float, color: int, radius: float = 0.0) -> Modifier:
        return self._then(
            lambda n, _t: _set(n, border_width=float(width), border_color=color, radius=float(radius))
        )

    def clip(self, radius: float = 0.0) -> Modifier:
        return self._then(lambda n, _t: _set(n, text_clip=True, radius=float(radius)))

    def opacity(self, value: float) -> Modifier:
        """Composite this node and its descendants with a shared alpha."""
        value = _effect_number(value, "opacity")
        if value > 1.0:
            raise ValueError("opacity must be between 0 and 1")
        return self._then(lambda n, _t: _set(n, opacity=value))

    def alpha(self, value: float) -> Modifier:
        """Alias for opacity(), using the conventional alpha terminology."""
        return self.opacity(value)

    def shadow(
        self, elevation: int | ShadowStyle = 1, *, color: object | None = None,
    ) -> Modifier:
        """Add a two-layer ambient/key shadow using the shared elevation model."""
        style = elevation if isinstance(elevation, ShadowStyle) else ShadowStyle(
            elevation=elevation, color=0xFF000000 if color is None else color,
        )
        if color is not None and isinstance(elevation, ShadowStyle):
            raise ValueError("Pass color either in ShadowStyle or as a keyword, not both")
        return self._then(lambda n, _t: _set(
            n, shadow_elevation=style.elevation, shadow_color=style.color,
        ))

    def blur(self, sigma: float) -> Modifier:
        """Blur the already-painted scene behind this node (backdrop blur)."""
        sigma = _effect_number(sigma, "blur sigma")
        return self._then(lambda n, _t: _set(backdrop_blur=sigma, clip_children=True))

    def glass(self, style: GlassStyle | None = None, **kwargs) -> Modifier:
        """Create a frosted-glass surface; blur gracefully degrades to tint/border."""
        if style is not None and kwargs:
            raise ValueError("Pass either a GlassStyle or glass keyword arguments")
        resolved = style or GlassStyle(**kwargs)
        return self._then(lambda n, _t: _set(
            n,
            backdrop_blur=resolved.blur,
            background=resolved.tint,
            border_color=resolved.border_color,
            border_width=resolved.border_width,
            radius=max(float(n.radius), resolved.radius),
            clip_children=True,
        ))

    # --- Interaction & Semantics ---
    def clickable(
        self,
        on_click: Callable | None,
        *,
        enabled: bool = True,
        role: str = "button",
        label: str | None = None,
    ) -> Modifier:
        def apply(node: LayoutNode, _t: NativeTheme) -> LayoutNode:
            node.accessibility_role = role
            if label is not None:
                node.accessibility_label = label
            node.accessibility_disabled = not enabled
            if enabled and on_click is not None:
                node.on_click = on_click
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
        if not isinstance(node, LayoutNode):
            raise TypeError("Modifier.apply expects a LayoutNode; use Modifier.wrap for widgets")
        resolved_theme = theme or NativeTheme()
        current = node
        # Apply modifiers in chain order; later draw modifiers wrap earlier padding.
        for step in self._steps:
            current = step(current, resolved_theme)
        return current

    def wrap(self, content: object, theme: NativeTheme | None = None) -> LayoutNode:
        """Build a widget and apply this modifier chain in one operation."""
        from ..widgets._base import _node
        return self.apply(_node(content), theme)


def _effect_number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite number")
    result = float(value)
    if not isfinite(result) or result < 0.0:
        raise ValueError(f"{name} must be finite and non-negative")
    return result


def _set(node: LayoutNode, **attrs) -> LayoutNode:
    for key, value in attrs.items():
        setattr(node, key, value)
    return node