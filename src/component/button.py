"""Fresh button family: consistent shape, color, spacing, and interaction."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

from core.design_rules import inner_radius
from layout import Alignment, Insets, LayoutNode, MainAxisAlignment, Size
from ._base import (
    Component,
    _animate_node_bg,
    _blend_colors,
    _interactive,
    _relative_luminance,
    _row,
    _state_colors,
    _text_node,
)
from ._button_support import ButtonColors, ButtonInteractionSource
from ._lucide import lucide_icon_node

BUTTON_MIN_TOUCH_TARGET = 44
_HEIGHTS = {"xs": 32, "small": 36, "medium": 40, "large": 48, "xl": 56}
_ICON_SIZES = {"xs": 16, "small": 18, "medium": 20, "large": 22, "xl": 24}
_FONT_SIZES = {"xs": 12, "small": 13, "medium": 14, "large": 16, "xl": 18}
_H_PADDING = {"xs": 12, "small": 16, "medium": 18, "large": 24, "xl": 28}


def _spinner(size: float, color: int) -> LayoutNode:
    node = LayoutNode.box(width=size, height=size, intrinsic_size=Size(size, size))
    node._spinner_phase = 0.0

    def paint(renderer, target):
        b = target.bounds
        radius = min(b.width, b.height) * 0.38
        draw_circle = getattr(renderer, "draw_circle", None)
        draw_arc = getattr(renderer, "draw_arc", None)
        if callable(draw_circle):
            draw_circle(b.x + b.width / 2, b.y + b.height / 2, radius, color, stroke_width=2)
        if callable(draw_arc):
            draw_arc(
                b.x + b.width / 2,
                b.y + b.height / 2,
                radius,
                -90 + target._spinner_phase * 360,
                240,
                color,
                stroke_width=2.2,
            )

    node.paint_callback = paint
    node.accessibility_hidden = True
    node.accessibility_role = "progressbar"
    return node


@dataclass
class Button(Component):
    label: str
    on_click: Callable | None = None
    variant: str = "primary"
    size: str = "medium"
    shape: str = "pill"
    icon: str | None = None
    trailing_icon: str | None = None
    loading: bool = False
    disabled: bool = False
    enabled: bool | None = None
    selected: bool = False
    on_selected_change: Callable[[bool], None] | None = None
    selected_variant: str | None = None
    full_width: bool = False
    width: float | None = None
    min_width: float | None = None
    max_width: float | None = None
    content_padding: Insets | None = None
    minimum_touch_target: float | None = None
    elevation: int = 0
    accessibility_hint: str | None = None
    role: str = "default"
    sizing: str = "automatic"
    colors: ButtonColors | None = None
    interaction_source: ButtonInteractionSource | None = None
    gradient_colors: tuple[int, ...] | None = None

    VARIANTS = frozenset({
        "primary", "secondary", "tertiary", "outline", "ghost",
        "text", "link", "danger", "elevated", "glass", "gradient",
    })
    STYLE_ALIASES = {
        "filled": "primary",
        "tinted": "secondary",
        "outlined": "outline",
        "plain": "ghost",
        "borderless": "ghost",
        "bordered": "outline",
        "bordered_prominent": "primary",
        "destructive": "danger",
    }
    ROLES = frozenset({"default", "destructive", "cancel"})
    SIZING_MODES = frozenset({"automatic", "fitted", "flexible"})

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Button label must be non-empty")
        if not isinstance(self.variant, str):
            raise TypeError("variant must be a string")
        self.variant = self.STYLE_ALIASES.get(self.variant, self.variant)
        if self.variant not in self.VARIANTS:
            raise ValueError(f"Unsupported button variant: {self.variant!r}")
        if self.size not in _HEIGHTS:
            raise ValueError(f"Unsupported button size: {self.size!r}")
        if self.role not in self.ROLES:
            raise ValueError(f"Unsupported button role: {self.role!r}")
        if self.sizing not in self.SIZING_MODES:
            raise ValueError(f"Unsupported button sizing: {self.sizing!r}")
        if self.enabled is not None and not isinstance(self.enabled, bool):
            raise TypeError("enabled must be a bool or None")
        if self.selected_variant is not None:
            if not isinstance(self.selected_variant, str):
                raise TypeError("selected_variant must be a string or None")
            self.selected_variant = self.STYLE_ALIASES.get(
                self.selected_variant, self.selected_variant
            )
            if self.selected_variant not in self.VARIANTS:
                raise ValueError(
                    f"Unsupported selected button variant: {self.selected_variant!r}"
                )
        for name in ("disabled", "loading", "selected", "full_width"):
            if not isinstance(getattr(self, name), bool):
                raise TypeError(f"{name} must be a bool")
        if self.on_click is not None and not callable(self.on_click):
            raise TypeError("on_click must be callable or None")
        if self.on_selected_change is not None and not callable(self.on_selected_change):
            raise TypeError("on_selected_change must be callable or None")

    def build(self) -> LayoutNode:
        t = self.theme
        palette = {
            "primary": (t.primary, t.on_primary, None, 0),
            "elevated": (t.surface_container_low, t.primary, t.outline_variant, 1),
            "secondary": (t.primary_soft, t.primary, None, 0),
            "tertiary": (t.surface_container, t.foreground, None, 0),
            "outline": (t.surface, t.foreground, t.outline_variant, 1),
            "ghost": (None, t.primary, None, 0),
            "text": (None, t.primary, None, 0),
            "link": (None, t.primary, None, 0),
            "danger": (t.danger, t.on_danger, None, 0),
            "glass": (t.glass_surface, t.foreground, t.glass_border, 1),
            "gradient": (t.primary, t.on_primary, None, 0),
        }
        inactive = self.disabled or self.enabled is False or self.loading

        def style_for(selected):
            variant = self.selected_variant if selected and self.selected_variant else self.variant
            background, foreground, border, border_width = palette[variant]
            if self.role == "destructive" and variant not in {"primary", "danger"}:
                foreground = t.danger
                if background == t.primary_soft:
                    background = t.danger_soft
                if border is not None:
                    border = t.danger
            elif self.role == "destructive" and variant == "primary":
                background, foreground, border, border_width = palette["danger"]
            elif self.role == "cancel" and variant in {"ghost", "text"}:
                foreground = t.muted
            if self.colors is not None:
                if self.colors.background is not None:
                    background = self.colors.background
                if self.colors.foreground is not None:
                    foreground = self.colors.foreground
                if self.colors.border is not None:
                    border = self.colors.border
                    border_width = max(1, border_width)
            if inactive and not self.loading:
                foreground = (
                    self.colors.disabled_foreground
                    if self.colors and self.colors.disabled_foreground is not None
                    else t.disabled_text
                )
                if background is not None:
                    background = (
                        self.colors.disabled_background
                        if self.colors and self.colors.disabled_background is not None
                        else t.disabled_surface
                    )
                if border is not None:
                    border = t.border
            return background, foreground, border, border_width

        background, foreground, border, border_width = style_for(self.selected)

        height = _HEIGHTS[self.size]
        icon_size = _ICON_SIZES[self.size]
        font_size = _FONT_SIZES[self.size]
        content = []
        if self.loading:
            content.append(_spinner(icon_size, foreground))
        elif self.icon:
            content.append(lucide_icon_node(self.icon, icon_size, foreground))
        text = _text_node(
            self.label,
            color=foreground,
            size=font_size,
            weight="semibold",
            font=t.font,
            letter_spacing=0.0,
            align="center",
            vertical_align="center",
            wrap=False,
            role="button",
            label=self.label,
            disabled=inactive,
            selected=self.selected,
            key=self.key,
        )
        if not self.loading:
            content.append(text)
        if self.trailing_icon and not self.loading:
            content.append(lucide_icon_node(self.trailing_icon, icon_size, foreground))
        icon_nodes = [item for item in content if item is not text]

        pad = self.content_padding or Insets.symmetric(
            vertical=t.space_1,
            horizontal=_H_PADDING[self.size],
        )
        resting_radius = (
            height / 2
            if self.shape in {"pill", "capsule"}
            else min(t.radius_medium, height / 2)
        )
        pressed_radius = resting_radius
        if len(content) == 1 and not self.loading:
            node = text
            node.height = height
            node.padding = pad
            node.background = background
            node.radius = resting_radius
            node.border_color = border
            node.border_width = border_width
        else:
            text.accessibility_hidden = True
            node = _row(
                *content,
                spacing=t.space_2,
                width=self.width,
                height=height,
                padding=pad,
                main_align=MainAxisAlignment.CENTER,
                background=background,
                radius=resting_radius,
                border_color=border,
                border_width=border_width,
                accessibility_role="button",
                accessibility_label=self.label,
                accessibility_disabled=inactive,
                accessibility_selected=self.selected,
                accessibility_value="Loading" if self.loading else None,
                accessibility_hint=self.accessibility_hint,
                key=self.key,
            )
        if self.role == "cancel":
            node.accessibility_role_description = "cancel button"
        elif self.role == "destructive":
            node.accessibility_role_description = "destructive button"
        if self.loading and self.width is None:
            node.width = 72
        else:
            node.width = self.width
        node.min_width = self.min_width
        node.max_width = self.max_width
        node.min_height = max(height, self.minimum_touch_target or t.minimum_touch_target)
        node.fit_background_to_content = True
        node.background_min_height = height
        if self.variant == "glass" and not inactive:
            node.backdrop_blur = 16.0
        if self.variant == "gradient" and not inactive:
            grad_palette = self.gradient_colors or (t.primary, 0xFF5856D6, 0xFFAF52DE, 0xFFFF2D55)
            phase_box = [0.0]
            try:
                from compose.animations import LocalAnimationClock
                clock = LocalAnimationClock.current
                if not clock.reduced_motion:
                    def _tick_grad(dt):
                        phase_box[0] = (phase_box[0] + dt * 0.45) % 1.0
                        return True
                    clock.register(_tick_grad)
            except Exception:
                pass
            def _paint_grad(r, target):
                draw_lg = getattr(r, "draw_linear_gradient_rect", None)
                if not callable(draw_lg):
                    return
                b = target.background_bounds if target.fit_background_to_content and target.background_bounds.height > 0 else target.bounds
                n_colors = len(grad_palette)
                shift = phase_box[0] * n_colors
                shifted = []
                for idx in range(n_colors):
                    c0 = grad_palette[int(shift + idx) % n_colors]
                    c1 = grad_palette[(int(shift + idx) + 1) % n_colors]
                    frac = shift - int(shift)
                    shifted.append(_blend_colors(c0, c1, frac))
                draw_lg(b.x, b.y, b.width, b.height, tuple(shifted), radius=target.radius)
            node.paint_callback = _paint_grad
        base_elevation = (
            self.elevation if self.elevation > 0
            else (0 if inactive else (2 if self.variant in {"elevated", "glass"} else 0))
        )
        node.shadow_elevation = base_elevation
        if self.full_width or self.sizing == "flexible":
            node.weight = 1
        callback = self.on_click
        if self.on_selected_change:
            def activate(event=None):
                if inactive:
                    return
                self.selected = not self.selected
                bg, fg, brd, brd_w = style_for(self.selected)
                node.background = bg
                node.border_color = brd
                node.border_width = brd_w
                node.accessibility_selected = self.selected
                text.text_color = fg
                text.accessibility_selected = self.selected
                for icon_node in icon_nodes:
                    icon_node.text_color = fg
                self.on_selected_change(self.selected)
                if callback:
                    callback(event)
        else:
            activate = callback
        _interactive(node, t, disabled=inactive, on_click=activate, tint=foreground)
        if not inactive:
            source = self.interaction_source

            def _state_layer(resting_bg, fg, alpha):
                # M3 state layer: content ("on") color at 8% hover / 12% press over resting container.
                return _blend_colors(resting_bg, fg, alpha)

            def _on_enter(_event=None):
                resting_bg, fg, _, _ = style_for(self.selected)
                _animate_node_bg(node, _state_layer(resting_bg, fg, 0.08), 0.12)
                if self.variant == "elevated":
                    node.shadow_elevation = min(5, base_elevation + 1)
                if source is not None:
                    source.hovered = True

            def _on_leave(_event=None):
                resting_bg, _, _, _ = style_for(self.selected)
                _animate_node_bg(node, resting_bg, 0.14)
                node.radius = resting_radius
                node.shadow_elevation = base_elevation
                if source is not None:
                    source.hovered = False
                    source.pressed = False

            def _on_down(_event=None):
                resting_bg, fg, _, _ = style_for(self.selected)
                _animate_node_bg(node, _state_layer(resting_bg, fg, 0.12), 0.08)
                node.radius = pressed_radius
                if base_elevation > 0:
                    node.shadow_elevation = max(0, base_elevation - 1)
                if source is not None:
                    source.pressed = True

            def _on_up(event=None):
                pointer = getattr(event, "pointer", None)
                is_touch = getattr(pointer, "source", "mouse") == "touch"
                resting_bg, fg, _, _ = style_for(self.selected)
                target_bg = resting_bg if is_touch else _state_layer(resting_bg, fg, 0.08)
                _animate_node_bg(node, target_bg, 0.12)
                node.radius = resting_radius
                node.shadow_elevation = (
                    min(5, base_elevation + 1) if (self.variant == "elevated" and not is_touch)
                    else base_elevation
                )
                if source is not None:
                    source.pressed = False

            node.on_pointer_enter = _on_enter
            node.on_pointer_leave = _on_leave
            node.on_pointer_down = _on_down
            node.on_pointer_up = _on_up
            if source is not None:
                node.on_focus = lambda _e=None: setattr(source, "focused", True)
                node.on_blur = lambda _e=None: setattr(source, "focused", False)
        return self.apply_modifier(node)


@dataclass
class IconButton(Component):
    icon: str
    label: str
    on_click: Callable | None = None
    variant: str = "standard"
    disabled: bool = False
    shape: str = "circular"
    size: str = "medium"
    icon_size: float | None = None
    minimum_touch_target: float = 44
    selected: bool = False
    selected_variant: str = "filled"
    on_selected_change: Callable[[bool], None] | None = None
    role: str | None = None
    loading: bool = False
    accessibility_hint: str | None = None

    def build(self) -> LayoutNode:
        t = self.theme
        valid_variants = {"standard", "plain", "ghost", "filled", "tonal", "tinted", "outlined", "elevated", "glass"}
        if self.variant not in valid_variants:
            raise ValueError(f"Unsupported IconButton variant: {self.variant!r}")
        if self.size not in _HEIGHTS:
            raise ValueError(f"Unsupported IconButton size: {self.size!r}")
        inactive = self.disabled or self.loading
        visual_sizes = {"xs": 32, "small": 36, "medium": 40, "large": 44}
        visual_size = visual_sizes[self.size]
        target = max(visual_size, self.minimum_touch_target)
        resolved_icon_size = self.icon_size if self.icon_size is not None else _ICON_SIZES[self.size] + 2

        def _style_for(is_selected: bool):
            active_variant = self.selected_variant if is_selected else self.variant
            if active_variant == "tinted":
                active_variant = "tonal"
            if self.role == "destructive":
                if active_variant in {"plain", "ghost", "standard"}:
                    return None, t.danger, None, 0
                if active_variant == "tonal":
                    return t.danger_soft, t.danger, None, 0
                if active_variant == "outlined":
                    return t.surface, t.danger, t.danger, 1
                return t.danger, t.on_danger, None, 0
            styles = {
                "standard": (None, t.foreground, None, 0),
                "plain": (None, t.primary, None, 0),
                "ghost": (None, t.primary, None, 0),
                "filled": (t.primary, t.on_primary, None, 0),
                "tonal": (t.primary_soft, t.primary, None, 0),
                "outlined": (t.surface, t.foreground, t.outline_variant, 1),
                "elevated": (t.surface, t.primary, None, 0),
                "glass": (t.glass_surface, t.foreground, t.glass_border, 1),
            }
            bg, fg, brd, brd_w = styles[active_variant]
            if inactive:
                fg = t.disabled_text
                bg = t.disabled_surface if bg is not None else None
                brd = t.border if brd is not None else None
            return bg, fg, brd, brd_w

        background, foreground, border, border_width = _style_for(self.selected)
        radius = target / 2 if self.shape in {"pill", "circular", "capsule"} else min(t.radius_medium, target / 2)
        state = {"fg": foreground, "selected": self.selected}

        def _paint(renderer, target_node):
            if self.loading:
                spinner = _spinner(resolved_icon_size, state["fg"])
                spinner.bounds = target_node.bounds
                if callable(spinner.paint_callback):
                    spinner.paint_callback(renderer, target_node)
                return
            paint_icon(renderer, self.icon, target_node.bounds, state["fg"], resolved_icon_size)

        node = LayoutNode.box(
            width=target,
            height=target,
            min_width=target,
            min_height=target,
            background=background,
            radius=radius,
            border_color=border,
            border_width=border_width,
            key=self.key,
            paint_callback=_paint,
            accessibility_role="button",
            accessibility_label=self.label,
            accessibility_disabled=inactive,
            accessibility_selected=self.selected if self.on_selected_change is not None else None,
            accessibility_value="Loading" if self.loading else None,
            accessibility_hint=self.accessibility_hint,
        )
        if self.variant == "glass" and not inactive:
            node.backdrop_blur = 16.0
        base_elevation = 0 if inactive else (2 if self.variant in {"elevated", "glass"} else (1 if self.variant == "filled" else 0))
        node.shadow_elevation = base_elevation

        callback = self.on_click
        if self.on_selected_change is not None:
            def activate(event=None):
                if inactive:
                    return
                self.selected = not self.selected
                state["selected"] = self.selected
                bg, fg, brd, brd_w = _style_for(self.selected)
                state["fg"] = fg
                node.background = bg
                node.border_color = brd
                node.border_width = brd_w
                node.accessibility_selected = self.selected
                self.on_selected_change(self.selected)
                if callback:
                    callback(event)
        else:
            activate = callback

        _interactive(node, t, disabled=inactive, on_click=activate, tint=foreground)
        if not inactive:
            def _enter(_e=None):
                bg, fg, _, _ = _style_for(state["selected"])
                hover, _ = _state_colors(bg, t, tint=fg)
                _animate_node_bg(node, hover, 0.12)
                if self.variant in {"elevated", "filled"}:
                    node.shadow_elevation = min(4, base_elevation + 1)

            def _leave(_e=None):
                bg, _, _, _ = _style_for(state["selected"])
                _animate_node_bg(node, bg, 0.14)
                node.shadow_elevation = base_elevation

            def _down(_e=None):
                bg, fg, _, _ = _style_for(state["selected"])
                _, pressed = _state_colors(bg, t, tint=fg)
                _animate_node_bg(node, pressed, 0.08)
                if base_elevation > 0:
                    node.shadow_elevation = max(0, base_elevation - 1)

            def _up(e=None):
                pointer = getattr(e, "pointer", None)
                bg, fg, _, _ = _style_for(state["selected"])
                hover, _ = _state_colors(bg, t, tint=fg)
                target_bg = bg if getattr(pointer, "source", "mouse") == "touch" else hover
                _animate_node_bg(node, target_bg, 0.12)
                node.shadow_elevation = base_elevation

            node.on_pointer_enter = _enter
            node.on_pointer_leave = _leave
            node.on_pointer_down = _down
            node.on_pointer_up = _up

        return self.apply_modifier(node)


def paint_icon(renderer, icon: str, bounds, color: int, size: float = 22) -> None:
    from ._lucide import paint_lucide_icon
    paint_lucide_icon(renderer, icon, bounds, color, size)


@dataclass
class ToggleButton(Component):
    label: str
    selected: bool = False
    on_change: Callable[[bool], None] | None = None
    variant: str = "outline"
    icon: str | None = None
    disabled: bool = False

    def build(self):
        return Button(
            label=self.label,
            variant=self.variant,
            icon=self.icon,
            selected=self.selected,
            selected_variant="primary",
            disabled=self.disabled,
            on_selected_change=self._changed,
            theme=self.theme,
            key=self.key,
        ).build()

    def _changed(self, selected):
        self.selected = selected
        if self.on_change:
            self.on_change(selected)


@dataclass
class SplitButton(Component):
    label: str
    on_click: Callable | None = None
    on_menu_click: Callable | None = None
    menu_label: str = "More actions"
    menu_items: Sequence[tuple[str, Callable | None]] = ()
    variant: str = "primary"
    disabled: bool = False
    icon: str | None = None

    def build(self):
        t = self.theme
        if any(
            not isinstance(item, tuple)
            or len(item) != 2
            or not isinstance(item[0], str)
            or not item[0].strip()
            or (item[1] is not None and not callable(item[1]))
            for item in self.menu_items
        ):
            raise ValueError("menu_items must contain (label, callback) pairs")
        self._overlays = None
        self._menu_handle = None
        self._menu_animation_handle = None
        self._menu_animation_clock = None
        self._menu_entry = None
        self._menu_node = None
        self._menu_expanded = False
        self._menu_hovered = False
        variant = Button.STYLE_ALIASES.get(self.variant, self.variant)
        primary = LinkButton(self.label, icon=self.icon, on_click=self.on_click, variant=self.variant,
                             disabled=self.disabled, theme=t).build()
        menu_component = IconButton(
            "chevron-down",
            self.menu_label,
            on_click=self._open_menu,
            variant="filled" if variant == "primary" else "outlined",
            minimum_touch_target=48,
            disabled=self.disabled,
            theme=t,
        )
        menu = menu_component.build()
        from compose.composition_local import LocalOverlayManager
        self._overlays = LocalOverlayManager.current
        visual_height = _HEIGHTS["medium"]
        segment_height = max(
            float(visual_height),
            float(t.minimum_touch_target),
            float(primary.min_height or 0),
        )
        menu.height = segment_height
        menu.min_height = segment_height
        menu.min_width = segment_height
        menu.width = segment_height
        menu.fit_background_to_content = True
        menu.background_min_height = visual_height
        primary.height = visual_height
        primary.min_height = segment_height
        primary_background = primary.background
        outer_radius = visual_height / 2
        primary.fit_background_to_content = True
        primary.background_min_height = visual_height
        menu.background = primary_background
        menu.border_color = primary.border_color
        menu.border_width = primary.border_width
        self._menu_base_background = menu.background
        self._menu_base_border = menu.border_color
        self._menu_base_border_width = menu.border_width
        self._menu_foreground = (
            t.on_primary if variant == "primary" else t.foreground
        )
        self._menu_component = menu_component
        menu.shadow_elevation = 0
        primary.shadow_elevation = 0
        primary.radius = outer_radius
        primary.corner_radii = (outer_radius, 0.0, 0.0, outer_radius)
        menu.radius = outer_radius
        menu.corner_radii = (0.0, outer_radius, outer_radius, 0.0)
        if not self.disabled:
            on_enter = menu.on_pointer_enter
            on_leave = menu.on_pointer_leave

            def _menu_enter(event=None):
                self._menu_hovered = True
                if callable(on_enter):
                    on_enter(event)
                self._apply_menu_surface()

            def _menu_leave(event=None):
                self._menu_hovered = False
                if callable(on_leave):
                    on_leave(event)
                self._apply_menu_surface()

            menu.on_pointer_enter = _menu_enter
            menu.on_pointer_leave = _menu_leave
        root = _row(primary, menu, spacing=4, radius=0,
                    key=self.key,
                    accessibility_role="group", accessibility_label=self.label)
        root.min_height = segment_height
        menu.accessibility_expanded = False
        self._menu_trigger = menu
        self._built_root = root
        return self.apply_modifier(root)

    def _close_menu(self, reason="selected"):
        if self._menu_handle is None:
            return
        self._set_menu_expanded(False)
        self._animate_menu_transition(False, reason=reason)

    def _set_menu_expanded(self, expanded):
        self._menu_expanded = expanded
        trigger = getattr(self, "_menu_trigger", None)
        if trigger is not None:
            trigger.accessibility_expanded = expanded
        menu_component = getattr(self, "_menu_component", None)
        if menu_component is not None:
            menu_component.icon = "chevron-up" if expanded else "chevron-down"
        self._apply_menu_surface()

    def _apply_menu_surface(self):
        menu_node = getattr(self, "_menu_trigger", None)
        if menu_node is None or self.disabled:
            return
        if self._menu_expanded:
            if self._menu_base_background is None:
                resting_background = self.theme.primary_soft
            else:
                layer = (
                    self.theme.on_primary
                    if _relative_luminance(self._menu_base_background) < 0.60
                    else self.theme.primary
                )
                resting_background = _blend_colors(
                    self._menu_base_background, layer, 0.14
                )
            menu_node.border_color = (
                self._menu_base_border
                if self._menu_base_border is not None
                else self.theme.primary
            )
            menu_node.border_width = max(1.0, self._menu_base_border_width)
        else:
            resting_background = self._menu_base_background
            menu_node.border_color = self._menu_base_border
            menu_node.border_width = self._menu_base_border_width
        target_background = resting_background
        if self._menu_hovered:
            target_background = (
                _state_colors(
                    resting_background,
                    self.theme,
                    tint=self._menu_foreground,
                )[0]
                if resting_background is not None
                else self.theme.primary_soft
            )
        _animate_node_bg(menu_node, target_background, 0.14)

    def _animate_menu_transition(self, opening, *, reason="toggle"):
        from compose.animations import LocalAnimationClock

        overlays = self._overlays
        handle = self._menu_handle
        entry = self._menu_entry
        menu = self._menu_node
        if overlays is None or handle is None or entry is None or menu is None:
            return
        clock = self._menu_animation_clock or LocalAnimationClock.current
        previous = self._menu_animation_handle
        if previous is not None:
            clock.cancel(previous)
            self._menu_animation_handle = None
            self._menu_animation_clock = None

        start_opacity = menu.opacity
        start_position = entry.position or self._menu_target_position
        target_opacity = 1.0 if opening else 0.0
        target_y = (
            self._menu_target_position[1]
            if opening
            else self._menu_target_position[1] + 6.0
        )

        def finish():
            menu.opacity = target_opacity
            entry.position = (self._menu_target_position[0], target_y)
            self._menu_animation_handle = None
            self._menu_animation_clock = None
            if not opening and self._menu_handle == handle:
                overlays.dismiss(handle, reason=reason)

        if clock.reduced_motion:
            finish()
            return

        elapsed = [0.0]
        duration = 0.18

        def step(delta):
            elapsed[0] = min(duration, elapsed[0] + max(0.0, float(delta)))
            progress = elapsed[0] / duration
            eased = 1.0 - (1.0 - progress) ** 3
            menu.opacity = start_opacity + (target_opacity - start_opacity) * eased
            entry.position = (
                self._menu_target_position[0],
                start_position[1] + (target_y - start_position[1]) * eased,
            )
            return progress < 1.0

        self._menu_animation_clock = clock
        self._menu_animation_handle = clock.register(step, on_finish=finish)

    def _on_menu_dismiss(self, _reason=None):
        animation = self._menu_animation_handle
        clock = self._menu_animation_clock
        if animation is not None and clock is not None:
            clock.cancel(animation)
        self._menu_animation_handle = None
        self._menu_animation_clock = None
        self._menu_handle = None
        self._menu_entry = None
        self._menu_node = None
        self._set_menu_expanded(False)

    def _open_menu(self, event=None):
        if self.disabled:
            return
        if not self.menu_items:
            if self.on_menu_click is not None:
                self.on_menu_click(event)
            return
        if self._menu_handle is not None:
            if self._menu_expanded:
                self._close_menu("toggle")
            else:
                self._set_menu_expanded(True)
                self._animate_menu_transition(True)
            return
        from compose.composition_local import LocalOverlayManager
        from .dropdown import MenuItem

        overlays = LocalOverlayManager.current or self._overlays
        trigger = getattr(self, "_menu_trigger", None)
        if overlays is None or trigger is None:
            if self.on_menu_click is not None:
                self.on_menu_click(event)
            return

        padding = self.theme.space_1 + 2
        menu_radius = self.theme.radius_large
        item_radius = inner_radius(menu_radius, padding, minimum=self.theme.radius_small)
        items = []
        for label, callback in self.menu_items:
            def activate(menu_event=None, action=callback):
                self._close_menu()
                if action is not None:
                    action(menu_event)

            items.append(
                MenuItem(
                    label=label,
                    on_click=activate,
                    radius=item_radius,
                    theme=self.theme,
                ).build()
            )
        menu_width = max(180.0, max(len(label) for label, _ in self.menu_items) * self.theme.type_body_medium * 0.62 + 48)
        menu = LayoutNode.column(
            *items,
            spacing=2,
            width=menu_width,
            padding=Insets.all(padding),
            background=self.theme.glass_surface,
            border_color=self.theme.glass_border,
            border_width=1,
            radius=menu_radius,
            accessibility_role="menu",
            accessibility_label=f"{self.label} options",
        )
        menu.backdrop_blur = 20.0
        menu.shadow_elevation = 3
        self._menu_node = menu
        self._set_menu_expanded(True)
        x, y = (
            max(0.0, trigger.bounds.right - menu_width),
            trigger.bounds.bottom + 6.0,
        )
        self._menu_target_position = (x, y)
        from compose.animations import LocalAnimationClock
        clock = LocalAnimationClock.current
        menu.opacity = 1.0 if clock.reduced_motion else 0.0
        position = (
            x,
            y if clock.reduced_motion else y - 8.0,
        )
        self._menu_handle = overlays.show_popover(
            menu,
            anchor=trigger,
            placement="bottom",
            position=position,
            on_dismiss=self._on_menu_dismiss,
        )
        self._menu_entry = next(
            entry for entry in overlays.entries if entry.handle == self._menu_handle
        )
        if not clock.reduced_motion:
            self._animate_menu_transition(True)
        if self.on_menu_click is not None:
            self.on_menu_click(event)


@dataclass
class FloatingActionButton(Component):
    label: str
    icon: str | None = "plus"
    on_click: Callable | None = None
    size: str = "regular"
    extended: bool = False
    disabled: bool = False

    def build(self):
        t = self.theme
        diameter = {"small": 48, "regular": 56, "large": 96}[self.size]
        if self.extended:
            return Button(self.label, on_click=self.on_click, icon=self.icon,
                          size="large" if self.size == "large" else "medium",
                          elevation=0 if self.disabled else 2,
                          disabled=self.disabled, theme=t, key=self.key).build()
        if not self.icon:
            raise ValueError("a circular floating action button needs an icon")
        fg = t.disabled_text if self.disabled else t.on_primary
        circle_radius = diameter / 2
        node = LayoutNode.box(width=diameter, height=diameter,
                              min_width=diameter, min_height=diameter,
                              background=t.disabled_surface if self.disabled else t.primary,
                              radius=circle_radius, key=self.key,
                              paint_callback=lambda renderer, target: paint_icon(
                                  renderer, self.icon, target.bounds, fg, 28 if self.size == "large" else 24),
                              accessibility_role="button",
                              accessibility_label=self.label,
                              accessibility_disabled=self.disabled)
        if not self.disabled:
            node.shadow_elevation = 2
        _interactive(node, t, disabled=self.disabled, on_click=self.on_click)
        if not self.disabled:
            orig_enter = node.on_pointer_enter
            orig_leave = node.on_pointer_leave
            orig_down = node.on_pointer_down
            orig_up = node.on_pointer_up
            node.on_pointer_enter = lambda e=None: (orig_enter(e), setattr(node, "shadow_elevation", 3))
            node.on_pointer_leave = lambda e=None: (orig_leave(e), setattr(node, "shadow_elevation", 2))
            node.on_pointer_down = lambda e=None: (orig_down(e), setattr(node, "shadow_elevation", 1))
            node.on_pointer_up = lambda e=None: (orig_up(e), setattr(node, "shadow_elevation", 3))
        return self.apply_modifier(node)


@dataclass
class LoadingButton(Button):
    loading: bool = True


@dataclass
class LinkButton(Button):
    variant: str = "link"


@dataclass
class CloseButton(IconButton):
    icon: str = "x"
    label: str = "Close"
    shape: str = "rounded"


@dataclass
class BackButton(IconButton):
    icon: str = "arrow-left"
    label: str = "Back"
    variant: str = "standard"


@dataclass
class OverflowButton(IconButton):
    icon: str = "ellipsis"
    label: str = "More actions"
    variant: str = "standard"


@dataclass
class MediaButton(IconButton):
    icon: str = "play"
    label: str = "Play"
    variant: str = "filled"


@dataclass
class ExpandButton(IconButton):
    expanded: bool = False
    icon: str = "chevron-down"
    label: str = "Expand"

    def build(self):
        self.icon = "chevron-up" if self.expanded else "chevron-down"
        return super().build()


@dataclass
class ButtonGroup(Component):
    buttons: tuple[Button, ...] = ()
    connected: bool = False

    def build(self):
        t = self.theme
        nodes = [button.build() for button in self.buttons]
        if not self.connected:
            return self.apply_modifier(_row(*nodes, spacing=t.space_2, key=self.key,
                        accessibility_role="group", accessibility_label="Actions"))
        outer_r = t.radius_large
        pad = 2.0
        inner_r = inner_radius(outer_r, pad, minimum=t.radius_small)
        grouped = []
        for idx, item in enumerate(nodes):
            item.shadow_elevation = 0
            item.radius = inner_r
            if idx > 0:
                grouped.append(LayoutNode.box(width=1, height=22, background=t.outline_variant))
            grouped.append(item)
        root = _row(*grouped, spacing=0, padding=Insets.all(pad),
                    background=t.surface_container_low,
                    border_color=t.outline_variant, border_width=1,
                    radius=outer_r, key=self.key,
                    accessibility_role="group", accessibility_label="Actions")
        return self.apply_modifier(root)


__all__ = [
    "BackButton", "Button", "ButtonGroup", "CloseButton", "ExpandButton",
    "FloatingActionButton", "IconButton", "LinkButton", "LoadingButton",
    "MediaButton", "OverflowButton", "SplitButton", "ToggleButton",
]
