"""Selection controls: Checkbox, Switch, RadioGroup, SegmentedControl and Slider."""
from __future__ import annotations

from ..composition_local import LocalTheme

from dataclasses import dataclass, field
from math import isfinite
from typing import Callable, Sequence

from ..design_rules import LayoutRules
from ..layout import Alignment, Insets, LayoutNode, Size
from ..theme import NativeTheme
from ..compose.animations import AnimationClock, LocalAnimationClock
from ._base import _text_node
from ._lucide import lucide_svg
from ._keycodes import (
    _ACTIVATE_KEYS,
    _KEY_DOWN,
    _KEY_END,
    _KEY_HOME,
    _KEY_LEFT,
    _KEY_PAGE_DOWN,
    _KEY_PAGE_UP,
    _KEY_RIGHT,
    _KEY_UP,
    _unmodified,
)

_SLIDER_TRACK_INSET = 12.0
_SLIDER_THUMB_DIAMETER = 18.0


def _rules(theme: NativeTheme) -> LayoutRules:
    return getattr(theme, "rules", LayoutRules())


def _finite_number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite number")
    result = float(value)
    if not isfinite(result):
        raise ValueError(f"{name} must be a finite number")
    return result


@dataclass
class _SliderInteraction:
    dragging: bool = False
    thumb_scale: float = 1.0
    animation_handle: int | None = None
    animation_elapsed: float = 0.0
    animation_start: float = 1.0
    animation_target: float = 1.0


def _attach_activate_key(node: LayoutNode, callback: Callable[[], None] | None) -> None:
    if callback is None:
        return

    def key_down(event) -> bool:
        key = getattr(event, "key", None)
        code = getattr(key, "keycode", key)
        mod = int(getattr(key, "mod", getattr(event, "mod", 0)) or 0)
        if code in _ACTIVATE_KEYS and _unmodified(mod):
            callback()
            return True
        return False

    node.on_key_down = key_down


@dataclass
class Checkbox:
    label: str
    checked: bool = False
    on_change: Callable[[bool], None] | None = None
    disabled: bool = False
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Checkbox label must be a non-empty string")
        if not isinstance(self.checked, bool) or not isinstance(self.disabled, bool):
            raise TypeError("Checkbox checked and disabled must be booleans")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("on_change must be callable")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        self._built_node: LayoutNode | None = None

    def build(self) -> LayoutNode:
        rules = _rules(self.theme)
        control_height = max(
            rules.control_height("medium"),
            self.theme.control_height_medium,
            self.theme.minimum_touch_target,
        )
        indicator = LayoutNode.box(
            width=20,
            height=20,
            intrinsic_size=Size(20, 20),
        )
        indicator.paint_callback = self._paint_indicator
        label = _text_node(
            self.label,
            color=self.theme.disabled_text if self.disabled else self.theme.foreground,
            size=self.theme.type_body_medium,
            font=self.theme.font,
        )
        node = LayoutNode.row(
            indicator,
            label,
            spacing=rules.space(2),
            cross_align=Alignment.CENTER,
            min_height=control_height,
            key=self.key,
            accessibility_role="checkbox",
            accessibility_label=self.label,
            accessibility_checked=self.checked,
            accessibility_disabled=self.disabled,
            accessibility_hint="Toggle checkbox",
            accessibility_actions=(("activate",) if not self.disabled else ()),
            on_click=None if self.disabled else self._toggle,
        )
        node.focus_ring_color = None if self.disabled else self.theme.focus
        node.focus_ring_width = 2
        if not self.disabled:
            _attach_activate_key(node, self._toggle)
        self._built_node = node
        return node

    def _paint_indicator(self, renderer, node: LayoutNode) -> None:
        bounds = node.bounds
        inset = 1.0
        radius = self.theme.radius_extra_small
        if self.checked:
            renderer.draw_rect(
                bounds.x + inset,
                bounds.y + inset,
                bounds.width - inset * 2,
                bounds.height - inset * 2,
                self.theme.disabled_text if self.disabled else self.theme.primary,
                radius=radius,
            )
            draw_line = getattr(renderer, "draw_line", None)
            draw_svg = getattr(renderer, "draw_svg", None)
            if not self.disabled and callable(draw_svg):
                draw_svg(
                    lucide_svg("check"),
                    bounds.x + 2.0,
                    bounds.y + 2.0,
                    bounds.width - 4.0,
                    bounds.height - 4.0,
                    color=self.theme.on_primary,
                )
            elif not self.disabled and callable(draw_line):
                draw_line(
                    bounds.x + 5.0, bounds.y + 10.0,
                    bounds.x + 8.5, bounds.y + 13.0,
                    self.theme.on_primary, stroke_width=2.0,
                )
                draw_line(
                    bounds.x + 8.5, bounds.y + 13.0,
                    bounds.x + 15.0, bounds.y + 6.5,
                    self.theme.on_primary, stroke_width=2.0,
                )
            return
        renderer.draw_rect(
            bounds.x + inset,
            bounds.y + inset,
            bounds.width - inset * 2,
            bounds.height - inset * 2,
            self.theme.disabled_surface if self.disabled else self.theme.surface,
            radius=radius,
        )
        draw_stroke = getattr(renderer, "draw_stroke_rect", None)
        if callable(draw_stroke):
            draw_stroke(
                bounds.x + inset,
                bounds.y + inset,
                bounds.width - inset * 2,
                bounds.height - inset * 2,
                self.theme.disabled_text if self.disabled else self.theme.outline,
                stroke_width=1.5,
                radius=radius,
            )

    def _toggle(self, _event=None) -> None:
        if self.disabled:
            return
        self.checked = not self.checked
        if self._built_node is not None:
            self._built_node.accessibility_checked = self.checked
        if self.on_change is not None:
            self.on_change(self.checked)


@dataclass
class Switch:
    label: str
    checked: bool = False
    on_change: Callable[[bool], None] | None = None
    disabled: bool = False
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Switch label must be a non-empty string")
        if not isinstance(self.checked, bool) or not isinstance(self.disabled, bool):
            raise TypeError("Switch checked and disabled must be booleans")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("on_change must be callable")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        self._track_node: LayoutNode | None = None
        self._target_node: LayoutNode | None = None
        self._animation_clock: AnimationClock = LocalAnimationClock.current
        self._animation_handle: int | None = None
        self._animation_elapsed = 0.0
        self._animation_start = float(self.checked)
        self._animation_target = float(self.checked)
        self._position = float(self.checked)

    def _toggle(self, _event=None) -> None:
        if self.disabled:
            return
        self.checked = not self.checked
        self._animate_position(float(self.checked))
        if self._target_node is not None:
            self._target_node.accessibility_checked = self.checked
        if self.on_change is not None:
            self.on_change(self.checked)

    def _animate_position(self, target: float) -> None:
        self._animation_clock.cancel(self._animation_handle)
        self._animation_handle = None
        self._animation_start = self._position
        self._animation_target = target
        self._animation_elapsed = 0.0
        duration = 0.15

        def step(dt: float) -> bool:
            self._animation_elapsed = min(duration, self._animation_elapsed + dt)
            progress = self._animation_elapsed / duration
            eased = 1.0 - (1.0 - progress) ** 3
            self._position = self._animation_start + (
                self._animation_target - self._animation_start
            ) * eased
            if progress >= 1.0:
                self._position = self._animation_target
                self._animation_handle = None
                return False
            return True

        self._animation_handle = self._animation_clock.register(step)

    def _paint_track(self, renderer, node: LayoutNode) -> None:
        draw_rect = getattr(renderer, "draw_rect", None)
        if not callable(draw_rect):
            return
        bounds = node.bounds
        position = min(1.0, max(0.0, self._position))
        if self.disabled:
            color = self.theme.disabled_surface
        else:
            start, end = self.theme.border, self.theme.primary
            channels = tuple(
                round(((start >> shift) & 0xFF) * (1 - position)
                      + ((end >> shift) & 0xFF) * position)
                for shift in (24, 16, 8, 0)
            )
            color = (
                channels[0] << 24
                | channels[1] << 16
                | channels[2] << 8
                | channels[3]
            )
        draw_rect(
            bounds.x,
            bounds.y,
            bounds.width,
            bounds.height,
            color,
            radius=self.theme.radius_pill,
        )
        knob_size = 18.0
        inset = 4.0
        knob_x = bounds.x + inset + (bounds.width - knob_size - inset * 2) * position
        knob_y = bounds.y + (bounds.height - knob_size) / 2
        draw_rect(
            knob_x,
            knob_y,
            knob_size,
            knob_size,
            self.theme.surface_container_lowest,
            radius=self.theme.radius_pill,
        )

    def build(self) -> LayoutNode:
        t = self.theme
        r = _rules(t)
        self._animation_clock = LocalAnimationClock.current
        self._position = float(self.checked)
        track_visual = LayoutNode.box(
            width=42,
            height=26,
            radius=t.radius_pill,
        )
        track_visual.paint_callback = self._paint_track
        track = LayoutNode.box(
            track_visual,
            width=48,
            height=48,
            align=Alignment.CENTER,
            on_click=None if self.disabled else self._toggle,
            accessibility_role="switch",
            accessibility_label=self.label,
            accessibility_checked=self.checked,
            accessibility_disabled=self.disabled,
            accessibility_actions=(("activate",) if not self.disabled else ()),
        )
        track.focus_ring_color = None if self.disabled else t.focus
        track.focus_ring_width = 2
        track.accessibility_hint = "Toggle setting"
        if not self.disabled:
            _attach_activate_key(track, self._toggle)
        caption = _text_node(
            self.label,
            color=t.disabled_text if self.disabled else t.foreground,
            size=t.type_body_medium,
            font=t.font,
            role="text",
            label=self.label,
            on_click=None if self.disabled else self._toggle,
        )
        self._track_node = track_visual
        self._target_node = track
        root = LayoutNode.row(
            track,
            caption,
            spacing=r.space(2),
            cross_align=Alignment.CENTER,
            min_height=max(r.control_height("medium"), t.control_height_medium),
            key=self.key,
            accessibility_role="group",
            accessibility_label=self.label,
        )
        return root


@dataclass
class Slider:
    """Accessible single-value slider supporting pointer drag and arrow keys."""
    value: float = 0
    minimum: float = 0
    maximum: float = 100
    step: float = 1
    width: float = 240
    disabled: bool = False
    on_change: Callable[[float], None] | None = None
    label: str = "Value"
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        object.__setattr__(self, "value", _finite_number(self.value, "Slider value"))
        object.__setattr__(self, "minimum", _finite_number(self.minimum, "Slider minimum"))
        object.__setattr__(self, "maximum", _finite_number(self.maximum, "Slider maximum"))
        object.__setattr__(self, "step", _finite_number(self.step, "Slider step"))
        object.__setattr__(self, "width", _finite_number(self.width, "Slider width"))
        if self.maximum <= self.minimum:
            raise ValueError("Slider maximum must be greater than minimum")
        if self.step <= 0 or self.width <= 32:
            raise ValueError("Slider step must be positive and width must exceed 32")
        if not self.minimum <= self.value <= self.maximum:
            raise ValueError("Slider value must be within minimum and maximum")
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Slider label must be a non-empty string")
        if not isinstance(self.disabled, bool):
            raise TypeError("Slider disabled must be a boolean")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("on_change must be callable")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        self._node: LayoutNode | None = None
        self._animation_clock: AnimationClock = LocalAnimationClock.current
        self._initial_interaction = _SliderInteraction()

    @property
    def _interaction(self):
        if self._node is not None and self._node._slider_interaction_state is not None:
            return self._node._slider_interaction_state
        return self._initial_interaction

    @property
    def _dragging(self) -> bool:
        return self._interaction.dragging

    @property
    def _thumb_scale(self) -> float:
        return self._interaction.thumb_scale

    @property
    def percentage(self) -> float:
        return (self.value - self.minimum) / (self.maximum - self.minimum)

    def _set_value(self, value: float) -> bool:
        if self.disabled:
            return False
        clamped = min(self.maximum, max(self.minimum, value))
        steps = round((clamped - self.minimum) / self.step)
        snapped = round(self.minimum + steps * self.step, 10)
        snapped = min(self.maximum, max(self.minimum, snapped))
        if snapped == self.value:
            return False
        self.value = snapped
        if self._node is not None:
            self._node.accessibility_value = f"{self.value:g}"
            self._node.accessibility_range_value = self.value
        if self.on_change is not None:
            self.on_change(self.value)
        return True

    def _pointer_value(self, event) -> bool:
        pointer = getattr(event, "pointer", None)
        node = self._node
        if pointer is None or node is None:
            return False
        usable = max(1.0, node.bounds.width - 2 * _SLIDER_TRACK_INSET)
        ratio = min(
            1.0,
            max(0.0, (pointer.x - node.bounds.x - _SLIDER_TRACK_INSET) / usable),
        )
        return self._set_value(self.minimum + ratio * (self.maximum - self.minimum))

    def _pointer_down(self, event) -> bool:
        if self.disabled:
            return False
        self._interaction.dragging = True
        self._animate_thumb(1.24)
        return self._pointer_value(event)

    def _pointer_move(self, event) -> bool:
        if self.disabled or not self._dragging:
            return False
        return self._pointer_value(event)

    def _pointer_up(self, _event=None) -> bool:
        was_dragging = self._dragging
        self._interaction.dragging = False
        self._animate_thumb(1.0)
        return was_dragging

    def _animate_thumb(self, target: float) -> None:
        state = self._interaction
        self._animation_clock.cancel(state.animation_handle)
        state.animation_handle = None
        state.animation_start = state.thumb_scale
        state.animation_target = target
        state.animation_elapsed = 0.0
        if state.thumb_scale == target:
            return

        duration = 0.12

        def step(dt: float) -> bool:
            state.animation_elapsed = min(duration, state.animation_elapsed + dt)
            progress = state.animation_elapsed / duration
            eased = 1.0 - (1.0 - progress) ** 3
            state.thumb_scale = (
                state.animation_start
                + (state.animation_target - state.animation_start) * eased
            )
            if progress >= 1.0:
                state.thumb_scale = state.animation_target
                state.animation_handle = None
                return False
            return True

        state.animation_handle = self._animation_clock.register(step)

    def _key_down(self, event) -> bool:
        key = getattr(event, "key", None)
        if self.disabled or key is None:
            return False
        code = getattr(key, "keycode", key)
        mod = int(getattr(key, "mod", getattr(event, "mod", 0)) or 0)
        if not _unmodified(mod):
            return False
        page_step = max(self.step, (self.maximum - self.minimum) * 0.1)
        if code in (_KEY_LEFT, _KEY_DOWN):
            self._set_value(self.value - self.step)
        elif code in (_KEY_RIGHT, _KEY_UP):
            self._set_value(self.value + self.step)
        elif code == _KEY_PAGE_DOWN:
            self._set_value(self.value - page_step)
        elif code == _KEY_PAGE_UP:
            self._set_value(self.value + page_step)
        elif code == _KEY_HOME:
            self._set_value(self.minimum)
        elif code == _KEY_END:
            self._set_value(self.maximum)
        else:
            return False
        return True

    def _paint(self, renderer, node: LayoutNode) -> None:
        if not hasattr(renderer, "draw_rect"):
            return
        r = node.bounds
        left, right = r.x + _SLIDER_TRACK_INSET, r.right - _SLIDER_TRACK_INSET
        center = r.y + r.height / 2.0
        track_width = max(1.0, right - left)
        active_color = self.theme.disabled_text if self.disabled else self.theme.primary
        renderer.draw_rect(left, center - 2.0, track_width, 4.0, self.theme.border, radius=2.0)
        thumb_x = left + track_width * self.percentage
        if self.percentage > 0.0:
            renderer.draw_rect(
                left, center - 2.0, max(0.0, thumb_x - left), 4.0, active_color, radius=2.0
            )
        interaction = node._slider_interaction_state or self._initial_interaction
        thumb_size = _SLIDER_THUMB_DIAMETER * interaction.thumb_scale
        thumb_radius = thumb_size / 2
        renderer.draw_rect(
            thumb_x - thumb_radius,
            center - thumb_radius,
            thumb_size,
            thumb_size,
            self.theme.surface,
            radius=thumb_radius,
        )
        if hasattr(renderer, "draw_stroke_rect"):
            renderer.draw_stroke_rect(
                thumb_x - thumb_radius,
                center - thumb_radius,
                thumb_size,
                thumb_size,
                active_color,
                stroke_width=2.0,
                radius=thumb_radius,
            )

    def build(self) -> LayoutNode:
        self._animation_clock = LocalAnimationClock.current
        rules = _rules(self.theme)
        track_h = max(rules.control_height("medium"), self.theme.control_height_medium)
        node = LayoutNode.box(
            width=self.width,
            height=track_h,
            intrinsic_size=Size(self.width, track_h),
            key=self.key,
            accessibility_role="slider",
            accessibility_label=self.label,
            accessibility_value=f"{self.value:g}",
            accessibility_disabled=self.disabled,
            accessibility_orientation="horizontal",
            accessibility_range_min=self.minimum,
            accessibility_range_max=self.maximum,
            accessibility_range_value=self.value,
            accessibility_actions=(
                () if self.disabled else ("decrement", "increment", "set_value")
            ),
            blocks_touch_scroll=not self.disabled,
            on_pointer_down=None if self.disabled else self._pointer_down,
            on_pointer_move=None if self.disabled else self._pointer_move,
            on_pointer_up=None if self.disabled else self._pointer_up,
            on_pointer_leave=None if self.disabled else self._pointer_up,
            on_key_down=None if self.disabled else self._key_down,
        )
        node.focus_ring_color = None if self.disabled else self.theme.focus
        node.focus_ring_width = 0 if self.disabled else 2
        node._slider_interaction_state = self._initial_interaction
        node.on_focus = (
            None if self.disabled
            else lambda _event=None: self._animate_thumb(1.12)
        )
        node.on_blur = (
            None if self.disabled
            else lambda _event=None: self._animate_thumb(
                1.24 if self._dragging else 1.0
            )
        )
        node.paint_callback = self._paint
        self._node = node
        return node


@dataclass
class SegmentedControl:
    """Compact mutually-exclusive options rendered as a native segmented row."""
    options: Sequence[str]
    value: str | None = None
    on_change: Callable[[str], None] | None = None
    disabled: bool = False
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if isinstance(self.options, (str, bytes)):
            raise TypeError("SegmentedControl options must be a sequence of strings")
        self.options = tuple(self.options)
        if not self.options or any(not isinstance(opt, str) or not opt for opt in self.options):
            raise ValueError("SegmentedControl requires non-empty string options")
        if len(set(self.options)) != len(self.options):
            raise ValueError("SegmentedControl requires unique options")
        if self.value is None:
            self.value = self.options[0]
        if self.value not in self.options:
            raise ValueError("SegmentedControl value must match an option")
        if not isinstance(self.disabled, bool):
            raise TypeError("SegmentedControl disabled must be a boolean")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("on_change must be callable")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        self._nodes: dict[str, LayoutNode] = {}
        self._built_root: LayoutNode | None = None
        self._active_option = self.value
        self._group_focused = False

    def _sync_focus_state(self) -> None:
        root = self._built_root
        for option, node in self._nodes.items():
            active = option == self._active_option
            node.accessibility_focused = self._group_focused and active
            node.focus_visible = bool(
                self._group_focused and root is not None
                and root.focus_visible and active
            )
        if root is not None:
            root.accessibility_focused = False

    def _on_focus(self, _event=None) -> None:
        self._group_focused = True
        self._sync_focus_state()

    def _on_blur(self, _event=None) -> None:
        self._group_focused = False
        self._sync_focus_state()

    def _select(self, option: str) -> None:
        if self.disabled or option not in self.options:
            return
        self._active_option = option
        changed = option != self.value
        if changed:
            self.value = option
            for label, node in self._nodes.items():
                selected = label == option
                node.background = self.theme.surface if selected else self.theme.surface_container
                node.text_color = self.theme.primary if selected else self.theme.foreground
                node.accessibility_selected = selected
            if self._built_root is not None:
                self._built_root.accessibility_value = option
            if self.on_change is not None:
                self.on_change(option)
        self._sync_focus_state()

    def _key_down(self, event) -> bool:
        key = getattr(event, "key", None)
        if self.disabled or key is None:
            return False
        code = getattr(key, "keycode", key)
        mod = int(getattr(key, "mod", getattr(event, "mod", 0)) or 0)
        if not _unmodified(mod):
            return False
        if code in (_KEY_LEFT, _KEY_UP):
            step = -1
        elif code in (_KEY_RIGHT, _KEY_DOWN):
            step = 1
        elif code == _KEY_HOME:
            self._select(self.options[0])
            return True
        elif code == _KEY_END:
            self._select(self.options[-1])
            return True
        else:
            return False
        index = self.options.index(self.value)
        self._select(self.options[(index + step) % len(self.options)])
        return True

    def build(self) -> LayoutNode:
        r = _rules(self.theme)
        self._nodes = {}
        nodes = []
        for option in self.options:
            selected = option == self.value
            text_color = (
                self.theme.disabled_text if self.disabled else
                (self.theme.primary if selected else self.theme.foreground)
            )
            node = _text_node(
                option,
                color=text_color,
                size=self.theme.type_label_large,
                weight="semibold" if selected else "medium",
                font=self.theme.font,
                padding=Insets.symmetric(
                    horizontal=self.theme.space_4,
                    vertical=self.theme.space_3,
                ),
                background=self.theme.surface if selected else self.theme.surface_container,
                radius=self.theme.radius_small,
                role="radio",
                label=option,
                selected=selected,
                disabled=self.disabled,
                on_click=None if self.disabled else (lambda _event, item=option: self._select(item)),
            )
            node.min_height = max(
                r.control_height("medium"),
                self.theme.control_height_medium,
                self.theme.minimum_touch_target,
            )
            node.text_vertical_align = "center"
            node.focus_ring_color = self.theme.focus
            node.focus_ring_width = 2
            node.fit_background_to_content = True
            node.on_key_down = None
            node._radio_group_roving = True
            self._nodes[option] = node
            nodes.append(node)
        root = LayoutNode.row(
            *nodes,
            spacing=r.space(1),
            padding=Insets.all(r.space(1)),
            background=self.theme.surface_container,
            radius=self.theme.radius_medium,
            key=self.key,
            accessibility_role="radiogroup",
            accessibility_label="Selection",
            accessibility_value=self.value or "",
            accessibility_disabled=self.disabled,
            accessibility_orientation="horizontal",
            on_key_down=None if self.disabled else self._key_down,
            on_focus=self._on_focus,
            on_blur=self._on_blur,
        )
        root.focus_ring_color = self.theme.focus
        root.focus_ring_width = 0.0
        self._built_root = root
        self._sync_focus_state()
        return root


@dataclass
class RadioGroup:
    """Accessible mutually-exclusive choice group with optional card rows."""
    options: Sequence[str]
    value: str | None = None
    on_change: Callable[[str], None] | None = None
    direction: str = "column"
    disabled: bool = False
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None
    label: str | None = None
    helper_text: str | None = None
    error_text: str | None = None
    descriptions: dict[str, str] = field(default_factory=dict)
    card_style: bool = False
    required: bool = False

    def __post_init__(self):
        if self.direction not in {"row", "column"}:
            raise ValueError("direction must be row or column")
        if isinstance(self.options, (str, bytes)):
            raise TypeError("RadioGroup options must be a sequence of strings")
        self.options = tuple(self.options)
        if not self.options or any(not isinstance(opt, str) or not opt.strip() for opt in self.options):
            raise ValueError("RadioGroup requires non-empty string options")
        if len(set(self.options)) != len(self.options):
            raise ValueError("RadioGroup options must be unique")
        if self.value is not None and self.value not in self.options:
            raise ValueError("RadioGroup value must match an option")
        if not isinstance(self.disabled, bool) or not isinstance(self.card_style, bool) or not isinstance(self.required, bool):
            raise TypeError("RadioGroup disabled, card_style and required must be booleans")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("on_change must be callable")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        if not isinstance(self.descriptions, dict):
            raise TypeError("RadioGroup descriptions must be a mapping of option labels to descriptions")
        unknown = set(self.descriptions) - set(self.options)
        if unknown:
            raise ValueError(f"Descriptions reference unknown options: {sorted(unknown)!r}")
        if any(not isinstance(text, str) or not text.strip() for text in self.descriptions.values()):
            raise ValueError("RadioGroup descriptions must be non-empty strings")
        for name in ("label", "helper_text", "error_text"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"{name} must be a non-empty string when provided")
        self._built_nodes: dict[str, LayoutNode] = {}
        self._option_interactions = {}
        self._built_root: LayoutNode | None = None
        self._group_focused = False
        self._active_option = self.value or self.options[0]

    def _sync_option_states(self):
        if self._built_root is not None:
            self._built_root.accessibility_value = self.value or ""
        for option, node in self._built_nodes.items():
            selected = option == self.value
            interaction = self._option_interactions.get(option, "idle")
            node.accessibility_selected = selected
            root_keyboard_focus = (
                self._group_focused and self._built_root is not None
                and self._built_root.focus_visible
            )
            node.focus_visible = root_keyboard_focus and option == self._active_option
            node.accessibility_focused = self._group_focused and option == self._active_option
            if self.card_style:
                if selected:
                    node.background, node.border_color, node.border_width = self.theme.primary_soft, self.theme.primary, 2.0
                elif interaction == "hover":
                    node.background, node.border_color, node.border_width = self.theme.surface_container_low, self.theme.primary, 1.5
                elif interaction == "pressed":
                    node.background, node.border_color, node.border_width = self.theme.surface_container_high, self.theme.primary, 1.5
                else:
                    node.background, node.border_color, node.border_width = self.theme.surface, self.theme.outline_variant, 1.0
            elif not selected:
                node.background = self.theme.surface_container_low if interaction in {"hover", "pressed"} else None

    def _select(self, option: str):
        if self.disabled or option not in self.options:
            return
        self._active_option = option
        if option == self.value:
            self._sync_option_states()
            return
        self.value = option
        self._sync_option_states()
        if self.on_change is not None:
            self.on_change(option)

    def _key_down(self, event):
        key = getattr(event, "key", None)
        if self.disabled or key is None:
            return False
        code = getattr(key, "keycode", key)
        mod = int(getattr(key, "mod", getattr(event, "mod", 0)) or 0)
        if not _unmodified(mod):
            return False
        index = self.options.index(self._active_option)
        if code in (_KEY_LEFT, _KEY_UP):
            self._select(self.options[(index - 1) % len(self.options)])
        elif code in (_KEY_RIGHT, _KEY_DOWN):
            self._select(self.options[(index + 1) % len(self.options)])
        elif code == _KEY_HOME:
            self._select(self.options[0])
        elif code == _KEY_END:
            self._select(self.options[-1])
        elif code in _ACTIVATE_KEYS:
            self._select(self._active_option)
        else:
            return False
        return True

    def _on_focus(self, _event=None):
        self._group_focused = True
        if self._built_root is not None:
            self._built_root.accessibility_focused = False
        self._sync_option_states()

    def _on_blur(self, _event=None):
        self._group_focused = False
        self._sync_option_states()

    def build(self) -> LayoutNode:
        r = _rules(self.theme)
        self._built_nodes = {}
        self._option_interactions = {}
        children = []
        if self.label:
            children.append(_text_node(
                self.label, color=self.theme.foreground, size=self.theme.type_body_medium,
                weight="semibold", font=self.theme.font, role="text", label=self.label,
            ))
        if self.helper_text:
            children.append(_text_node(
                self.helper_text, color=self.theme.muted, size=self.theme.type_body_medium,
                font=self.theme.font, role="text", label=self.helper_text,
            ))

        option_nodes = []
        for option in self.options:
            selected = option == self.value
            def select_option(_event=None, value=option):
                if self.disabled:
                    return
                self._select(value)
                current = self._option_interactions.get(value)
                self._option_interactions[value] = "hover" if current == "hover" else "idle"
                self._sync_option_states()

            if self.disabled:
                select_option = None
            indicator = LayoutNode.box(
                width=20, height=20, intrinsic_size=Size(20, 20),
                on_pointer_up=select_option,
            )
            indicator.paint_callback = lambda renderer, target, value=option: self._paint_radio_indicator(renderer, target, value)
            label_node = _text_node(
                option,
                color=self.theme.disabled_text if self.disabled else self.theme.foreground,
                size=self.theme.type_body_medium, font=self.theme.font,
            )
            description = self.descriptions.get(option)
            option_text = LayoutNode.column(
                label_node,
                _text_node(
                    description,
                    color=self.theme.muted if not self.disabled else self.theme.disabled_text,
                    size=self.theme.type_body_medium, font=self.theme.font,
                ),
                spacing=r.space(1), cross_align=Alignment.START,
            ) if description else label_node
            option_text.on_pointer_up = select_option
            node = LayoutNode.row(
                indicator, option_text,
                spacing=r.space(2),
                padding=Insets.all(r.space(3)) if self.card_style else Insets.symmetric(horizontal=r.space(2), vertical=r.space(1)),
                cross_align=Alignment.CENTER,
                min_height=max(r.control_height("medium"), self.theme.control_height_medium, self.theme.minimum_touch_target),
                radius=self.theme.radius_small,
                background=(self.theme.primary_soft if selected else self.theme.surface) if self.card_style else None,
                border_color=(self.theme.primary if selected else self.theme.outline_variant) if self.card_style else None,
                border_width=(2.0 if selected else 1.0) if self.card_style else 0.0,
                focus_ring_color=self.theme.focus, focus_ring_width=2.0,
                accessibility_role="radio", accessibility_label=option,
                accessibility_hint=description, accessibility_selected=selected,
                accessibility_disabled=self.disabled,
                on_click=None if self.disabled else lambda _event=None, value=option: self._select(value),
            )
            node._radio_group_roving = True
            self._built_nodes[option] = node
            self._option_interactions[option] = "idle"
            if not self.disabled:
                def set_interaction(state, value=option):
                    self._option_interactions[value] = state
                    self._sync_option_states()
                def attach_option_events(target):
                    target.on_pointer_enter = lambda _event=None, fn=set_interaction: fn("hover")
                    target.on_pointer_leave = lambda _event=None, fn=set_interaction: fn("idle")
                    target.on_pointer_down = lambda _event=None, fn=set_interaction: fn("pressed")
                    if target is not indicator and target is not node and target.on_pointer_up is None:
                        target.on_pointer_up = select_option
                    for child in target.children:
                        attach_option_events(child)
                attach_option_events(node)
            option_nodes.append(node)

        factory = LayoutNode.row if self.direction == "row" else LayoutNode.column
        has_field_copy = bool(self.label or self.helper_text or self.error_text)
        if has_field_copy:
            children.append(factory(*option_nodes, spacing=r.space(2)))
        else:
            children.extend(option_nodes)
        if self.error_text:
            children.append(_text_node(
                self.error_text, color=self.theme.danger, size=self.theme.type_body_medium,
                font=self.theme.font, role="text", label=self.error_text,
            ))
        root_factory = LayoutNode.column if has_field_copy else factory
        root = root_factory(
            *children, spacing=r.space(3), key=self.key,
            accessibility_role="radiogroup", accessibility_label=self.label or "Selection",
            accessibility_hint=self.helper_text,
            accessibility_orientation="horizontal" if self.direction == "row" else "vertical",
            accessibility_required=self.required, accessibility_invalid=bool(self.error_text),
            accessibility_disabled=self.disabled,
            on_key_down=None if self.disabled else self._key_down,
            on_focus=self._on_focus, on_blur=self._on_blur,
        )
        root.focus_ring_width = 0.0
        self._built_root = root
        self._sync_option_states()
        return root

    def _paint_radio_indicator(self, renderer, node: LayoutNode, option: str):
        bounds = node.bounds
        center_x = bounds.x + bounds.width / 2
        center_y = bounds.y + bounds.height / 2
        radius = min(bounds.width, bounds.height) / 2 - 1
        selected = option == self.value
        color = self.theme.disabled_text if self.disabled else self.theme.primary
        draw_circle = getattr(renderer, "draw_circle", None)
        if not callable(draw_circle):
            renderer.draw_rect(
                center_x - radius, center_y - radius, radius * 2, radius * 2,
                self.theme.disabled_surface if self.disabled else self.theme.surface,
                radius=radius,
            )
            return
        draw_circle(
            center_x, center_y, radius,
            self.theme.disabled_text if self.disabled else self.theme.outline,
            stroke_width=1.5,
        )
        if selected:
            draw_circle(center_x, center_y, radius * 0.52, color)
