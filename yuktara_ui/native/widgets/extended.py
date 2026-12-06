"""Common desktop controls composed from native layout and rendering primitives."""
from __future__ import annotations

from ..composition_local import LocalTheme

from dataclasses import dataclass, field
from math import cos, isfinite, pi, sin
from typing import Callable

from ..layout import Alignment, Insets, LayoutNode, MainAxisAlignment, Size
from ..theme import NativeTheme
from ._base import _node, _text_node
from ._keycodes import _ACTIVATE_KEYS, _KEY_DOWN, _KEY_LEFT, _KEY_RIGHT, _KEY_UP, _unmodified
from ._lucide import lucide_icon_node
from .buttons import Button, IconButton, _paint_icon
from .text_input import TextField


def _number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite number")
    result = float(value)
    if not isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


@dataclass
class RangeSlider:
    """Two-thumb range selector with pointer, keyboard and accessibility support."""
    start: float = 25.0
    end: float = 75.0
    minimum: float = 0.0
    maximum: float = 100.0
    step: float = 1.0
    width: float = 240.0
    label: str = "Range"
    disabled: bool = False
    on_change: Callable[[float, float], None] | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        for name in ("start", "end", "minimum", "maximum", "step", "width"):
            setattr(self, name, _number(getattr(self, name), f"RangeSlider {name}"))
        if self.minimum >= self.maximum or self.step <= 0 or self.width <= 32:
            raise ValueError("RangeSlider requires maximum > minimum, positive step and width > 32")
        if not self.minimum <= self.start <= self.end <= self.maximum:
            raise ValueError("RangeSlider values must satisfy minimum <= start <= end <= maximum")
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("RangeSlider label must be a non-empty string")
        if not isinstance(self.disabled, bool):
            raise TypeError("RangeSlider disabled must be a boolean")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("RangeSlider theme must be a NativeTheme instance")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("RangeSlider on_change must be callable")
        self._active_thumb = 0
        self._dragging = False
        self._node: LayoutNode | None = None

    def _fraction(self, value: float) -> float:
        return (value - self.minimum) / (self.maximum - self.minimum)

    def _set_active(self, value: float) -> bool:
        snapped = self.minimum + round((value - self.minimum) / self.step) * self.step
        snapped = min(self.maximum, max(self.minimum, snapped))
        if self._active_thumb == 0:
            snapped = min(snapped, self.end)
            if snapped == self.start:
                return False
            self.start = snapped
        else:
            snapped = max(snapped, self.start)
            if snapped == self.end:
                return False
            self.end = snapped
        if self._node is not None:
            self._node.accessibility_value = f"{self.start:g}–{self.end:g}"
        if self.on_change is not None:
            self.on_change(self.start, self.end)
        return True

    def _pointer_value(self, event) -> bool:
        pointer = getattr(event, "pointer", None)
        node = self._node
        if pointer is None or node is None:
            return False
        inset = self.theme.space_3
        track_width = max(1.0, node.bounds.width - inset * 2)
        ratio = max(0.0, min(1.0, (pointer.x - node.bounds.x - inset) / track_width))
        value = self.minimum + ratio * (self.maximum - self.minimum)
        start_distance = abs(value - self.start)
        end_distance = abs(value - self.end)
        if not self._dragging:
            self._active_thumb = 0 if start_distance <= end_distance else 1
        return self._set_active(value)

    def _pointer_down(self, event) -> bool:
        if self.disabled:
            return False
        self._dragging = True
        return self._pointer_value(event)

    def _pointer_move(self, event) -> bool:
        return self._pointer_value(event) if self._dragging and not self.disabled else False

    def _pointer_up(self, _event=None) -> bool:
        was_dragging = self._dragging
        self._dragging = False
        return was_dragging

    def _key_down(self, event) -> bool:
        key = getattr(event, "key", None)
        if self.disabled or key is None:
            return False
        code = getattr(key, "keycode", key)
        mod = int(getattr(key, "mod", getattr(event, "mod", 0)) or 0)
        if not _unmodified(mod):
            return False
        delta = -self.step if code in (_KEY_LEFT, _KEY_DOWN) else (
            self.step if code in (_KEY_RIGHT, _KEY_UP) else 0
        )
        return self._set_active(
            (self.start if self._active_thumb == 0 else self.end) + delta
        ) if delta else False

    def _paint(self, renderer, node: LayoutNode) -> None:
        draw_rect = getattr(renderer, "draw_rect", None)
        if not callable(draw_rect):
            return
        b, t = node.bounds, self.theme
        inset = t.space_3
        left, right = b.x + inset, b.right - inset
        center = b.y + b.height / 2
        track_y = center - 2
        x_start = left + max(0.0, right - left) * self._fraction(self.start)
        x_end = left + max(0.0, right - left) * self._fraction(self.end)
        track_color = t.disabled_surface if self.disabled else t.surface_container_highest
        active_color = t.disabled_text if self.disabled else t.primary
        thumb_color = t.disabled_surface if self.disabled else t.surface
        draw_rect(left, track_y, right - left, 4, track_color, radius=2)
        draw_rect(x_start, track_y, max(0.0, x_end - x_start), 4, active_color, radius=2)
        for x in (x_start, x_end):
            radius = 8.0
            draw_rect(x-radius, center-radius, radius*2, radius*2, thumb_color, radius=radius)
            stroke = getattr(renderer, "draw_stroke_rect", None)
            if callable(stroke):
                stroke(x-radius, center-radius, radius*2, radius*2, active_color,
                       stroke_width=2, radius=radius)

    def build(self) -> LayoutNode:
        height = max(self.theme.control_height_medium, 44.0)
        node = LayoutNode.box(
            width=self.width, height=height, intrinsic_size=Size(self.width, height),
            key=self.key, on_pointer_down=None if self.disabled else self._pointer_down,
            on_pointer_move=None if self.disabled else self._pointer_move,
            on_pointer_up=None if self.disabled else self._pointer_up,
            on_pointer_leave=None if self.disabled else self._pointer_up,
            on_key_down=None if self.disabled else self._key_down,
            blocks_touch_scroll=not self.disabled,
            focus_ring_color=None if self.disabled else self.theme.focus,
            focus_ring_width=0 if self.disabled else 2,
            accessibility_role="slider", accessibility_label=self.label,
            accessibility_value=f"{self.start:g}–{self.end:g}",
            accessibility_disabled=self.disabled, accessibility_orientation="horizontal",
            accessibility_range_min=self.minimum, accessibility_range_max=self.maximum,
            accessibility_actions=(
                () if self.disabled else ("decrement", "increment", "set_value")
            ),
        )
        node.paint_callback = self._paint
        self._node = node
        return node


@dataclass
class Stepper:
    """Accessible increment/decrement control with optional bounds."""
    value: float = 0.0
    step: float = 1.0
    minimum: float | None = None
    maximum: float | None = None
    label: str = "Value"
    disabled: bool = False
    on_change: Callable[[float], None] | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        self.value = _number(self.value, "Stepper value")
        self.step = _number(self.step, "Stepper step")
        if self.step <= 0:
            raise ValueError("Stepper step must be positive")
        for name in ("minimum", "maximum"):
            value = getattr(self, name)
            if value is not None:
                setattr(self, name, _number(value, f"Stepper {name}"))
        if self.minimum is not None and self.maximum is not None and self.minimum > self.maximum:
            raise ValueError("Stepper minimum must not exceed maximum")
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Stepper label must be a non-empty string")
        if (self.minimum is not None and self.value < self.minimum) or (
            self.maximum is not None and self.value > self.maximum
        ):
            raise ValueError("Stepper value must be within its bounds")
        if not isinstance(self.disabled, bool) or not isinstance(self.theme, NativeTheme):
            raise TypeError("Stepper disabled and theme values are invalid")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("Stepper on_change must be callable")
        self._value_node: LayoutNode | None = None
        self._root: LayoutNode | None = None
        self._decrement: LayoutNode | None = None
        self._increment: LayoutNode | None = None

    def _sync_buttons(self) -> None:
        for node, icon, is_disabled, label in (
            (
                self._decrement, "minus",
                self.disabled or (self.minimum is not None and self.value <= self.minimum),
                f"Decrease {self.label}",
            ),
            (
                self._increment, "plus",
                self.disabled or (self.maximum is not None and self.value >= self.maximum),
                f"Increase {self.label}",
            ),
        ):
            if node is None:
                continue
            node.accessibility_disabled = is_disabled
            node.accessibility_actions = () if is_disabled else ("activate",)
            node.on_click = (
                None if is_disabled else
                (lambda _event=None, direction=icon: self._change(
                    self.step if direction == "plus" else -self.step
                ))
            )
            color = self.theme.disabled_text if is_disabled else self.theme.primary
            node.paint_callback = lambda renderer, target, name=icon, fg=color: _paint_icon(
                renderer, target, name, fg
            )
            if is_disabled:
                node.background = self.theme.surface
                node.focus_ring_color = None
                node.focus_ring_width = 0
                node.on_pointer_enter = None
                node.on_pointer_down = None
                node.on_pointer_up = None
                node.on_pointer_leave = None
                node.on_key_down = None
            else:
                node.focus_ring_color = self.theme.focus
                node.focus_ring_width = 2

                def activate_key(event, target=node):
                    key = getattr(event, "key", None)
                    code = getattr(key, "keycode", key)
                    mod = int(getattr(key, "mod", getattr(event, "mod", 0)) or 0)
                    if code in _ACTIVATE_KEYS and _unmodified(mod):
                        if target.on_click is not None:
                            target.on_click(event)
                        return True
                    return False

                node.on_key_down = activate_key
                node.on_pointer_enter = lambda _event=None, target=node: setattr(
                    target, "background", self.theme.primary_soft
                )
                node.on_pointer_down = lambda _event=None, target=node: setattr(
                    target, "background", self.theme.secondary_soft
                )
                node.on_pointer_up = lambda _event=None, target=node: setattr(
                    target, "background", self.theme.surface
                )
                node.on_pointer_leave = node.on_pointer_up

    def _change(self, delta: float) -> None:
        value = self.value + delta
        if self.minimum is not None:
            value = max(self.minimum, value)
        if self.maximum is not None:
            value = min(self.maximum, value)
        if value == self.value:
            return
        self.value = round(value, 10)
        if self._value_node is not None:
            self._value_node.text = f"{self.value:g}"
            self._value_node.accessibility_value = f"{self.value:g}"
        self._sync_buttons()
        if self.on_change is not None:
            self.on_change(self.value)

    def build(self) -> LayoutNode:
        t = self.theme
        self._decrement = IconButton(
            "minus", f"Decrease {self.label}", variant="outlined",
            disabled=self.disabled or (self.minimum is not None and self.value <= self.minimum),
            theme=t,
        ).build()
        self._increment = IconButton(
            "plus", f"Increase {self.label}", variant="outlined",
            disabled=self.disabled or (self.maximum is not None and self.value >= self.maximum),
            theme=t,
        ).build()
        self._sync_buttons()
        value_node = _text_node(
            f"{self.value:g}", color=t.on_surface, size=t.type_body_medium,
            font=t.font, align="center", wrap=False, role="text",
            label=self.label, value=f"{self.value:g}",
        )
        value_node.width = t.space_12
        self._value_node = value_node
        self._root = LayoutNode.row(
            self._decrement, value_node, self._increment, spacing=t.space_2,
            cross_align=Alignment.CENTER, key=self.key,
            accessibility_role="group", accessibility_label=self.label,
        )
        return self._root


@dataclass
class SearchBar:
    """Search field with vector affordance and an optional clear action."""
    value: str = ""
    placeholder: str = "Search"
    width: float = 320.0
    on_change: Callable[[str], None] | None = None
    on_submit: Callable[[str], None] | None = None
    disabled: bool = False
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.value, str) or not isinstance(self.placeholder, str):
            raise TypeError("SearchBar value and placeholder must be strings")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("SearchBar on_change must be callable")
        if self.on_submit is not None and not callable(self.on_submit):
            raise TypeError("SearchBar on_submit must be callable")
        self.width = _number(self.width, "SearchBar width")
        if self.width <= 0:
            raise ValueError("SearchBar width must be positive")
        if not isinstance(self.theme, NativeTheme) or not isinstance(self.disabled, bool):
            raise TypeError("SearchBar theme or disabled value is invalid")
        self.field = TextField(
            value=self.value, placeholder=self.placeholder, width=max(1, self.width - 64),
            on_change=self._changed, on_submit=self.on_submit, disabled=self.disabled,
            theme=self.theme,
        )
        self._root: LayoutNode | None = None

    def _changed(self, value: str) -> None:
        self.value = value
        self._sync_children()
        if self.on_change is not None:
            self.on_change(value)

    def _clear(self, _event=None) -> None:
        if self.disabled or not self.value:
            return
        self.value = ""
        self.field.value = ""
        self.field.cursor = self.field.anchor = 0
        self.field._sync_node()
        self._sync_children()
        if self.on_change is not None:
            self.on_change("")

    def _sync_children(self) -> None:
        if self._root is None:
            return
        children = [self._search_icon, self.field_node]
        if self.value:
            children.append(self._clear_button)
        self._root.children = children

    def _sync_focus_style(self, focused: bool) -> None:
        if self._root is None:
            return
        self._root.border_color = (
            self.theme.focus if focused else self.theme.outline_variant
        )
        self._root.border_width = 2 if focused else 1
        self.field_node.border_color = None
        self.field_node.border_width = 0

    def build(self) -> LayoutNode:
        self._search_icon = lucide_icon_node(
            "search", self.theme.rules.icon_md, self.theme.muted
        )
        self._search_icon.accessibility_hidden = True
        self.field_node = self.field.build()
        self.field_node.width = None
        self.field_node.flex_basis = 0
        self.field_node.weight = 1.0
        self.field_node.background = None
        self.field_node.radius = 0
        self.field_node.border_color = None
        self.field_node.border_width = 0
        self.field_node.padding = Insets.symmetric(
            horizontal=self.theme.space_2,
            vertical=self.theme.space_3,
        )
        original_focus = self.field_node.on_focus
        original_blur = self.field_node.on_blur

        def on_focus(event=None) -> None:
            if callable(original_focus):
                original_focus(event)
            self._sync_focus_style(True)

        def on_blur(event=None) -> None:
            if callable(original_blur):
                original_blur(event)
            self._sync_focus_style(False)

        self.field_node.on_focus = on_focus
        self.field_node.on_blur = on_blur
        self._clear_button = IconButton(
            "x", "Clear search", on_click=self._clear,
            disabled=self.disabled, theme=self.theme,
        ).build()
        self._root = LayoutNode.row(
            self._search_icon, self.field_node,
            *([self._clear_button] if self.value else []),
            width=self.width, spacing=self.theme.space_2,
            padding=Insets.symmetric(horizontal=self.theme.space_3),
            min_height=self.theme.minimum_touch_target,
            background=self.theme.surface, radius=self.theme.radius_pill,
            border_color=self.theme.outline_variant, border_width=1,
            cross_align=Alignment.CENTER, key=self.key,
            accessibility_role="search", accessibility_label=self.placeholder,
        )
        return self._root


@dataclass
class CircularProgressIndicator:
    """Determinate or indeterminate circular progress indicator."""
    value: float | None = None
    size: float = 40.0
    stroke_width: float = 4.0
    label: str = "Progress"
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        self.size = _number(self.size, "CircularProgressIndicator size")
        self.stroke_width = _number(self.stroke_width, "CircularProgressIndicator stroke_width")
        if self.size <= 0 or self.stroke_width <= 0 or self.stroke_width >= self.size:
            raise ValueError("Progress size and stroke width are invalid")
        if self.value is not None:
            self.value = _number(self.value, "CircularProgressIndicator value")
            if not 0 <= self.value <= 1:
                raise ValueError("Circular progress value must be in [0, 1]")
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("CircularProgressIndicator label must be a non-empty string")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("CircularProgressIndicator theme must be a NativeTheme instance")

    def _paint(self, renderer, node: LayoutNode) -> None:
        draw_line = getattr(renderer, "draw_line", None)
        if not callable(draw_line):
            return
        b, t = node.bounds, self.theme
        radius = (min(b.width, b.height) - self.stroke_width) / 2
        cx, cy = b.x + b.width / 2, b.y + b.height / 2
        phase = node._spinner_phase if self.value is None else 0.0
        rotation = round(phase * 64)
        for index in range(64):
            angle_a = 2*pi*index/64 - pi/2
            angle_b = 2*pi*(index+1)/64 - pi/2
            color = t.surface_container_highest
            if self.value is None:
                active = (index - rotation) % 64 < 24
            else:
                active = index < round(self.value * 64)
            if active:
                color = t.primary
            draw_line(
                cx + radius*cos(angle_a), cy + radius*sin(angle_a),
                cx + radius*cos(angle_b), cy + radius*sin(angle_b),
                color, stroke_width=self.stroke_width,
            )

    def build(self) -> LayoutNode:
        node = LayoutNode.box(
            width=self.size, height=self.size, intrinsic_size=Size(self.size, self.size),
            key=self.key, paint_callback=self._paint,
            accessibility_role="progressbar", accessibility_label=self.label,
            accessibility_value=None if self.value is None else f"{round(self.value*100)}%",
            accessibility_range_min=0, accessibility_range_max=1,
            accessibility_range_value=self.value, accessibility_read_only=True,
        )
        node._spinner_phase = 0.0
        return node


@dataclass
class Snackbar:
    """Inline snackbar surface with optional action, suitable for overlay hosting."""
    message: str
    action_label: str | None = None
    on_action: Callable[[], None] | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.message, str) or not self.message.strip():
            raise ValueError("Snackbar message must be a non-empty string")
        if self.action_label is not None and (
            not isinstance(self.action_label, str) or not self.action_label.strip()
        ):
            raise ValueError("Snackbar action_label must be non-empty or None")
        if self.on_action is not None and not callable(self.on_action):
            raise TypeError("Snackbar on_action must be callable")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("Snackbar theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        t = self.theme
        message = _text_node(
            self.message, color=t.inverse_on_surface, size=t.type_body_medium,
            font=t.font, role="status", label=self.message, wrap=True,
        )
        message.weight = 1.0
        children = [message]
        if self.action_label:
            action = Button(
                self.action_label,
                on_click=None if self.on_action is None else (
                    lambda _event=None: self.on_action()
                ),
                variant="ghost",
                theme=t,
            ).build()
            action.text_color = t.primary
            children.append(action)
        return LayoutNode.row(
            *children, spacing=t.space_3, padding=Insets.symmetric(
                horizontal=t.space_4, vertical=t.space_3,
            ),
            background=t.inverse_surface, radius=t.radius_small,
            cross_align=Alignment.CENTER, key=self.key,
            accessibility_role="status", accessibility_label=self.message,
            accessibility_live="polite",
        )


@dataclass
class BottomSheet:
    """A bottom-sheet content surface for placement by an overlay host."""
    content: object
    title: str | None = None
    width: float | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if self.title is not None and not isinstance(self.title, str):
            raise TypeError("BottomSheet title must be a string or None")
        if self.width is not None:
            self.width = _number(self.width, "BottomSheet width")
            if self.width <= 0:
                raise ValueError("BottomSheet width must be positive")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("BottomSheet theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        t = self.theme
        children = []
        if self.title:
            children.append(_text_node(
                self.title, color=t.foreground, size=t.type_title_medium,
                weight="semibold", font=t.font, role="heading", label=self.title,
            ))
        children.append(_node(self.content))
        return LayoutNode.column(
            *children, spacing=t.space_3, padding=Insets.all(t.space_5),
            width=self.width, background=t.surface_container_low, radius=t.radius_medium,
            border_color=t.outline_variant, border_width=1,
            cross_align=Alignment.STRETCH, key=self.key,
            accessibility_role="dialog", accessibility_label=self.title or "Bottom sheet",
        )


@dataclass
class Section:
    """A titled group of related controls or content."""
    content: object
    title: str | None = None
    footer: object | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if self.content is None:
            raise ValueError("Section content cannot be None")
        if self.title is not None and (
            not isinstance(self.title, str) or not self.title.strip()
        ):
            raise ValueError("Section title must be a non-empty string or None")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("Section theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        t = self.theme
        children = []
        if self.title:
            children.append(_text_node(
                self.title, color=t.muted, size=t.type_label_medium,
                weight="semibold", font=t.font, role="heading", label=self.title,
            ))
        children.append(_node(self.content))
        if self.footer is not None:
            children.append(_node(self.footer))
        return LayoutNode.column(
            *children, spacing=t.space_2, cross_align=Alignment.STRETCH,
            key=self.key, accessibility_role="group",
            accessibility_label=self.title or "Section",
        )


@dataclass
class Form:
    """Form layout with consistent spacing and semantic grouping."""
    sections: tuple[object, ...]
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if isinstance(self.sections, (str, bytes)):
            raise TypeError("Form sections must be a sequence of widgets")
        self.sections = tuple(self.sections)
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("Form theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        return LayoutNode.column(
            *[_node(section) for section in self.sections],
            spacing=self.theme.space_6, padding=Insets.all(self.theme.space_4),
            background=self.theme.background, cross_align=Alignment.STRETCH,
            key=self.key, accessibility_role="form", accessibility_label="Form",
        )


@dataclass
class GroupBox:
    """Framed content group with an optional heading."""
    content: object
    title: str | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if self.content is None:
            raise ValueError("GroupBox content cannot be None")
        if self.title is not None and (
            not isinstance(self.title, str) or not self.title.strip()
        ):
            raise ValueError("GroupBox title must be a non-empty string or None")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("GroupBox theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        t = self.theme
        children = []
        if self.title:
            children.append(_text_node(
                self.title, color=t.foreground, size=t.type_title_medium,
                weight="semibold", font=t.font, role="heading", label=self.title,
            ))
        children.append(_node(self.content))
        return LayoutNode.column(
            *children, spacing=t.space_3, padding=Insets.all(t.space_4),
            background=t.surface_container, radius=t.radius_medium,
            border_color=t.outline_variant, border_width=1,
            cross_align=Alignment.STRETCH, key=self.key,
            accessibility_role="group", accessibility_label=self.title or "Group",
        )


@dataclass
class Scaffold:
    """Desktop scaffold with top bar, expanding body, and optional bottom bar."""
    content: object
    top_bar: object | None = None
    bottom_bar: object | None = None
    floating_action_button: object | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if self.content is None:
            raise ValueError("Scaffold content cannot be None")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("Scaffold theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        # Constraints and positioning belong to scaffold-owned wrappers, never
        # to caller-owned retained nodes which may also be used elsewhere.
        body_content = LayoutNode.box(_node(self.content))
        body_content.weight = 1.0
        body = body_content
        if self.floating_action_button is not None:
            fab = LayoutNode.box(
                _node(self.floating_action_button),
                position="absolute",
                right=self.theme.space_5,
                bottom=self.theme.space_5,
            )
            body = LayoutNode.stack(body_content, fab)
            body.weight = 1.0
        children = []
        if self.top_bar is not None:
            children.append(_node(self.top_bar))
        children.append(body)
        if self.bottom_bar is not None:
            children.append(_node(self.bottom_bar))
        return LayoutNode.column(
            *children, cross_align=Alignment.STRETCH,
            background=self.theme.background, key=self.key,
            accessibility_role="application", accessibility_label="Application",
        )


@dataclass
class DisclosureGroup:
    """Expandable section with keyboard-operable disclosure semantics."""
    title: str
    content: object
    expanded: bool = False
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    def __post_init__(self):
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("DisclosureGroup title must be a non-empty string")
        if self.content is None:
            raise ValueError("DisclosureGroup content cannot be None")
        if not isinstance(self.expanded, bool):
            raise TypeError("DisclosureGroup expanded must be a boolean")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("DisclosureGroup theme must be a NativeTheme instance")

    def build(self) -> LayoutNode:
        from .data_display import _attach_activate_key

        t = self.theme
        title = _text_node(
            self.title, color=t.foreground, size=t.type_body_medium,
            weight="semibold", font=t.font, role="button", label=self.title,
            on_click=lambda _event=None: self._toggle(),
        )
        title.weight = 1.0
        chevron = lucide_icon_node(
            "chevron-down" if self.expanded else "chevron-right",
            t.type_label_large, t.muted,
        )
        chevron.accessibility_hidden = True
        header = LayoutNode.row(
            title, chevron, spacing=t.space_2, padding=Insets.symmetric(
                horizontal=t.space_4, vertical=t.space_3,
            ),
            background=t.surface_container_low, radius=t.radius_small,
            cross_align=Alignment.CENTER, accessibility_role="button",
            accessibility_label=self.title, accessibility_expanded=self.expanded,
        )
        header.on_click = lambda _event=None: self._toggle()
        _attach_activate_key(header, lambda: self._toggle())
        header.focus_ring_color = t.focus
        header.focus_ring_width = 2.0
        header.accessibility_actions = ("activate",)

        def sync_header(interaction="idle"):
            if interaction == "pressed":
                header.background = t.surface_container_high
            elif interaction == "hover":
                header.background = t.surface_container
            else:
                header.background = t.surface_container_low

        header.on_pointer_enter = lambda _event=None: sync_header("hover")
        header.on_pointer_down = lambda _event=None: sync_header("pressed")
        header.on_pointer_up = lambda _event=None: sync_header("hover")
        header.on_pointer_leave = lambda _event=None: sync_header("idle")
        children = [header]
        if self.expanded:
            children.append(_node(self.content))
        self._root = LayoutNode.column(
            *children, spacing=t.space_2, key=self.key,
            accessibility_role="group", accessibility_label=self.title,
        )
        self._header = header
        return self._root

    def _toggle(self) -> None:
        self.expanded = not self.expanded
        if getattr(self, "_root", None) is None:
            return
        self._header.accessibility_expanded = self.expanded
        self._header.children[1].paint_callback = lucide_icon_node(
            "chevron-down" if self.expanded else "chevron-right",
            self.theme.type_label_large, self.theme.muted,
        ).paint_callback
        self._root.children = [self._header]
        if self.expanded:
            self._root.children.append(_node(self.content))
