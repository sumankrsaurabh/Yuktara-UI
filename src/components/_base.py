"""Layout node factories shared by the fresh component implementations."""
from __future__ import annotations

from core.design_rules import TYPE_ROLES
from core.typography import DEFAULT_FONT_FAMILY
from themes._generated_design_tokens import TOKEN_MOTION_FAST, TOKEN_MOTION_INSTANT
from layout import Alignment, Insets, LayoutNode, MainAxisAlignment
from ._component_base import WidgetComponent


# Match internal labels and captions to the line boxes used by public Text.
_LINE_HEIGHTS = {TYPE_ROLES[role][0]: TYPE_ROLES[role][1]
                 for role in ("caption", "body-sm", "body", "h4", "h3", "h2", "h1", "display")}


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
        text_line_height=_LINE_HEIGHTS.get(size) if height is None else None,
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


_FEEDBACK = TOKEN_MOTION_FAST / 1000
_PRESS = TOKEN_MOTION_INSTANT / 1000


def _transition_color(node, attribute, target, duration_s, on_update=None):
    """Retarget from the current frame, even when the previous step has not run."""
    from compose.animations import LocalAnimationClock

    clock = LocalAnimationClock.current
    start = _normalize_color(getattr(node, attribute, None))
    target = _normalize_color(target)
    handles = getattr(node, "_color_anim_handles", None)
    if handles is None:
        handles = {}
        node._color_anim_handles = handles
    clock.cancel(handles.pop(attribute, None))
    if start == target:
        return

    def apply(value):
        setattr(node, attribute, value)
        if on_update is not None:
            on_update(value)

    def finish():
        handles.pop(attribute, None)
        apply(target)

    if clock.reduced_motion or duration_s <= 0:
        finish()
        return
    elapsed = 0.0

    def step(dt):
        nonlocal elapsed
        elapsed += max(0.0, dt)
        if elapsed >= duration_s:
            return False
        eased = 1 - (1 - elapsed / duration_s) ** 3
        apply(_lerp_color(start, target, eased))
        return True

    handles[attribute] = clock.register(step, on_finish=finish, requires_layout=False)


def _animate_node_bg(node: LayoutNode, target: object | None, duration_s: float = _FEEDBACK) -> None:
    _transition_color(node, "background", target, duration_s)


def _animate_node_color(node: LayoutNode, attribute: str, target: object,
                        duration_s: float = _FEEDBACK, *, on_update=None) -> None:
    if target is None:
        raise TypeError("target color must not be None")
    _transition_color(node, attribute, target, duration_s, on_update)


def _animate_node_border(node: LayoutNode, target: object | None, duration_s: float = _FEEDBACK) -> None:
    _transition_color(node, "border_color", target, duration_s)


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

    def finish():
        velocities[key] = 0.0
        handles.pop(key, None)
        apply_fn(target)

    if clock.reduced_motion or abs(target - start) < 1e-4:
        finish()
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
            return False
        apply_fn(pos[0])
        return True

    handles[key] = clock.register(step, on_finish=finish)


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
    node.on_pointer_enter = lambda _event=None: _animate_node_bg(node, hover)
    node.on_pointer_leave = lambda _event=None: _animate_node_bg(node, resting)
    node.on_pointer_down = lambda _event=None: _animate_node_bg(node, pressed, _PRESS)

    def pointer_up(event=None):
        pointer = getattr(event, "pointer", None)
        background = (
            resting
            if pointer is None or getattr(pointer, "source", "mouse") == "touch"
            else hover
        )
        _animate_node_bg(node, background)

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
