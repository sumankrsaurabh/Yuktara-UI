"""Selection controls with shared touch targets, focus, and state colors."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Sequence

from layout import Alignment, Insets, LayoutNode, Size
from ._base import Component, _interactive, _row, _text_node
from ._lucide import paint_lucide_icon
from .display import Text, _as_node
from ._catalog import component_type


@dataclass
class Checkbox(Component):
    label: str
    checked: bool = False
    on_change: Callable[[bool], None] | None = None
    disabled: bool = False

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Checkbox label must be non-empty")
        if not isinstance(self.checked, bool):
            raise TypeError("checked must be a bool")
        if not isinstance(self.disabled, bool):
            raise TypeError("disabled must be a bool")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("on_change must be callable or None")

    def _toggle(self):
        if self.disabled:
            return False
        self.checked = not self.checked
        if hasattr(self, "_built_box"):
            box = self._built_box
            box.accessibility_checked = self.checked
            box.background = self.theme.primary if self.checked else self.theme.surface
            box.border_color = self.theme.primary if self.checked else self.theme.outline
        if hasattr(self, "_built_root"):
            self._built_root.accessibility_checked = self.checked
        if self.on_change:
            self.on_change(self.checked)
        return True

    def build(self):
        t = self.theme
        box = LayoutNode.box(width=20, height=20, radius=5,
                             background=t.primary if self.checked else t.surface,
                             border_color=t.primary if self.checked else t.outline,
                             border_width=1.5, accessibility_hidden=True,
                             accessibility_checked=self.checked,
                             accessibility_disabled=self.disabled)
        def paint_check(renderer, target):
            if self.checked:
                renderer.draw_rect(
                    target.bounds.x,
                    target.bounds.y,
                    target.bounds.width,
                    target.bounds.height,
                    t.primary,
                    radius=t.radius_extra_small,
                )
                paint_lucide_icon(renderer, "check", target.bounds, t.on_primary, 14)
        box.paint_callback = paint_check
        self._built_box = box
        caption = Text(self.label, theme=t).build()
        caption.accessibility_hidden = True
        root = _row(box, caption, spacing=t.space_2, min_height=t.minimum_touch_target,
                    key=self.key, accessibility_role="checkbox", accessibility_label=self.label,
                    accessibility_checked=self.checked, accessibility_disabled=self.disabled,
                    radius=t.radius_small)
        toggle = lambda _event=None: self._toggle()
        box.on_click = None if self.disabled else toggle
        caption.on_click = None if self.disabled else toggle
        _interactive(root, t, disabled=self.disabled, on_click=lambda _event=None: self._toggle())
        root.accessibility_checked = self.checked
        self._built_root = root
        return root


@dataclass
class Switch(Component):
    label: str
    checked: bool = False
    on_change: Callable[[bool], None] | None = None
    disabled: bool = False

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Switch label must be non-empty")
        if not isinstance(self.checked, bool):
            raise TypeError("checked must be a bool")
        if not isinstance(self.disabled, bool):
            raise TypeError("disabled must be a bool")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("on_change must be callable or None")

    def build(self):
        t = self.theme
        self._position = 1.0 if self.checked else 0.0
        try:
            from compose.animations import LocalAnimationClock
            self._clock = LocalAnimationClock.current
        except Exception:
            from compose.animations import DEFAULT_CLOCK
            self._clock = DEFAULT_CLOCK
        track = LayoutNode.box(width=48, height=48, accessibility_hidden=True)
        visual = LayoutNode.box(
            width=48,
            height=28,
            left=0,
            top=10,
            position="absolute",
            radius=14,
            background=t.primary if self.checked else t.surface_container_highest,
            border_color=None if self.checked else t.outline_variant,
            border_width=1,
        )
        knob_d = 20
        knob_x = 25 if self.checked else 3
        knob = LayoutNode.box(width=knob_d, height=knob_d, left=knob_x, top=4,
                              position="absolute",
                              radius=10, background=t.surface)
        knob.paint_callback = lambda renderer, target: renderer.draw_rect(
            target.bounds.x, target.bounds.y, target.bounds.width, target.bounds.height,
            t.surface, radius=t.radius_pill
        )
        visual.accessibility_hidden = True
        knob.accessibility_hidden = True
        visual.children.append(knob)
        track.children.append(visual)
        def toggle(_event=None):
            if self.disabled:
                return
            self.checked = not self.checked
            root.accessibility_checked = self.checked
            visual.background = t.primary if self.checked else t.surface_container_highest
            visual.border_color = None if self.checked else t.outline_variant
            target = 1.0 if self.checked else 0.0
            try:
                clock = self._clock
                start = self._position
                elapsed = [0.0]
                def step(dt):
                    elapsed[0] += dt
                    self._position = start + (target-start)*min(1.0, elapsed[0]/0.15)
                    knob.left = 3 + 22*self._position
                    if self._position == target:
                        return False
                    return True
                clock.register(step)
            except Exception:
                self._position = target
                knob.left = 25 if self.checked else 3
            if self.on_change:
                self.on_change(self.checked)
        caption = Text(self.label, theme=t).build()
        caption.accessibility_hidden = True
        root = _row(track, caption, spacing=t.space_3,
                    min_height=48, key=self.key, accessibility_role="switch",
                    accessibility_label=self.label, accessibility_checked=self.checked,
                    accessibility_disabled=self.disabled, radius=t.radius_small)
        click = None if self.disabled else toggle
        track.on_click = click
        visual.on_click = click
        knob.on_click = click
        caption.on_click = click
        _interactive(root, t, disabled=self.disabled, on_click=toggle)
        root.on_pointer_enter = lambda _event=None: setattr(visual, "border_color", t.primary)
        root.on_pointer_leave = lambda _event=None: setattr(
            visual, "border_color", None if self.checked else t.outline_variant
        )
        root.on_pointer_down = lambda _event=None: setattr(visual, "border_color", t.primary)
        root.on_pointer_up = lambda _event=None: setattr(
            visual, "border_color", None if self.checked else t.outline_variant
        )
        return root


@dataclass
class SegmentedControl(Component):
    options: Sequence[str]
    value: str | None = None
    on_change: Callable[[str], None] | None = None
    disabled: bool = False

    def build(self):
        t = self.theme
        options = tuple(self.options)
        if not options or any(not isinstance(o, str) or not o for o in options):
            raise ValueError("SegmentedControl requires non-empty options")
        if len(set(options)) != len(options):
            raise ValueError("SegmentedControl options must be unique")
        value = self.value or options[0]
        if value not in options:
            raise ValueError("value must be one of options")
        width = max(64, max(map(len, options)) * t.type_label_large * 0.6 + 16)
        children = []
        for i, option in enumerate(options):
            selected = value == option
            text = _text_node(option, color=t.primary if selected else t.foreground,
                              size=t.type_label_large, weight="semibold" if selected else "medium",
                              font=t.font, align="center", wrap=False)
            segment = LayoutNode.box(text, width=width, height=40,
                                     padding=Insets.symmetric(horizontal=t.space_2),
                                     background=t.surface if selected else None,
                                     radius=20 if selected else 0,
                                     accessibility_role="radio", accessibility_label=option,
                                     accessibility_selected=selected,
                                     accessibility_disabled=self.disabled,
                                     min_height=t.minimum_touch_target,
                                     on_click=None if self.disabled else lambda _e=None, v=option: self._choose(v))
            children.append(segment)
        root = LayoutNode.row(*children, spacing=0,
                              padding=Insets.symmetric(horizontal=2, vertical=2),
                              background=t.surface_variant, radius=24,
                              key=self.key, accessibility_role="radiogroup",
                              accessibility_label="Options", accessibility_value=value,
                              accessibility_disabled=self.disabled)
        root.min_height = 44
        root._segment_nodes = {o: n for o, n in zip(options, children)}
        self._active_value = value
        self._built_root = root
        return root

    def _choose(self, value):
        self.value = value
        if hasattr(self, "_built_root"):
            self._built_root.accessibility_value = value
            for option, node in self._built_root._segment_nodes.items():
                selected = option == value
                node.background = self.theme.surface if selected else None
                node.radius = 20 if selected else 0
                node.children[0].text_color = self.theme.primary if selected else self.theme.foreground
                node.accessibility_selected = selected
        if self.on_change:
            self.on_change(value)


@dataclass
class RadioGroup(Component):
    options: Sequence[str]
    value: str | None = None
    on_change: Callable[[str], None] | None = None
    direction: str = "column"
    label: str | None = None
    helper_text: str | None = None
    descriptions: dict | None = None
    error_text: str | None = None
    required: bool = False
    card_style: bool = False
    disabled: bool = False

    def __post_init__(self):
        super().__post_init__()
        options = tuple(self.options)
        if not options or any(not isinstance(v, str) or not v for v in options):
            raise ValueError("RadioGroup options must be non-empty strings")
        if len(set(options)) != len(options):
            raise ValueError("RadioGroup options must be unique")
        if self.value is not None and self.value not in options:
            raise ValueError("value must be one of options")
        if self.direction not in {"column", "row"}:
            raise ValueError("direction must be column or row")

    def build(self):
        t = self.theme
        rows = []
        if self.value is None:
            self.value = tuple(self.options)[0]
        self._built_options = {}
        for option in self.options:
            selected = option == self.value
            dot = LayoutNode.box(width=20, height=20, radius=10,
                                 background=t.primary if selected else t.surface,
                                 border_color=t.primary if selected else t.outline,
                                 border_width=1.5,
                                 paint_callback=(lambda r,n,s=selected: (
                                     r.draw_circle(n.bounds.x+n.bounds.width/2, n.bounds.y+n.bounds.height/2, n.bounds.width/2,
                                                   t.primary if s else t.surface),
                                     r.draw_circle(n.bounds.x+n.bounds.width/2, n.bounds.y+n.bounds.height/2, n.bounds.width/2-5,
                                                   t.surface if s else t.surface),
                                 )) if selected else None)
            label_text = Text(option, theme=t).build()
            description = None
            if self.descriptions:
                description_text = self.descriptions.get(option)
                if description_text:
                    description = Text(description_text, role="caption", theme=t).build()
            column = LayoutNode.column(label_text, *([description] if description else []), spacing=2)
            select = lambda _e=None, v=option: self._select(v)
            row = _row(dot, column, spacing=t.space_2,
                       padding=Insets.symmetric(horizontal=t.space_2, vertical=t.space_1),
                       min_height=44, accessibility_role="radio",
                       accessibility_label=option, accessibility_selected=selected,
                       accessibility_hint=(self.descriptions or {}).get(option),
                       accessibility_disabled=self.disabled,
                       radius=t.radius_small if self.card_style else t.radius_small,
                       background=t.primary_soft if selected and self.card_style else None,
                       border_color=t.primary if selected and self.card_style else None,
                       border_width=2 if selected and self.card_style else (1 if self.card_style else 0),
                       on_click=None if self.disabled else select)
            if not self.disabled:
                label_text.on_click = select
                label_text._radio_group_roving = True
                label_text.accessibility_role = "radio"
                if description is not None:
                    description.on_click = select
                    description._radio_group_roving = True
                    description.accessibility_role = "radio"
            row.focus_ring_color = t.focus
            row.focus_ring_width = 2
            row._radio_group_roving = True
            dot._radio_group_roving = True
            self._built_options[option] = row
            dot.focus_ring_color = t.focus
            dot.focus_ring_width = 2
            rows.append(row)
        factory = LayoutNode.row if self.direction == "row" else LayoutNode.column
        root = factory(*rows, spacing=t.space_2, key=self.key,
                       accessibility_role="radiogroup",
                       accessibility_label=self.label or "Options",
                       accessibility_hint=self.helper_text,
                       accessibility_invalid=bool(self.error_text),
                       accessibility_required=self.required,
                       accessibility_value=self.value,
                       accessibility_disabled=self.disabled)
        root._option_nodes = self._built_options
        self._built_root = root
        if self.helper_text or self.error_text:
            option_group = LayoutNode.column(*rows, spacing=t.space_2,
                                             accessibility_role="group",
                                             accessibility_label="Options")
            root.children.append(option_group)
        if self.helper_text:
            root.children.append(Text(self.helper_text, role="caption", color=t.muted, theme=t).build())
        if self.error_text:
            root.children.append(Text(self.error_text, role="caption", color=t.danger, theme=t).build())
        def key_down(event=None):
            if self.disabled:
                return False
            key_event = getattr(event, "key", None)
            code = getattr(key_event, "keycode", getattr(key_event, "code", None))
            from ._keys import _KEY_LEFT, _KEY_RIGHT, _KEY_UP, _KEY_DOWN
            options = tuple(self.options)
            if code not in {_KEY_LEFT, _KEY_RIGHT, _KEY_UP, _KEY_DOWN}:
                return False
            index = options.index(self.value) if self.value in options else 0
            index = (index + 1) % len(options) if code in {_KEY_RIGHT, _KEY_DOWN} else (index - 1) % len(options)
            self._select(options[index])
            target = self._built_options.get(options[index])
            if target is not None:
                target.focus_visible = True
            return True
        root.on_key_down = key_down
        return root

    def _select(self, value):
        if self.disabled:
            return
        self.value = value
        if hasattr(self, "_built_root"):
            self._built_root.accessibility_value = value
            for option, node in self._built_root._option_nodes.items():
                selected = option == value
                node.accessibility_selected = selected
                if self.card_style:
                    node.background = self.theme.primary_soft if selected else None
                    node.border_color = self.theme.primary if selected else None
                    node.border_width = 2 if selected else 1
        if self.on_change:
            self.on_change(value)


@dataclass
class Slider(Component):
    value: float = 0
    minimum: float = 0
    maximum: float = 100
    step: float | None = None
    width: float = 240
    on_change: Callable[[float], None] | None = None
    disabled: bool = False

    def __post_init__(self):
        super().__post_init__()
        for name in ("value", "minimum", "maximum"):
            number = getattr(self, name)
            if isinstance(number, bool) or not isinstance(number, (int, float)):
                raise TypeError(f"{name} must be a number")
        if self.maximum <= self.minimum:
            raise ValueError("maximum must be greater than minimum")
        if isinstance(self.width, bool) or not isinstance(self.width, (int, float)) or self.width <= 0:
            raise ValueError("width must be a positive number")
        if self.step is not None and (isinstance(self.step, bool) or not isinstance(self.step, (int, float)) or self.step <= 0):
            raise ValueError("step must be a positive number or None")
        if not self.minimum <= self.value <= self.maximum:
            raise ValueError("value must be within minimum and maximum")

    def build(self):
        t = self.theme
        fraction = 0 if self.maximum <= self.minimum else min(1, max(0, (self.value-self.minimum)/(self.maximum-self.minimum)))
        track = LayoutNode.box(width=self.width, height=t.control_height_medium, radius=2, background=None,
                               accessibility_role="slider", accessibility_range_min=self.minimum,
                               accessibility_range_max=self.maximum, accessibility_range_value=self.value,
                               accessibility_disabled=self.disabled,
                               focus_ring_color=t.focus, focus_ring_width=2)
        rail = LayoutNode.box(width=self.width, height=4, radius=2, background=t.primary_soft,
                              position="absolute", top=t.control_height_medium/2-2)
        fill = LayoutNode.box(width=f"{fraction*100}%", height=4, background=t.primary, radius=2)
        rail.children.append(fill)
        track.children.append(rail)
        thumb = LayoutNode.box(width=20, height=20, left=max(0, (self.width-20)*fraction), top=t.control_height_medium/2-10,
                               position="absolute",
                               radius=10, background=t.primary, border_color=t.surface, border_width=2)
        track.children.append(thumb)
        self._track = track
        self._thumb = thumb
        track.on_pointer_down = None if self.disabled else self._pointer
        track.on_pointer_move = None if self.disabled else self._pointer
        track.on_key_down = None if self.disabled else self._key_down
        return track

    def _set_value(self, value):
        if self.disabled:
            return
        value = min(self.maximum, max(self.minimum, value))
        if self.step:
            value = self.minimum + round((value - self.minimum) / self.step) * self.step
            value = min(self.maximum, max(self.minimum, value))
        self.value = value
        if hasattr(self, "_track"):
            fraction = (value-self.minimum)/(self.maximum-self.minimum)
            self._track.accessibility_range_value = value
            if self._track.children:
                rail = self._track.children[0]
                if rail.children:
                    rail.children[0].width = f"{fraction*100}%"
            self._thumb.left = max(0, (self.width-20)*fraction)
        if self.on_change:
            self.on_change(value)

    def _pointer(self, event=None):
        pointer = getattr(event, "pointer", None)
        if pointer is None:
            return
        bounds = getattr(getattr(self, "_track", None), "bounds", None)
        if bounds is None:
            return
        fraction = min(1, max(0, (pointer.x-bounds.x)/(bounds.width or 1)))
        self._set_value(self.minimum + fraction*(self.maximum-self.minimum))

    def _key_down(self, event=None):
        from ._keys import _KEY_LEFT, _KEY_RIGHT, _KEY_HOME, _KEY_END
        code = getattr(getattr(event, "key", None), "code", None)
        step = self.step or (self.maximum-self.minimum)/100
        if code == _KEY_LEFT:
            self._set_value(self.value-step)
        elif code == _KEY_RIGHT:
            self._set_value(self.value+step)
        elif code == _KEY_HOME:
            self._set_value(self.minimum)
        elif code == _KEY_END:
            self._set_value(self.maximum)


TriStateCheckbox = Checkbox
RadioButton = component_type("RadioButton", "chip")
Toggle = Switch
ChoiceChip = component_type("ChoiceChip", "chip")
FilterChip = component_type("FilterChip", "chip")
InputChip = component_type("InputChip", "chip")
SuggestionChip = component_type("SuggestionChip", "chip")
SelectableCard = component_type("SelectableCard", "surface")
SelectionGroup = component_type("SelectionGroup", "row")
MultiSelect = component_type("MultiSelect", "field")
VerticalSlider = component_type("VerticalSlider", "field")
VolumeSlider = component_type("VolumeSlider", "field")
BrightnessSlider = component_type("BrightnessSlider", "field")

__all__ = ["BrightnessSlider", "Checkbox", "ChoiceChip", "FilterChip", "InputChip", "MultiSelect", "RadioButton", "RadioGroup", "SegmentedControl", "SelectableCard", "SelectionGroup", "Slider", "SuggestionChip", "Switch", "Toggle", "TriStateCheckbox", "VerticalSlider", "VolumeSlider"]
