"""Selection controls: Checkbox, Switch, RadioGroup, SegmentedControl and Slider."""
from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite
from typing import Callable, Sequence

from ..design_rules import LayoutRules
from ..layout import Alignment, Insets, LayoutNode, Size
from ..theme import NativeTheme
from ._base import _text_node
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


def _rules(theme: NativeTheme) -> LayoutRules:
    return getattr(theme, "rules", LayoutRules())


def _finite_number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite number")
    result = float(value)
    if not isfinite(result):
        raise ValueError(f"{name} must be a finite number")
    return result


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
    theme: NativeTheme = field(default_factory=NativeTheme)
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
        glyph = "☑" if self.checked else "☐"
        node = _text_node(
            f"{glyph}  {self.label}",
            color=self.theme.disabled_text if self.disabled else self.theme.foreground,
            size=self.theme.type_body_medium,
            font=self.theme.font,
            role="checkbox",
            label=self.label,
            checked=self.checked,
            disabled=self.disabled,
            hint="Toggle checkbox",
            key=self.key,
            on_click=None if self.disabled else self._toggle,
        )
        if not self.disabled:
            _attach_activate_key(node, self._toggle)
        self._built_node = node
        return node

    def _toggle(self, _event=None) -> None:
        if self.disabled:
            return
        self.checked = not self.checked
        if self._built_node is not None:
            self._built_node.text = f"{'☑' if self.checked else '☐'}  {self.label}"
            self._built_node.accessibility_checked = self.checked
        if self.on_change is not None:
            self.on_change(self.checked)


@dataclass
class Switch:
    label: str
    checked: bool = False
    on_change: Callable[[bool], None] | None = None
    disabled: bool = False
    theme: NativeTheme = field(default_factory=NativeTheme)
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

    def _toggle(self, _event=None) -> None:
        if self.disabled:
            return
        self.checked = not self.checked
        if self._track_node is not None:
            self._track_node.background = (
                self.theme.primary if self.checked else self.theme.border
            )
            self._track_node.align = Alignment.END if self.checked else Alignment.START
            self._track_node.accessibility_checked = self.checked
        if self.on_change is not None:
            self.on_change(self.checked)

    def build(self) -> LayoutNode:
        t = self.theme
        r = _rules(t)
        track_color = (
            t.disabled_surface if self.disabled else
            (t.primary if self.checked else t.border)
        )
        knob = LayoutNode.box(
            width=18,
            height=18,
            background=t.surface_container_lowest,
            radius=t.radius_pill,
            on_click=None if self.disabled else self._toggle,
        )
        track = LayoutNode.box(
            knob,
            width=42,
            height=26,
            padding=Insets.all(r.space(1)),
            background=track_color,
            radius=t.radius_pill,
            align=Alignment.END if self.checked else Alignment.START,
            on_click=None if self.disabled else self._toggle,
            accessibility_role="switch",
            accessibility_label=self.label,
            accessibility_checked=self.checked,
            accessibility_disabled=self.disabled,
        )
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
        self._track_node = track
        return LayoutNode.row(
            track,
            caption,
            spacing=r.space(2),
            cross_align=Alignment.CENTER,
            key=self.key,
            accessibility_role="group",
            accessibility_label=self.label,
        )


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
    theme: NativeTheme = field(default_factory=NativeTheme)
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
        if not isinstance(self.disabled, bool):
            raise TypeError("Slider disabled must be a boolean")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("on_change must be callable")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        self._node: LayoutNode | None = None
        self._dragging = False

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
        usable = max(1.0, node.bounds.width - 20.0)
        ratio = min(1.0, max(0.0, (pointer.x - node.bounds.x - 10.0) / usable))
        return self._set_value(self.minimum + ratio * (self.maximum - self.minimum))

    def _pointer_down(self, event) -> bool:
        if self.disabled:
            return False
        self._dragging = True
        return self._pointer_value(event)

    def _pointer_move(self, event) -> bool:
        if self.disabled or not self._dragging:
            return False
        return self._pointer_value(event)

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
        left, right = r.x + 10.0, r.right - 10.0
        center = r.y + r.height / 2.0
        track_width = max(1.0, right - left)
        active_color = self.theme.disabled_text if self.disabled else self.theme.primary
        renderer.draw_rect(left, center - 2.0, track_width, 4.0, self.theme.border, radius=2.0)
        thumb_x = left + track_width * self.percentage
        if self.percentage > 0.0:
            renderer.draw_rect(
                left, center - 2.0, max(0.0, thumb_x - left), 4.0, active_color, radius=2.0
            )
        renderer.draw_rect(thumb_x - 9.0, center - 9.0, 18.0, 18.0, self.theme.surface, radius=9.0)
        if hasattr(renderer, "draw_stroke_rect"):
            renderer.draw_stroke_rect(
                thumb_x - 9.0,
                center - 9.0,
                18.0,
                18.0,
                active_color,
                stroke_width=2.0,
                radius=9.0,
            )

    def build(self) -> LayoutNode:
        self._dragging = False
        track_h = _rules(self.theme).control_height("small")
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
            accessibility_actions=("decrement", "increment", "set_value"),
            on_pointer_down=None if self.disabled else self._pointer_down,
            on_pointer_move=None if self.disabled else self._pointer_move,
            on_pointer_up=None if self.disabled else self._pointer_up,
            on_pointer_leave=None if self.disabled else self._pointer_up,
            on_key_down=None if self.disabled else self._key_down,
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
    theme: NativeTheme = field(default_factory=NativeTheme)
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

    def _select(self, option: str) -> None:
        if self.disabled or option == self.value:
            return
        self.value = option
        for label, node in self._nodes.items():
            selected = label == option
            node.background = self.theme.surface if selected else self.theme.surface_variant
            node.text_color = self.theme.primary if selected else self.theme.foreground
            node.accessibility_selected = selected
        if self.on_change is not None:
            self.on_change(option)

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
                padding=Insets.symmetric(horizontal=r.space(3), vertical=r.space(2)),
                background=self.theme.surface if selected else self.theme.surface_variant,
                radius=self.theme.radius_small,
                role="radio",
                label=option,
                selected=selected,
                disabled=self.disabled,
                on_click=None if self.disabled else (lambda _event, item=option: self._select(item)),
            )
            node.on_key_down = None if self.disabled else self._key_down
            self._nodes[option] = node
            nodes.append(node)
        return LayoutNode.row(
            *nodes,
            spacing=r.space(1),
            padding=Insets.all(r.space(1)),
            background=self.theme.surface_variant,
            radius=self.theme.radius_medium,
            key=self.key,
            accessibility_role="radiogroup",
            accessibility_label="Selection",
            accessibility_orientation="horizontal",
        )


@dataclass
class RadioGroup:
    options: Sequence[str]
    value: str | None = None
    on_change: Callable[[str], None] | None = None
    direction: str = "column"
    disabled: bool = False
    theme: NativeTheme = field(default_factory=NativeTheme)
    key: str | None = None

    def __post_init__(self):
        if self.direction not in {"row", "column"}:
            raise ValueError("direction must be row or column")
        if isinstance(self.options, (str, bytes)):
            raise TypeError("RadioGroup options must be a sequence of strings")
        self.options = tuple(self.options)
        if not self.options or any(not isinstance(opt, str) or not opt for opt in self.options):
            raise ValueError("RadioGroup requires non-empty string options")
        if len(set(self.options)) != len(self.options):
            raise ValueError("RadioGroup options must be unique")
        if self.value is not None and self.value not in self.options:
            raise ValueError("RadioGroup value must match an option")
        if not isinstance(self.disabled, bool):
            raise TypeError("RadioGroup disabled must be a boolean")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("on_change must be callable")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        self._built_nodes: dict[str, LayoutNode] = {}

    def _select(self, option: str) -> None:
        if self.disabled or option == self.value:
            return
        self.value = option
        for item, node in self._built_nodes.items():
            node.text = f"{'◉' if item == option else '○'}  {item}"
            node.accessibility_selected = item == option
        if self.on_change is not None:
            self.on_change(option)

    def _key_down(self, event, current_option: str) -> bool:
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
        elif code in _ACTIVATE_KEYS:
            self._select(current_option)
            return True
        else:
            return False
        base = self.value if self.value in self.options else current_option
        index = self.options.index(base)
        self._select(self.options[(index + step) % len(self.options)])
        return True

    def build(self) -> LayoutNode:
        r = _rules(self.theme)
        children = []
        self._built_nodes = {}
        for option in self.options:
            selected = option == self.value
            glyph = "◉" if selected else "○"
            node = _text_node(
                f"{glyph}  {option}",
                color=self.theme.disabled_text if self.disabled else self.theme.foreground,
                size=self.theme.type_body_medium,
                font=self.theme.font,
                role="radio",
                label=option,
                selected=selected,
                disabled=self.disabled,
                on_click=None if self.disabled else (lambda _event, value=option: self._select(value)),
            )
            if not self.disabled:
                node.on_key_down = lambda event, opt=option: self._key_down(event, opt)
            self._built_nodes[option] = node
            children.append(node)
        factory = LayoutNode.row if self.direction == "row" else LayoutNode.column
        return factory(
            *children,
            spacing=r.space(3),
            key=self.key,
            accessibility_role="radiogroup",
            accessibility_orientation="horizontal" if self.direction == "row" else "vertical",
        )