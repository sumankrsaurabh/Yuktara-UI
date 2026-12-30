"""Layout node factories shared by the fresh component implementations."""
from __future__ import annotations

from core.typography import DEFAULT_FONT_FAMILY
from layout import Alignment, Insets, LayoutNode, MainAxisAlignment
from ._component_base import WidgetComponent


def _text_node(
    text: str,
    *,
    color: int,
    size: float = 14,
    weight: str = "normal",
    font=None,
    padding: Insets = Insets(),
    background=None,
    border_color=None,
    border_width: float = 0,
    radius: float = 0,
    width=None,
    height=None,
    align: str = "start",
    vertical_align: str = "center",
    letter_spacing: float = 0,
    wrap: bool = False,
    role: str | None = None,
    label: str | None = None,
    value: str | None = None,
    disabled: bool = False,
    selected: bool | None = None,
    on_click=None,
    key: str | None = None,
) -> LayoutNode:
    node = LayoutNode(
        "text",
        key=key,
        text=text,
        text_color=color,
        font_size=size,
        font_family=font.family if font is not None else DEFAULT_FONT_FAMILY,
        font_weight=weight,
        padding=padding,
        background=background,
        border_color=border_color,
        border_width=border_width,
        radius=radius,
        width=width,
        height=height,
        text_align=align,
        text_vertical_align=vertical_align,
        text_letter_spacing=letter_spacing,
        text_wrap=wrap,
        accessibility_role=role,
        accessibility_label=label or (text if role else None),
        accessibility_value=value,
        accessibility_disabled=disabled,
        accessibility_selected=selected,
        on_click=on_click,
    )
    return node


def _normalize_color(color: object | None) -> int | None:
    if color is None:
        return None
    if isinstance(color, bool):
        raise TypeError("Color must be an ARGB integer or hex string")
    if isinstance(color, int):
        if not 0 <= color <= 0xFFFFFFFF:
            raise ValueError(f"ARGB color integer out of range: {color!r}")
        return color if color > 0xFFFFFF else (0xFF000000 | color)
    from rendering.tree_painter import parse_color

    return parse_color(color)


def _blend_colors(base: object | None, overlay: object, alpha: float) -> int:
    """Alpha-composite `overlay` at `alpha` (0..1) over `base` ARGB color."""
    alpha = max(0.0, min(1.0, float(alpha)))
    base = _normalize_color(base)
    overlay = _normalize_color(overlay)
    if overlay is None:
        raise TypeError("overlay color must not be None")
    o_r = (overlay >> 16) & 0xFF
    o_g = (overlay >> 8) & 0xFF
    o_b = overlay & 0xFF
    if base is None:
        a = round(alpha * 255)
        return (a << 24) | (o_r << 16) | (o_g << 8) | o_b
    b_a = (base >> 24) & 0xFF
    b_r = (base >> 16) & 0xFF
    b_g = (base >> 8) & 0xFF
    b_b = base & 0xFF
    if b_a == 0:
        a = round(alpha * 255)
        return (a << 24) | (o_r << 16) | (o_g << 8) | o_b
    r = round(b_r + (o_r - b_r) * alpha)
    g = round(b_g + (o_g - b_g) * alpha)
    b = round(b_b + (o_b - b_b) * alpha)
    return (b_a << 24) | (r << 16) | (g << 8) | b


def _relative_luminance(argb: object) -> float:
    argb = _normalize_color(argb)
    if argb is None:
        raise TypeError("Color must not be None")
    r = ((argb >> 16) & 0xFF) / 255.0
    g = ((argb >> 8) & 0xFF) / 255.0
    b = (argb & 0xFF) / 255.0
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _state_colors(resting: object | None, theme, *, tint: int | None = None) -> tuple[int, int]:
    """Compute Apple/Material-3 style (hover, pressed) colors for a resting background."""
    resting = _normalize_color(resting)
    if resting is None:
        layer = tint if tint is not None else theme.primary
        return _blend_colors(None, layer, 0.08), _blend_colors(None, layer, 0.14)
    lum = _relative_luminance(resting)
    # On saturated/dark fills (e.g. primary, danger), blend toward black/white
    # subtly so text contrast remains crisp; on light surfaces, tint gently.
    if lum < 0.35:
        return _blend_colors(resting, 0xFFFFFFFF, 0.10), _blend_colors(resting, 0xFF000000, 0.14)
    layer = tint if tint is not None else theme.foreground
    return _blend_colors(resting, layer, 0.06), _blend_colors(resting, layer, 0.12)


def _lerp_color(start: object | None, end: object | None, t: float) -> int | None:
    """Linearly interpolate between two ARGB colors (treating None as transparent end)."""
    t = max(0.0, min(1.0, float(t)))
    start = _normalize_color(start)
    end = _normalize_color(end)
    if t >= 1.0:
        return end
    if t <= 0.0:
        return start
    if start is None and end is None:
        return None
    if start is None:
        e_a = (end >> 24) & 0xFF
        return (round(e_a * t) << 24) | (end & 0x00FFFFFF)
    if end is None:
        s_a = (start >> 24) & 0xFF
        return (round(s_a * (1.0 - t)) << 24) | (start & 0x00FFFFFF)
    s_a, s_r, s_g, s_b = (start >> 24) & 0xFF, (start >> 16) & 0xFF, (start >> 8) & 0xFF, start & 0xFF
    e_a, e_r, e_g, e_b = (end >> 24) & 0xFF, (end >> 16) & 0xFF, (end >> 8) & 0xFF, end & 0xFF
    a = round(s_a + (e_a - s_a) * t)
    r = round(s_r + (e_r - s_r) * t)
    g = round(s_g + (e_g - s_g) * t)
    b = round(s_b + (e_b - s_b) * t)
    return (a << 24) | (r << 16) | (g << 8) | b


def _animate_node_bg(node: LayoutNode, target: object | None, duration_s: float = 0.12) -> None:
    """Smoothly animate `node.background` toward `target` using LocalAnimationClock."""
    start = _normalize_color(node.background)
    target = _normalize_color(target)
    if start == target:
        return
    try:
        from compose.animations import LocalAnimationClock
        clock = LocalAnimationClock.current
    except Exception:
        node.background = target
        return
    prev = getattr(node, "_bg_anim_handle", None)
    if prev is not None:
        clock.cancel(prev)
    if clock.reduced_motion or duration_s <= 0:
        node.background = target
        return
    elapsed = [0.0]

    def step(dt: float) -> bool:
        elapsed[0] += max(0.0, float(dt))
        progress = min(1.0, elapsed[0] / duration_s)
        eased = 1.0 - (1.0 - progress) ** 3
        node.background = _lerp_color(start, target, eased)
        if progress >= 1.0:
            node._bg_anim_handle = None
            return False
        return True

    node._bg_anim_handle = clock.register(step)


def _animate_node_color(
    node: LayoutNode,
    attribute: str,
    target: object,
    duration_s: float = 0.14,
    *,
    on_update=None,
) -> None:
    """Interpolate an ARGB color property without changing layout."""
    start = _normalize_color(getattr(node, attribute, None))
    target = _normalize_color(target)
    if target is None:
        raise TypeError("target color must not be None")
    if start == target:
        return
    if start is None:
        setattr(node, attribute, target)
        if on_update:
            on_update(target)
        return
    try:
        from compose.animations import LocalAnimationClock
        clock = LocalAnimationClock.current
    except Exception:
        setattr(node, attribute, target)
        if on_update:
            on_update(target)
        return
    handles = getattr(node, "_color_anim_handles", None)
    if handles is None:
        handles = {}
        node._color_anim_handles = handles
    previous = handles.pop(attribute, None)
    if previous is not None:
        clock.cancel(previous)
    if clock.reduced_motion or duration_s <= 0:
        setattr(node, attribute, target)
        if on_update:
            on_update(target)
        return
    elapsed = [0.0]

    def step(dt: float) -> bool:
        elapsed[0] += max(0.0, float(dt))
        progress = min(1.0, elapsed[0] / duration_s)
        eased = 1.0 - (1.0 - progress) ** 3
        color = _lerp_color(start, target, eased)
        setattr(node, attribute, color)
        if on_update:
            on_update(color)
        if progress >= 1.0:
            handles.pop(attribute, None)
            return False
        return True

    handles[attribute] = clock.register(step)


def _animate_node_border(node: LayoutNode, target: object | None, duration_s: float = 0.14) -> None:
    """Smoothly animate `node.border_color` toward `target` using LocalAnimationClock."""
    start = _normalize_color(node.border_color)
    target = _normalize_color(target)
    if start == target:
        return
    try:
        from compose.animations import LocalAnimationClock
        clock = LocalAnimationClock.current
    except Exception:
        node.border_color = target
        return
    prev = getattr(node, "_border_anim_handle", None)
    if prev is not None:
        clock.cancel(prev)
    if clock.reduced_motion or duration_s <= 0:
        node.border_color = target
        return
    node.border_color = _lerp_color(start, target, 0.28)
    elapsed = [duration_s * 0.28]

    def step(dt: float) -> bool:
        elapsed[0] += max(0.0, float(dt))
        progress = min(1.0, elapsed[0] / duration_s)
        eased = 1.0 - (1.0 - progress) ** 3
        node.border_color = _lerp_color(start, target, eased)
        if progress >= 1.0:
            node._border_anim_handle = None
            return False
        return True

    node._border_anim_handle = clock.register(step)


def _animate_spring(
    node: LayoutNode,
    key: str,
    start: float,
    target: float,
    apply_fn,
    *,
    damping_ratio: float = 0.78,
    stiffness: float = 360.0,
) -> None:
    """Animate a scalar property on `node` with damped Apple-like spring physics."""
    if abs(target - start) < 1e-4:
        apply_fn(target)
        return
    try:
        from compose.animations import LocalAnimationClock
        clock = LocalAnimationClock.current
    except Exception:
        apply_fn(target)
        return
    handles = getattr(node, "_spring_handles", None)
    if handles is None:
        handles = {}
        node._spring_handles = handles
    velocities = getattr(node, "_spring_velocities", None)
    if velocities is None:
        velocities = {}
        node._spring_velocities = velocities
    prev = handles.pop(key, None)
    if prev is not None:
        clock.cancel(prev)
    if clock.reduced_motion:
        velocities[key] = 0.0
        apply_fn(target)
        return
    pos = [float(start)]
    vel = [float(velocities.get(key, 0.0))]
    c = 2.0 * damping_ratio * (stiffness ** 0.5)

    def step(dt: float) -> bool:
        dt = min(0.05, max(0.0, float(dt)))
        substeps = max(1, int(dt / 0.008) + 1)
        h = dt / substeps
        for _ in range(substeps):
            force = -stiffness * (pos[0] - target) - c * vel[0]
            vel[0] += force * h
            pos[0] += vel[0] * h
        velocities[key] = vel[0]
        if abs(target - pos[0]) < 0.002 and abs(vel[0]) < 0.02:
            pos[0] = target
            velocities[key] = 0.0
            handles.pop(key, None)
            apply_fn(target)
            return False
        apply_fn(pos[0])
        return True

    handles[key] = clock.register(step)


def _interactive(node: LayoutNode, theme, *, disabled=False, on_click=None, tint: int | None = None):
    node.accessibility_role = node.accessibility_role or "button"
    node.accessibility_disabled = disabled
    node.on_click = None if disabled else on_click
    node.focus_ring_color = None if disabled else theme.focus
    node.focus_ring_width = 2
    node.accessibility_actions = () if disabled else ("activate",)
    if disabled:
        return node
    resting = node.background
    hover, pressed = _state_colors(resting, theme, tint=tint)
    node.on_pointer_enter = lambda _event=None: _animate_node_bg(node, hover, 0.12)
    node.on_pointer_leave = lambda _event=None: _animate_node_bg(node, resting, 0.14)
    node.on_pointer_down = lambda _event=None: _animate_node_bg(node, pressed, 0.08)

    def pointer_up(event=None):
        pointer = getattr(event, "pointer", None)
        background = (
            resting
            if pointer is None or getattr(pointer, "source", "mouse") == "touch"
            else hover
        )
        _animate_node_bg(node, background, 0.12)

    node.on_pointer_up = pointer_up
    return node


def _box(child=None, **kwargs):
    return LayoutNode.box(child, **kwargs)


def _row(*children, **kwargs):
    kwargs.setdefault("cross_align", Alignment.CENTER)
    return LayoutNode.row(*children, **kwargs)


def _column(*children, **kwargs):
    return LayoutNode.column(*children, **kwargs)


__all__ = ["WidgetComponent", "_animate_node_bg", "_animate_node_border", "_animate_node_color", "_animate_spring", "_blend_colors", "_box", "_column", "_interactive", "_lerp_color", "_row", "_state_colors", "_text_node"]
