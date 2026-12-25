"""Selection controls with shared touch targets, focus, and state colors."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Sequence

from core.design_rules import inner_radius
from layout import Alignment, Insets, LayoutNode, Size
from ._base import WidgetComponent, _animate_node_bg, _animate_node_border, _animate_spring, _blend_colors, _interactive, _row, _text_node
from ._lucide import paint_lucide_icon
from .display import Text, _as_node
from ._catalog import component_type


@dataclass
class Checkbox(WidgetComponent):
    label: str
    checked: bool | None = False
    on_change: Callable[[bool], None] | None = None
    disabled: bool = False
    indeterminate: bool = False
    description: str | None = None

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Checkbox label must be non-empty")
        if self.checked is not None and not isinstance(self.checked, bool):
            raise TypeError("checked must be a bool or None")
        if not isinstance(self.disabled, bool) or not isinstance(self.indeterminate, bool):
            raise TypeError("disabled and indeterminate must be bools")
        if self.checked is None:
            self.indeterminate = True
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("on_change must be callable or None")

    def _is_active(self) -> bool:
        return bool(self.checked) or self.indeterminate

    def _advance(self):
        if self.indeterminate:
            self.indeterminate = False
            self.checked = True
        else:
            self.checked = not bool(self.checked)

    def _toggle(self):
        if self.disabled:
            return False
        self._advance()
        active = self._is_active()
        if hasattr(self, "_built_box"):
            box = self._built_box
            box.accessibility_checked = None if self.indeterminate else bool(self.checked)
            _animate_node_bg(box, self.theme.primary if active else self.theme.surface, 0.14)
            box.border_color = self.theme.primary if active else self.theme.outline
            box.border_width = 0 if active else 1
        if hasattr(self, "_built_root"):
            self._built_root.accessibility_checked = None if self.indeterminate else bool(self.checked)
        if self.on_change:
            self.on_change(None if self.indeterminate else bool(self.checked))
        return True

    def build(self):
        t = self.theme
        active = self._is_active()
        box_bg = (
            t.disabled_surface if self.disabled
            else (t.primary if active else t.surface)
        )
        box_border = (
            t.border if self.disabled
            else (t.primary if active else t.outline_variant)
        )
        check_fg = t.disabled_text if self.disabled else t.on_primary
        box = LayoutNode.box(
            width=20, height=20,
            radius=6,
            background=box_bg,
            border_color=box_border,
            border_width=0 if (active and not self.disabled) else 1,
            accessibility_hidden=True,
            accessibility_checked=None if self.indeterminate else bool(self.checked),
            accessibility_disabled=self.disabled,
        )

        def paint_check(renderer, target):
            if self.indeterminate:
                paint_lucide_icon(renderer, "minus", target.bounds, check_fg, 14)
            elif self.checked:
                paint_lucide_icon(renderer, "check", target.bounds, check_fg, 14)

        box.paint_callback = paint_check
        self._built_box = box
        label_nodes = [
            Text(self.label, color=t.disabled_text if self.disabled else t.foreground, theme=t).build()
        ]
        if self.description:
            label_nodes.append(
                Text(self.description, role="caption",
                     color=t.disabled_text if self.disabled else t.muted, theme=t).build()
            )
        for item in label_nodes:
            item.accessibility_hidden = True
        text_col = label_nodes[0] if len(label_nodes) == 1 else LayoutNode.column(*label_nodes, spacing=2)
        root = _row(
            box, text_col, spacing=t.space_2,
            padding=Insets.symmetric(horizontal=t.space_2, vertical=t.space_1),
            min_height=t.minimum_touch_target,
            key=self.key, accessibility_role="checkbox", accessibility_label=self.label,
            accessibility_checked=None if self.indeterminate else bool(self.checked),
            accessibility_disabled=self.disabled,
            radius=t.radius_small,
        )
        def toggle(_event=None):
            return self._toggle()
        box.on_click = None if self.disabled else toggle
        for item in label_nodes:
            item.on_click = None if self.disabled else toggle
        _interactive(root, t, disabled=self.disabled, on_click=toggle)
        root.accessibility_checked = None if self.indeterminate else bool(self.checked)
        self._built_root = root
        return self.apply_modifier(root)


@dataclass
class Switch(WidgetComponent):
    label: str
    checked: bool = False
    on_change: Callable[[bool], None] | None = None
    disabled: bool = False
    show_icon: bool = False

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Switch label must be non-empty")
        if not isinstance(self.checked, bool):
            raise TypeError("checked must be a bool")
        if not isinstance(self.disabled, bool) or not isinstance(self.show_icon, bool):
            raise TypeError("disabled and show_icon must be bools")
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
        track = LayoutNode.box(width=50, height=48, accessibility_hidden=True)
        visual_bg = (
            t.disabled_surface if self.disabled
            else (t.primary if self.checked else t.surface_container_highest)
        )
        visual_border = (
            t.border if self.disabled
            else (None if self.checked else t.outline_variant)
        )
        visual = LayoutNode.box(
            width=50,
            height=30,
            left=0,
            top=9,
            position="absolute",
            radius=15,
            background=visual_bg,
            border_color=visual_border,
            border_width=0 if (self.checked and not self.disabled) else 1,
        )
        knob_d = 26
        knob_x = 22 if self.checked else 2
        knob_bg = t.disabled_text if self.disabled else t.surface
        knob = LayoutNode.box(
            width=knob_d,
            height=knob_d,
            left=knob_x,
            top=2,
            position="absolute",
            radius=13,
            background=knob_bg,
        )
        if not self.disabled:
            knob.shadow_elevation = 1
        if self.show_icon:
            knob.paint_callback = lambda r, n: (
                paint_lucide_icon(r, "check", n.bounds, t.primary if not self.disabled else t.disabled_surface, 14)
                if self.checked else None
            )
        visual.accessibility_hidden = True
        knob.accessibility_hidden = True
        visual.children.append(knob)
        track.children.append(visual)

        def _apply_knob_metrics(pos: float, *, pressed: bool = False):
            self._position = pos
            knob.left = 2 + 20 * pos

        def toggle(_event=None):
            if self.disabled:
                return
            self.checked = not self.checked
            root.accessibility_checked = self.checked
            _animate_node_bg(visual, t.primary if self.checked else t.surface_container_highest, 0.18)
            visual.border_color = None if self.checked else t.outline_variant
            visual.border_width = 0 if self.checked else 1
            target = 1.0 if self.checked else 0.0
            _animate_spring(
                knob, "switch_pos", self._position, target,
                _apply_knob_metrics, damping_ratio=0.72, stiffness=380.0,
            )
            if self.on_change:
                self.on_change(self.checked)

        caption = Text(self.label, color=t.disabled_text if self.disabled else t.foreground, theme=t).build()
        caption.accessibility_hidden = True
        root = _row(track, caption, spacing=t.space_3,
                    padding=Insets.symmetric(horizontal=t.space_2),
                    min_height=48, key=self.key, accessibility_role="switch",
                    accessibility_label=self.label, accessibility_checked=self.checked,
                    accessibility_disabled=self.disabled, radius=t.radius_small)
        click = None if self.disabled else toggle
        track.on_click = click
        visual.on_click = click
        knob.on_click = click
        caption.on_click = click
        _interactive(root, t, disabled=self.disabled, on_click=toggle)
        if not self.disabled:
            root.on_pointer_enter = lambda _event=None: setattr(knob, "shadow_elevation", 2)
            root.on_pointer_leave = lambda _event=None: setattr(knob, "shadow_elevation", 1)
            root.on_pointer_down = lambda _event=None: setattr(knob, "shadow_elevation", 1)
            root.on_pointer_up = lambda _event=None: setattr(knob, "shadow_elevation", 2)
        return self.apply_modifier(root)


@dataclass
class SegmentedControl(WidgetComponent):
    options: Sequence[str]
    value: str | None = None
    on_change: Callable[[str], None] | None = None
    disabled: bool = False
    size: str = "medium"
    expand: bool = False

    def build(self):
        t = self.theme
        if self.size not in {"small", "medium"}:
            raise ValueError("SegmentedControl size must be 'small' or 'medium'")
        options = tuple(self.options)
        if not options or any(not isinstance(o, str) or not o for o in options):
            raise ValueError("SegmentedControl requires non-empty options")
        if len(set(options)) != len(options):
            raise ValueError("SegmentedControl options must be unique")
        value = self.value or options[0]
        if value not in options:
            raise ValueError("value must be one of options")
        is_small = self.size == "small"
        seg_h = 28 if is_small else 36
        font_sz = t.type_label_medium if is_small else t.type_label_large
        h_pad = t.space_2 if is_small else t.space_3
        segment_width = None if self.expand else max(
            44.0 if is_small else 48.0,
            round(max(len(option) for option in options) * font_sz * 0.58 + (16.0 if is_small else 24.0)),
        )
        children = []
        outer_r = t.radius_medium
        track_pad = 3.0
        seg_r = inner_radius(outer_r, track_pad, minimum=4.0)
        for i, option in enumerate(options):
            selected = value == option
            text = _text_node(option, color=t.foreground if selected else t.muted,
                              size=font_sz, weight="semibold" if selected else "medium",
                              font=t.font, align="center", wrap=False)
            segment = LayoutNode.box(text, width=segment_width, height=seg_h,
                                     min_height=seg_h,
                                     weight=1 if self.expand else 0,
                                     align=Alignment.CENTER,
                                     padding=Insets.symmetric(horizontal=h_pad),
                                     background=t.surface if selected else None,
                                     radius=seg_r,
                                     accessibility_role="radio", accessibility_label=option,
                                     accessibility_selected=selected,
                                     accessibility_disabled=self.disabled,
                                     focus_ring_color=None if self.disabled else t.focus,
                                     focus_ring_width=2,
                                     on_click=None if self.disabled else lambda _e=None, v=option: self._choose(v))
            if not self.disabled:
                def seg_key(event=None, idx=i):
                    from ._keys import _KEY_LEFT, _KEY_RIGHT
                    code = getattr(getattr(event, "key", None), "keycode", None)
                    if code in (_KEY_LEFT, _KEY_RIGHT):
                        nxt = (idx - 1 if code == _KEY_LEFT else idx + 1) % len(options)
                        self._choose(options[nxt])
                        return True
                    return False
                segment.on_key_down = seg_key
            if selected:
                segment.shadow_elevation = 1
            children.append(segment)
        root = LayoutNode.row(*children, spacing=2,
                              padding=Insets.all(3),
                              cross_align=Alignment.CENTER,
                              background=t.surface_container,
                              border_color=t.outline_variant,
                              border_width=1,
                              radius=t.radius_medium,
                              key=self.key, accessibility_role="radiogroup",
                              accessibility_label="Options", accessibility_value=value,
                              accessibility_disabled=self.disabled)
        root.min_height = seg_h + 6
        root._segment_nodes = {o: n for o, n in zip(options, children)}
        self._active_value = value
        self._built_root = root
        return self.apply_modifier(root)

    def _choose(self, value):
        self.value = value
        if hasattr(self, "_built_root"):
            self._built_root.accessibility_value = value
            for option, node in self._built_root._segment_nodes.items():
                selected = option == value
                _animate_node_bg(node, self.theme.surface if selected else None, 0.14)
                node.shadow_elevation = 1 if selected else 0
                node.children[0].text_color = self.theme.foreground if selected else self.theme.muted
                node.children[0].font_weight = "semibold" if selected else "medium"
                node.accessibility_selected = selected
        if self.on_change:
            self.on_change(value)


@dataclass
class RadioGroup(WidgetComponent):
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
                                 background=t.surface,
                                 border_color=t.primary if selected else t.outline,
                                 border_width=6 if selected else 1.5)
            label_text = Text(option, theme=t).build()
            description = None
            if self.descriptions:
                description_text = self.descriptions.get(option)
                if description_text:
                    description = Text(description_text, role="caption", theme=t).build()
            column = LayoutNode.column(label_text, *([description] if description else []), spacing=2)
            def select(_e=None, v=option):
                return self._select(v)
            row = _row(dot, column, spacing=t.space_2,
                       padding=Insets.symmetric(horizontal=t.space_3 if self.card_style else t.space_2,
                                                vertical=t.space_2 if self.card_style else t.space_1),
                       min_height=44, accessibility_role="radio",
                       accessibility_label=option, accessibility_selected=selected,
                       accessibility_hint=(self.descriptions or {}).get(option),
                       accessibility_disabled=self.disabled,
                       radius=t.radius_medium if self.card_style else t.radius_small,
                       background=t.primary_soft if selected and self.card_style else (t.surface if self.card_style else None),
                       border_color=t.primary if selected and self.card_style else (t.outline_variant if self.card_style else None),
                       border_width=2 if selected and self.card_style else (1 if self.card_style else 0),
                       on_click=None if self.disabled else select)
            if self.card_style and not self.disabled:
                row.shadow_elevation = 1
            dot._radio_dot = True
            row._dot_node = dot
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
                dot = getattr(node, "_dot_node", None)
                if dot is not None:
                    dot.border_color = self.theme.primary if selected else self.theme.outline
                    dot.border_width = 6 if selected else 1.5
                if self.card_style:
                    node.background = self.theme.primary_soft if selected else self.theme.surface
                    node.border_color = self.theme.primary if selected else self.theme.outline_variant
                    node.border_width = 2 if selected else 1
        if self.on_change:
            self.on_change(value)


@dataclass
class Slider(WidgetComponent):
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
        thumb_size = 20.0
        thumb_r = thumb_size / 2.0
        usable = max(1.0, self.width - thumb_size)
        fill_width = 0.0 if fraction <= 0.0 else (self.width if fraction >= 1.0 else thumb_r + usable * fraction)
        track = LayoutNode.box(width=self.width, height=t.control_height_medium,
                               radius=t.control_height_medium / 2, background=None,
                               accessibility_role="slider", accessibility_range_min=self.minimum,
                               accessibility_range_max=self.maximum, accessibility_range_value=self.value,
                               accessibility_disabled=self.disabled,
                               focus_ring_color=None if self.disabled else t.focus,
                               focus_ring_width=0 if self.disabled else 2)
        rail = LayoutNode.box(width=self.width, height=4, radius=2,
                              background=t.disabled_surface if self.disabled else t.surface_container_highest,
                              position="absolute", top=t.control_height_medium / 2 - 2)
        fill = LayoutNode.box(width=fill_width, height=4,
                              background=t.disabled_text if self.disabled else t.primary, radius=2)
        rail.children.append(fill)
        track.children.append(rail)
        thumb = LayoutNode.box(width=thumb_size, height=thumb_size,
                               left=usable * fraction, top=t.control_height_medium / 2 - thumb_r,
                               position="absolute",
                               radius=thumb_r,
                               background=t.disabled_surface if self.disabled else 0xFFFFFFFF,
                               border_color=t.border if self.disabled else (0x33FFFFFF if t.is_dark else t.outline_variant),
                               border_width=1)
        if not self.disabled:
            thumb.shadow_elevation = 2
        track.children.append(thumb)
        self._track = track
        self._thumb = thumb
        self._dragging = False
        if not self.disabled:
            def _on_down(event=None):
                self._dragging = True
                thumb.shadow_elevation = 3
                _animate_node_border(thumb, t.primary, 0.08)
                self._pointer(event, animate=True)

            def _on_move(event=None):
                pointer = getattr(event, "pointer", None)
                buttons = getattr(pointer, "buttons", 0) if pointer is not None else 0
                if not (self._dragging or buttons):
                    return
                self._pointer(event, animate=False)

            def _on_up(_event=None):
                self._dragging = False
                thumb.shadow_elevation = 2
                _animate_node_border(thumb, t.outline_variant, 0.14)

            def _on_enter(_event=None):
                thumb.shadow_elevation = 3
                _animate_node_border(thumb, t.outline, 0.12)

            def _on_leave(event=None):
                pointer = getattr(event, "pointer", None)
                buttons = getattr(pointer, "buttons", 0) if pointer is not None else 0
                if not buttons:
                    self._dragging = False
                    thumb.shadow_elevation = 2
                    _animate_node_border(thumb, t.outline_variant, 0.14)

            track.on_pointer_down = _on_down
            track.on_pointer_move = _on_move
            track.on_pointer_up = _on_up
            track.on_pointer_cancel = _on_up
            track.on_pointer_enter = _on_enter
            track.on_pointer_leave = _on_leave
            track.on_key_down = self._key_down
        return self.apply_modifier(track)

    def _set_value(self, value, *, animate: bool = False):
        if self.disabled:
            return
        old_value = self.value
        value = min(self.maximum, max(self.minimum, value))
        if self.step:
            value = self.minimum + round((value - self.minimum) / self.step) * self.step
            value = min(self.maximum, max(self.minimum, value))
        self.value = value
        if hasattr(self, "_track"):
            old_frac = (old_value - self.minimum) / (self.maximum - self.minimum)
            fraction = (value - self.minimum) / (self.maximum - self.minimum)
            self._track.accessibility_range_value = value
            thumb_size = 20.0
            thumb_r = thumb_size / 2.0
            usable = max(1.0, self.width - thumb_size)

            def _apply_fraction(f: float):
                f = min(1.0, max(0.0, f))
                if self._track.children:
                    rail = self._track.children[0]
                    if rail.children:
                        rail.children[0].width = 0.0 if f <= 0.0 else (self.width if f >= 1.0 else thumb_r + usable * f)
                self._thumb.left = usable * f

            if animate:
                _animate_spring(
                    self._thumb, "slider_frac", old_frac, fraction,
                    _apply_fraction, damping_ratio=0.82, stiffness=420.0,
                )
            else:
                _apply_fraction(fraction)
        if self.on_change:
            self.on_change(value)

    def _pointer(self, event=None, *, animate: bool = False):
        pointer = getattr(event, "pointer", None)
        if pointer is None:
            return
        bounds = getattr(getattr(self, "_track", None), "bounds", None)
        if bounds is None:
            return
        thumb_size = 20.0
        thumb_r = thumb_size / 2.0
        usable = max(1.0, (bounds.width or self.width) - thumb_size)
        fraction = min(1.0, max(0.0, (pointer.x - (bounds.x + thumb_r)) / usable))
        self._set_value(self.minimum + fraction * (self.maximum - self.minimum), animate=animate)

    def _key_down(self, event=None):
        from ._keys import _KEY_LEFT, _KEY_RIGHT, _KEY_HOME, _KEY_END
        key = getattr(event, "key", None)
        code = getattr(key, "keycode", getattr(key, "code", None))
        step = self.step or (self.maximum-self.minimum)/100
        if code == _KEY_LEFT:
            self._set_value(self.value-step, animate=True)
            return True
        elif code == _KEY_RIGHT:
            self._set_value(self.value+step, animate=True)
            return True
        elif code == _KEY_HOME:
            self._set_value(self.minimum, animate=True)
            return True
        elif code == _KEY_END:
            self._set_value(self.maximum, animate=True)
            return True
        return False


@dataclass
class Chip(WidgetComponent):
    title: str = ""
    variant: str = "outlined"
    selected: bool = False
    disabled: bool = False
    leading_icon: str | None = None
    trailing_icon: str | None = None
    on_click: Callable | None = None
    on_remove: Callable | None = None
    elevated: bool = False
    shape: str = "pill"
    label: str | None = None
    show_checkmark: bool = True

    def __post_init__(self):
        super().__post_init__()
        if self.label is not None and not self.title:
            self.title = self.label
        if not isinstance(self.title, str):
            raise TypeError("Chip title must be a string")

    def build(self):
        t = self.theme
        text_label = self.label or self.title
        if self.disabled:
            bg = t.disabled_surface if (self.selected or self.elevated or self.variant == "filled") else None
            fg = t.disabled_text
            border = t.border if self.variant == "outlined" else None
        elif self.selected:
            bg = t.primary_soft
            fg = t.primary
            border = t.primary
        elif self.variant in {"filled", "tonal"}:
            bg = t.surface_container
            fg = t.foreground
            border = None
        else:
            bg = t.surface
            fg = t.foreground
            border = t.outline_variant

        content = []
        effective_leading = "check" if (self.selected and self.show_checkmark and not self.leading_icon) else self.leading_icon
        if effective_leading:
            lead = LayoutNode.box(width=18, height=18, accessibility_hidden=True)
            lead.paint_callback = lambda r, n: paint_lucide_icon(r, effective_leading, n.bounds, fg, 16)
            content.append(lead)
        content.append(
            _text_node(
                text_label,
                color=fg,
                size=t.type_label_large,
                weight="semibold" if self.selected else "medium",
                font=t.font,
                wrap=False,
            )
        )
        if self.on_remove and not self.disabled:
            remove_btn = LayoutNode.box(
                width=20, height=20, radius=10,
                accessibility_role="button",
                accessibility_label=f"Remove {text_label}",
                on_click=lambda _e=None: self.on_remove(),
            )
            remove_btn.paint_callback = lambda r, n: paint_lucide_icon(r, "x", n.bounds, fg, 14)
            content.append(remove_btn)
        elif self.trailing_icon:
            trail = LayoutNode.box(width=18, height=18, accessibility_hidden=True)
            trail.paint_callback = lambda r, n: paint_lucide_icon(r, self.trailing_icon, n.bounds, fg, 16)
            content.append(trail)

        radius = t.radius_pill if self.shape == "pill" else t.radius_small
        pill = _row(
            *content,
            spacing=t.space_1 + 2,
            padding=Insets.symmetric(horizontal=t.space_3, vertical=t.space_1),
            height=32,
            min_height=32,
            background=bg,
            border_color=border,
            border_width=1 if border is not None else 0,
            radius=radius,
            key=self.key,
            accessibility_role="button" if (self.on_click or self.selected is not None) else "text",
            accessibility_label=text_label,
            accessibility_selected=self.selected,
            accessibility_disabled=self.disabled,
        )
        if self.elevated and not self.disabled:
            pill.shadow_elevation = 1
        _interactive(pill, t, disabled=self.disabled, on_click=self.on_click, tint=fg)
        return self.apply_modifier(pill)


@dataclass
class ChoiceChip(Chip):
    pass


@dataclass
class FilterChip(Chip):
    show_checkmark: bool = True


@dataclass
class InputChip(Chip):
    variant: str = "outlined"


@dataclass
class SuggestionChip(Chip):
    variant: str = "outlined"
    show_checkmark: bool = False


@dataclass
class RadioButton(WidgetComponent):
    label: str = ""
    selected: bool = False
    on_select: Callable[[], None] | None = None
    on_click: Callable | None = None
    disabled: bool = False

    def build(self):
        t = self.theme
        dot = LayoutNode.box(
            width=20, height=20,
            radius=10,
            background=t.disabled_surface if self.disabled else t.surface,
            border_color=(t.border if self.disabled else (t.primary if self.selected else t.outline_variant)),
            border_width=6 if self.selected else 1,
            accessibility_hidden=True,
        )
        caption = Text(
            self.label,
            color=t.disabled_text if self.disabled else t.foreground,
            theme=t,
        ).build() if self.label else None
        if caption is not None:
            caption.accessibility_hidden = True
        items = [dot] + ([caption] if caption is not None else [])
        def activate(_e=None):
            if self.disabled:
                return
            self.selected = True
            dot.border_color = t.primary
            dot.border_width = 6
            root.accessibility_selected = True
            if self.on_select:
                self.on_select()
            if self.on_click:
                self.on_click(_e)
        root = _row(
            *items,
            spacing=t.space_2,
            padding=Insets.symmetric(horizontal=t.space_2, vertical=t.space_1),
            min_height=t.minimum_touch_target,
            key=self.key,
            accessibility_role="radio",
            accessibility_label=self.label or "Option",
            accessibility_selected=self.selected,
            accessibility_disabled=self.disabled,
            radius=t.radius_small,
        )
        _interactive(root, t, disabled=self.disabled, on_click=activate)
        return self.apply_modifier(root)


@dataclass
class RatingBar(WidgetComponent):
    value: float = 0.0
    maximum: int = 5
    on_change: Callable[[float], None] | None = None
    disabled: bool = False
    size: float = 24.0

    def build(self):
        t = self.theme
        stars = []
        for idx in range(1, self.maximum + 1):
            filled = self.value >= idx
            star = LayoutNode.box(
                width=self.size + 8,
                height=max(32, self.size + 8),
                radius=t.radius_small,
                accessibility_role="button",
                accessibility_label=f"{idx} of {self.maximum} stars",
                accessibility_selected=filled,
                accessibility_disabled=self.disabled,
            )
            star.paint_callback = lambda r, n, i=idx: r.draw_circle(
                n.bounds.x + n.bounds.width / 2,
                n.bounds.y + n.bounds.height / 2,
                self.size * 0.36,
                t.warning if self.value >= i else t.outline_variant,
                stroke_width=None if self.value >= i else 1.5,
            )
            if not self.disabled:
                def choose(_e=None, val=float(idx)):
                    self.value = val
                    root.accessibility_range_value = val
                    if self.on_change:
                        self.on_change(val)
                _interactive(star, t, on_click=choose, tint=t.warning)
            stars.append(star)
        root = _row(
            *stars,
            spacing=2,
            key=self.key,
            accessibility_role="slider",
            accessibility_label="Rating",
            accessibility_range_min=0,
            accessibility_range_max=self.maximum,
            accessibility_range_value=self.value,
        )
        return self.apply_modifier(root)


@dataclass
class VolumeSlider(Slider):
    value: float = 65.0
    title: str | None = "Volume"


@dataclass
class BrightnessSlider(Slider):
    value: float = 80.0
    title: str | None = "Brightness"


@dataclass
class SelectableCard(WidgetComponent):
    title: str = "Option"
    subtitle: str | None = None
    selected: bool = False
    on_click: Callable | None = None

    def build(self):
        from .surfaces import Card
        return Card(
            title=self.title, subtitle=self.subtitle,
            selected=self.selected, on_click=self.on_click or (lambda _e=None: None),
            theme=self.theme, key=self.key,
        ).build()


@dataclass
class SelectionGroup(WidgetComponent):
    children: Sequence[Any] = ()
    title: str | None = None

    def build(self):
        return self.apply_modifier(
            _row(*[_as_node(c) for c in self.children], spacing=self.theme.space_2,
                 flex_wrap=True, wrap_spacing=self.theme.space_2, key=self.key,
                 accessibility_role="group", accessibility_label=self.title or "Selection group")
        )


class RatingIndicator(RatingBar):
    def build(self):
        node = super().build()
        node.accessibility_role = "image"
        node.accessibility_label = f"{self.value} of {self.maximum} stars"
        node.accessibility_read_only = True
        for star in node.children:
            star.on_click = None
            star.accessibility_hidden = True
        return node


@dataclass
class TriStateCheckbox(Checkbox):
    """Cycle unchecked, checked and mixed, emitting False, True and None."""
    on_change: Callable[[bool | None], None] | None = None

    def _advance(self):
        self.checked = False if self.indeterminate else None if self.checked else True
        self.indeterminate = self.checked is None


Toggle = Switch
@dataclass
class MultiSelect(WidgetComponent):
    items: Sequence[str] = ()
    selected: Sequence[str] = ()
    on_change: Callable | None = None
    disabled: bool = False

    def build(self):
        if len(set(self.items)) != len(self.items) or not set(self.selected).issubset(self.items):
            raise ValueError("Expected unique options and valid selections")
        def toggle(item, checked):
            values = set(self.selected)
            (values.add if checked else values.discard)(item)
            self.selected = tuple(x for x in self.items if x in values)
            if self.on_change:
                self.on_change(self.selected)
        return LayoutNode.column(*(Checkbox(item, item in self.selected,
            lambda checked, item=item: toggle(item, checked), disabled=self.disabled,
            theme=self.theme).build() for item in self.items), key=self.key, accessibility_role="group")


@dataclass
class VerticalSlider(Slider):
    height: float = 240

    def build(self):
        from ._keys import _KEY_UP, _KEY_DOWN
        if self.height <= 20:
            raise ValueError("Height must exceed thumb diameter")
        def paint(renderer, node):
            b = node.bounds
            x = b.x + b.width/2
            span = b.height - 20
            fraction = (self.value-self.minimum)/(self.maximum-self.minimum)
            renderer.draw_rect(x-2, b.y+10, 4, span, self.theme.outline_variant)
            renderer.draw_circle(x, b.y+10+span*(1-fraction), 10, self.theme.primary)
        def point(event):
            b = node.bounds
            fraction = 1-(event.pointer.y-b.y-10)/max(1, b.height-20)
            self._set_value(self.minimum+fraction*(self.maximum-self.minimum))
            node.accessibility_range_value = self.value
        def key(event):
            code = event.key.keycode
            if code not in (_KEY_UP, _KEY_DOWN):
                return False
            self._set_value(self.value+(1 if code == _KEY_UP else -1)*(self.step or (self.maximum-self.minimum)/100))
            node.accessibility_range_value = self.value
            return True
        node = LayoutNode.box(width=44, height=self.height, paint_callback=paint, key=self.key,
            accessibility_role="slider", accessibility_orientation="vertical", accessibility_disabled=self.disabled,
            accessibility_range_min=self.minimum, accessibility_range_max=self.maximum,
            accessibility_range_value=self.value)
        if not self.disabled:
            node.on_pointer_up = lambda e: setattr(node, "on_pointer_move", None)
            def start(event):
                node.on_pointer_move = point
                point(event)
            node.on_pointer_down = start
            node.on_key_down = key
        return node

__all__ = [
    "BrightnessSlider", "Checkbox", "Chip", "ChoiceChip", "FilterChip",
    "InputChip", "MultiSelect", "RadioButton", "RadioGroup", "RatingBar",
    "RatingIndicator", "SegmentedControl", "SelectableCard", "SelectionGroup",
    "Slider", "SuggestionChip", "Switch", "Toggle", "TriStateCheckbox",
    "VerticalSlider", "VolumeSlider",
]
