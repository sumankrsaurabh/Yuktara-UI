"""Material-style application components built over Yuktara's internal layout tree."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Any, Callable, Sequence

from layout import Insets, LayoutNode

from ._component_base import WidgetComponent
from .button import Button as BaseButton
from .button import FloatingActionButton, IconButton
from .data_display import Badge, CircularProgressIndicator, ProgressBar
from .display import Box, Divider, Icon, Image, Text, VerticalDivider, _as_node
from .dropdown import Dropdown, DropdownMenu
from .extended import Scaffold
from .lazy import LazyColumn, LazyHorizontalGrid, LazyRow, LazyVerticalGrid
from .media import Carousel
from .navigation import NavigationBar, NavigationDrawer, NavigationItem, NavigationRail
from .overlays import AlertDialog, BottomSheet, Dialog, Snackbar, Tooltip
from .pickers import DatePicker, DateRangePicker, TimePicker
from .selection import Checkbox, Chip, FilterChip, InputChip, RadioButton, Slider, Switch, SuggestionChip, TriStateCheckbox
from .surfaces import AppBar, Card, ElevatedCard, ListTile, OutlinedCard, Surface
from .tabs import Tabs
from .text_input import SearchBar, TextField
from .containers import Column, Row, Spacer

Button = BaseButton


@dataclass
class ElevatedButton(BaseButton):
    variant: str = "elevated"


@dataclass
class FilledTonalButton(BaseButton):
    variant: str = "secondary"


@dataclass
class OutlinedButton(BaseButton):
    variant: str = "outline"


@dataclass
class TextButton(BaseButton):
    variant: str = "text"


@dataclass
class ExtendedFloatingActionButton(FloatingActionButton):
    extended: bool = True


@dataclass
class SegmentedButton(WidgetComponent):
    options: Sequence[str] = ()
    value: str | tuple[str, ...] | None = None
    on_change: Callable[[str | tuple[str, ...]], None] | None = None
    multiple: bool = False
    disabled: bool = False
    expand: bool = False

    def __post_init__(self):
        super().__post_init__()
        self.options = tuple(self.options)
        if not self.options or any(not isinstance(item, str) or not item for item in self.options):
            raise ValueError("SegmentedButton requires non-empty option labels")
        if len(set(self.options)) != len(self.options):
            raise ValueError("SegmentedButton options must be unique")
        if not isinstance(self.multiple, bool) or not isinstance(self.disabled, bool):
            raise TypeError("multiple and disabled must be booleans")
        if not isinstance(self.expand, bool):
            raise TypeError("expand must be a boolean")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("on_change must be callable or None")
        if self.multiple:
            selected = () if self.value is None else ((self.value,) if isinstance(self.value, str) else tuple(self.value))
            if any(item not in self.options for item in selected):
                raise ValueError("selected values must be present in options")
            self.value = tuple(item for item in self.options if item in selected)
        else:
            if isinstance(self.value, (tuple, list)):
                raise TypeError("single-choice SegmentedButton value must be one option")
            if self.value is None:
                self.value = self.options[0]
            if self.value not in self.options:
                raise ValueError("value must be present in options")

    def build(self):
        theme = self.theme
        selected = set(self.value if isinstance(self.value, tuple) else (self.value,))
        nodes = []
        for option in self.options:
            is_selected = option in selected
            label = Text(option, weight="semibold" if is_selected else "medium", theme=theme).build()
            node = LayoutNode.box(
                label,
                weight=1 if self.expand else 0,
                min_height=40,
                padding=Insets.symmetric(horizontal=theme.space_3, vertical=theme.space_2),
                background=theme.primary_soft if is_selected else None,
                border_color=theme.primary if is_selected else None,
                border_width=1 if is_selected else 0,
                radius=theme.radius_small,
                accessibility_role="checkbox" if self.multiple else "radio",
                accessibility_label=option,
                accessibility_selected=is_selected,
                accessibility_disabled=self.disabled,
            )
            node.on_click = None if self.disabled else lambda _event=None, item=option: self._choose(item)
            nodes.append(node)
        root = LayoutNode.row(
            *nodes,
            spacing=2,
            padding=Insets.all(3),
            background=theme.surface_container,
            border_color=theme.outline_variant,
            border_width=1,
            radius=theme.radius_medium,
            key=self.key,
            accessibility_role="group" if self.multiple else "radiogroup",
            accessibility_label="Options",
            accessibility_value=self.value,
            accessibility_disabled=self.disabled,
        )
        root._segment_nodes = dict(zip(self.options, nodes))
        self._built_root = root
        return self.apply_modifier(root)

    def _choose(self, option: str):
        if self.disabled or option not in self.options:
            return
        if self.multiple:
            selected = set(self.value)
            if option in selected:
                selected.remove(option)
            else:
                selected.add(option)
            self.value = tuple(item for item in self.options if item in selected)
        else:
            self.value = option
        root = getattr(self, "_built_root", None)
        if root is not None:
            root.accessibility_value = self.value
            for item, node in root._segment_nodes.items():
                active = item in (self.value if isinstance(self.value, tuple) else (self.value,))
                node.accessibility_selected = active
                node.background = self.theme.primary_soft if active else None
                node.border_color = self.theme.primary if active else None
                node.border_width = 1 if active else 0
                node.children[0].font_weight = "semibold" if active else "medium"
        if self.on_change is not None:
            self.on_change(self.value)


SegmentedControl = SegmentedButton


@dataclass
class ModalBottomSheet(BottomSheet):
    """Bottom-sheet surface intended for modal presentation by an app scaffold."""


@dataclass
class BottomSheetScaffold(Scaffold):
    bottom_sheet: Any = None

    def build(self):
        root = super().build()
        if self.bottom_sheet is not None:
            root.children.append(_as_node(self.bottom_sheet))
        return self.apply_modifier(root)


@dataclass
class ListItem(ListTile):
    pass


@dataclass
class HorizontalDivider(Divider):
    orientation: str = "horizontal"


@dataclass
class Canvas(WidgetComponent):
    on_draw: Callable[[Any, Any], None] | None = None
    width: float | str | None = None
    height: float | str | None = None
    background: int | None = None

    def __post_init__(self):
        super().__post_init__()
        if self.on_draw is not None and not callable(self.on_draw):
            raise TypeError("on_draw must be callable or None")

    def build(self):
        node = LayoutNode.box(
            width=self.width,
            height=self.height,
            background=self.background,
            key=self.key,
            accessibility_role="img" if self.on_draw else None,
        )
        if self.on_draw is not None:
            node.paint_callback = lambda renderer, target: self.on_draw(renderer, target.bounds)
        return self.apply_modifier(node)


@dataclass
class TopAppBar(AppBar):
    glass: bool = False


@dataclass
class BottomAppBar(WidgetComponent):
    actions: Sequence[Any] = ()
    content: Any = None
    floating_action_button: Any = None

    def build(self):
        theme = self.theme
        children = []
        if self.content is not None:
            children.append(_as_node(self.content))
        children.extend(_as_node(action) for action in self.actions)
        if self.floating_action_button is not None:
            children.append(_as_node(self.floating_action_button))
        root = LayoutNode.row(
            *children,
            spacing=theme.space_2,
            padding=Insets.symmetric(horizontal=theme.space_3, vertical=theme.space_2),
            min_height=64,
            background=theme.surface_container,
            key=self.key,
            accessibility_role="toolbar",
            accessibility_label="Bottom app bar",
        )
        root.paint_callback = lambda renderer, target: renderer.draw_line(
            target.bounds.x,
            target.bounds.y + 0.5,
            target.bounds.right,
            target.bounds.y + 0.5,
            theme.outline_variant,
            stroke_width=1,
        )
        return self.apply_modifier(root)


@dataclass
class ModalNavigationDrawer(NavigationDrawer):
    modal: bool = True


@dataclass
class PermanentNavigationDrawer(NavigationDrawer):
    modal: bool = False


@dataclass
class DismissibleNavigationDrawer(NavigationDrawer):
    modal: bool = False


@dataclass
class TabRow(Tabs):
    variant: str = "underline"


@dataclass
class PrimaryTabRow(TabRow):
    pass


@dataclass
class SecondaryTabRow(TabRow):
    pass


@dataclass
class AssistChip(Chip):
    variant: str = "outlined"
    show_checkmark: bool = False


@dataclass
class RangeSlider(WidgetComponent):
    start: float = 0
    end: float = 100
    minimum: float = 0
    maximum: float = 100
    step: float | None = None
    width: float = 240
    on_change: Callable[[float, float], None] | None = None
    disabled: bool = False

    def __post_init__(self):
        super().__post_init__()
        for name in ("start", "end", "minimum", "maximum", "width"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(float(value)):
                raise ValueError(f"{name} must be a finite number")
        if self.maximum <= self.minimum:
            raise ValueError("maximum must be greater than minimum")
        if not self.minimum <= self.start <= self.end <= self.maximum:
            raise ValueError("range values must satisfy minimum <= start <= end <= maximum")
        if self.width <= 20:
            raise ValueError("width must be greater than 20")
        if self.step is not None and (
            isinstance(self.step, bool)
            or not isinstance(self.step, (int, float))
            or not isfinite(float(self.step))
            or self.step <= 0
        ):
            raise ValueError("step must be a positive number or None")
        if not isinstance(self.disabled, bool):
            raise TypeError("disabled must be a boolean")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("on_change must be callable or None")

    def build(self):
        theme = self.theme
        thumb_size = 20.0
        track_height = theme.control_height_medium
        usable = self.width - thumb_size
        root = LayoutNode.box(
            width=self.width,
            height=track_height,
            key=self.key,
            accessibility_role="group",
            accessibility_label="Range",
            accessibility_disabled=self.disabled,
        )
        start_thumb = LayoutNode.box(
            width=thumb_size,
            height=thumb_size,
            top=(track_height - thumb_size) / 2,
            position="absolute",
            radius=thumb_size / 2,
            background=theme.disabled_surface if self.disabled else theme.surface,
            border_color=theme.border if self.disabled else theme.outline_variant,
            border_width=1,
            accessibility_role="slider",
            accessibility_label="Start of range",
            accessibility_range_min=self.minimum,
            accessibility_range_max=self.maximum,
            accessibility_range_value=self.start,
            accessibility_disabled=self.disabled,
            focus_ring_color=None if self.disabled else theme.focus,
            focus_ring_width=0 if self.disabled else 2,
        )
        end_thumb = LayoutNode.box(
            width=thumb_size,
            height=thumb_size,
            top=(track_height - thumb_size) / 2,
            position="absolute",
            radius=thumb_size / 2,
            background=theme.disabled_surface if self.disabled else theme.surface,
            border_color=theme.border if self.disabled else theme.outline_variant,
            border_width=1,
            accessibility_role="slider",
            accessibility_label="End of range",
            accessibility_range_min=self.minimum,
            accessibility_range_max=self.maximum,
            accessibility_range_value=self.end,
            accessibility_disabled=self.disabled,
            focus_ring_color=None if self.disabled else theme.focus,
            focus_ring_width=0 if self.disabled else 2,
        )
        root.children.extend((start_thumb, end_thumb))
        root._thumb_nodes = (start_thumb, end_thumb)
        self._built_root = root

        def paint(renderer, target):
            bounds = target.bounds
            start_x = bounds.x + thumb_size / 2 + usable * (self.start - self.minimum) / (self.maximum - self.minimum)
            end_x = bounds.x + thumb_size / 2 + usable * (self.end - self.minimum) / (self.maximum - self.minimum)
            center_y = bounds.y + bounds.height / 2
            renderer.draw_rect(
                bounds.x + thumb_size / 2, center_y - 2, usable, 4,
                theme.disabled_surface if self.disabled else theme.surface_container_highest,
                radius=2,
            )
            renderer.draw_rect(
                start_x, center_y - 2, max(0, end_x - start_x), 4,
                theme.disabled_text if self.disabled else theme.primary,
                radius=2,
            )

        root.paint_callback = paint
        self._update_thumb_positions()
        if not self.disabled:
            root.on_pointer_down = self._pointer_down
            root.on_pointer_move = self._pointer_move
            root.on_pointer_up = lambda _event=None: setattr(self, "_active_thumb", None)
            start_thumb.on_key_down = lambda event=None: self._key_down(event, 0)
            end_thumb.on_key_down = lambda event=None: self._key_down(event, 1)
        return self.apply_modifier(root)

    def _update_thumb_positions(self):
        root = getattr(self, "_built_root", None)
        if root is None:
            return
        thumb_size = 20.0
        usable = self.width - thumb_size
        for value, node in zip((self.start, self.end), root._thumb_nodes):
            fraction = (value - self.minimum) / (self.maximum - self.minimum)
            node.left = usable * fraction
            node.accessibility_range_value = value

    def _set_range(self, start: float, end: float, active: int | None = None):
        start = min(self.maximum, max(self.minimum, float(start)))
        end = min(self.maximum, max(self.minimum, float(end)))
        if active == 0:
            start = min(start, self.end)
            end = self.end
        elif active == 1:
            start = self.start
            end = max(end, self.start)
        elif start > end:
            raise ValueError("start must not exceed end")
        changed = (start, end) != (self.start, self.end)
        self.start, self.end = start, end
        self._update_thumb_positions()
        if changed and self.on_change is not None:
            self.on_change(start, end)

    def _pointer_down(self, event=None):
        pointer = getattr(event, "pointer", None)
        if pointer is None:
            return
        bounds = self._built_root.bounds
        usable = max(1.0, bounds.width - 20.0)
        fraction = min(1.0, max(0.0, (pointer.x - bounds.x - 10.0) / usable))
        value = self.minimum + fraction * (self.maximum - self.minimum)
        self._active_thumb = 0 if abs(value - self.start) <= abs(value - self.end) else 1
        self._set_pointer_value(value)

    def _pointer_move(self, event=None):
        pointer = getattr(event, "pointer", None)
        if pointer is None or getattr(self, "_active_thumb", None) is None:
            return
        self._set_pointer_value_from_pointer(pointer)

    def _set_pointer_value(self, value):
        self._set_range(value, self.end, 0) if self._active_thumb == 0 else self._set_range(self.start, value, 1)

    def _set_pointer_value_from_pointer(self, pointer):
        bounds = self._built_root.bounds
        usable = max(1.0, bounds.width - 20.0)
        fraction = min(1.0, max(0.0, (pointer.x - bounds.x - 10.0) / usable))
        self._set_pointer_value(self.minimum + fraction * (self.maximum - self.minimum))

    def _key_down(self, event=None, active=1):
        from ._keys import _KEY_END, _KEY_HOME, _KEY_LEFT, _KEY_RIGHT

        key = getattr(event, "key", None)
        code = getattr(key, "keycode", getattr(key, "code", None))
        step = self.step or (self.maximum - self.minimum) / 100
        value = self.start if active == 0 else self.end
        if code == _KEY_LEFT:
            value -= step
        elif code == _KEY_RIGHT:
            value += step
        elif code == _KEY_HOME:
            value = self.minimum if active == 0 else self.start
        elif code == _KEY_END:
            value = self.end if active == 0 else self.maximum
        else:
            return False
        self._set_range(value, self.end, 0) if active == 0 else self._set_range(self.start, value, 1)
        return True


@dataclass
class ExposedDropdownMenuBox(Dropdown):
    pass


@dataclass
class ScrollField(WidgetComponent):
    value: str | int | float = 0
    options: Sequence[str | int | float] = ()
    mode: str = "scroll"
    label: str | None = None
    on_change: Callable[[str | int | float], None] | None = None
    minimum: float | None = None
    maximum: float | None = None
    step: float = 1

    def __post_init__(self):
        super().__post_init__()
        self.options = tuple(self.options)
        if self.mode not in {"scroll", "input"}:
            raise ValueError("mode must be 'scroll' or 'input'")
        if self.options and self.value not in self.options:
            raise ValueError("value must be present in options")
        if isinstance(self.step, bool) or not isinstance(self.step, (int, float)) or not isfinite(float(self.step)) or self.step <= 0:
            raise ValueError("step must be a positive finite number")
        if self.minimum is not None and self.maximum is not None and self.minimum > self.maximum:
            raise ValueError("minimum must not exceed maximum")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("on_change must be callable or None")
        if self.mode == "scroll" and not self.options and (
            isinstance(self.value, bool) or not isinstance(self.value, (int, float))
        ):
            raise ValueError("scroll mode requires options or a numeric value")

    def build(self):
        theme = self.theme
        if self.mode == "input":
            field = TextField(
                value=str(self.value),
                label=self.label,
                on_change=self._set_input,
                theme=theme,
            ).build()
            root = LayoutNode.column(
                field,
                key=self.key,
                accessibility_role="group",
                accessibility_label=self.label or "Value selector",
                accessibility_value=str(self.value),
            )
            self._built_root = root
            return self.apply_modifier(root)
        from .button import IconButton

        self._value_node = Text(str(self.value), align="center", theme=theme).build()
        self._value_node.weight = 1
        previous = IconButton("chevron-left", "Previous value", on_click=lambda _event=None: self._move(-1), theme=theme).build()
        next_value = IconButton("chevron-right", "Next value", on_click=lambda _event=None: self._move(1), theme=theme).build()
        root = LayoutNode.row(
            previous,
            self._value_node,
            next_value,
            spacing=theme.space_2,
            key=self.key,
            accessibility_role="spinbutton",
            accessibility_label=self.label or "Value selector",
            accessibility_value=str(self.value),
        )
        self._built_root = root
        return self.apply_modifier(root)

    def _move(self, delta: int):
        if self.options:
            index = self.options.index(self.value)
            value = self.options[min(len(self.options) - 1, max(0, index + delta))]
        elif isinstance(self.value, (int, float)) and not isinstance(self.value, bool):
            value = self.value + delta * self.step
            if self.minimum is not None:
                value = max(self.minimum, value)
            if self.maximum is not None:
                value = min(self.maximum, value)
        else:
            raise ValueError("scroll mode requires options or a numeric value")
        self.value = value
        root = getattr(self, "_built_root", None)
        if root is not None:
            root.accessibility_value = str(value)
            self._value_node.text = str(value)
        if self.on_change is not None:
            self.on_change(value)

    def _set_input(self, value: str):
        if isinstance(self.value, bool):
            parsed = value
        elif isinstance(self.value, int):
            try:
                parsed = int(value)
            except ValueError:
                return
        elif isinstance(self.value, float):
            try:
                parsed = float(value)
            except ValueError:
                return
        else:
            parsed = value
        self.value = parsed
        root = getattr(self, "_built_root", None)
        if root is not None:
            root.accessibility_value = str(parsed)
        if self.on_change is not None:
            self.on_change(parsed)


@dataclass
class OutlinedTextField(TextField):
    def build(self):
        root = super().build()
        field = root._input_node
        theme = self.theme
        normal_border = theme.danger if self.error else theme.outline
        focused_border = theme.danger if self.error else theme.primary
        field.background = theme.disabled_surface if self.disabled else theme.surface
        field.border_color = normal_border
        field.border_width = 1
        original_focus = field.on_focus
        original_blur = field.on_blur

        def focus(event=None):
            if callable(original_focus):
                original_focus(event)
            field.background = theme.surface
            field.border_color = focused_border
            field.border_width = 2

        def blur(event=None):
            if callable(original_blur):
                original_blur(event)
            field.background = theme.disabled_surface if self.disabled else theme.surface
            field.border_color = normal_border
            field.border_width = 1

        field.on_focus = focus
        field.on_blur = blur
        root._editor_node.on_focus = focus
        root._editor_node.on_blur = blur
        return root


@dataclass
class DockedSearchBar(SearchBar):
    pass


@dataclass
class BadgedBox(WidgetComponent):
    content: Any = None
    badge: Any = None

    def build(self):
        content = _as_node(self.content)
        children = [] if content is None else [content]
        if self.badge is not None:
            badge = _as_node(self.badge)
            badge.position = "absolute"
            badge.top = 0
            badge.right = 0
            children.append(badge)
        root = LayoutNode.stack(
            *children,
            key=self.key,
            accessibility_role="group",
        )
        return self.apply_modifier(root)


@dataclass
class LinearProgressIndicator(ProgressBar):
    pass


@dataclass
class SnackbarHost(WidgetComponent):
    snackbar: Any = None
    content: Any = None

    def build(self):
        children = []
        if self.content is not None:
            children.append(_as_node(self.content))
        if self.snackbar is not None:
            snackbar = _as_node(self.snackbar)
            snackbar.position = "absolute"
            snackbar.left = 16
            snackbar.bottom = 16
            children.append(snackbar)
        return self.apply_modifier(
            LayoutNode.stack(
                *children,
                key=self.key,
                accessibility_role="group",
                accessibility_label="Snackbar host",
            )
        )


@dataclass
class PlainTooltip(Tooltip):
    pass


@dataclass
class RichTooltip(WidgetComponent):
    title: str = ""
    text: str = ""
    action_label: str | None = None
    on_action: Callable | None = None

    def build(self):
        theme = self.theme
        if self.on_action is not None and not callable(self.on_action):
            raise TypeError("on_action must be callable or None")
        children = []
        if self.title:
            children.append(Text(self.title, role="title-small", weight="semibold", theme=theme).build())
        if self.text:
            children.append(Text(self.text, role="body-small", theme=theme).build())
        if self.action_label:
            children.append(BaseButton(self.action_label, variant="text", on_click=self.on_action, theme=theme).build())
        return self.apply_modifier(
            LayoutNode.column(
                *children,
                spacing=theme.space_2,
                padding=Insets.all(theme.space_3),
                width=280,
                background=theme.surface_container_high,
                border_color=theme.outline_variant,
                border_width=1,
                radius=theme.radius_medium,
                key=self.key,
                accessibility_role="tooltip",
                accessibility_label=self.title or self.text,
            )
        )


__all__ = [
    "AlertDialog", "AssistChip", "Badge", "BadgedBox", "BottomAppBar", "BottomSheetScaffold",
    "Box", "Button", "Canvas", "Card", "Carousel", "Checkbox", "Chip", "CircularProgressIndicator",
    "Column", "DatePicker", "DateRangePicker", "Dialog", "DismissibleNavigationDrawer", "DockedSearchBar",
    "Dropdown", "DropdownMenu", "ElevatedButton", "ElevatedCard", "ExposedDropdownMenuBox",
    "ExtendedFloatingActionButton", "FilledTonalButton", "FilterChip", "FloatingActionButton",
    "HorizontalDivider", "Icon", "IconButton", "Image", "InputChip", "LazyColumn",
    "LazyHorizontalGrid", "LazyRow", "LazyVerticalGrid", "LinearProgressIndicator", "ListItem",
    "ModalBottomSheet", "ModalNavigationDrawer", "NavigationBar", "NavigationDrawer", "NavigationRail",
    "OutlinedButton", "OutlinedCard", "OutlinedTextField", "PermanentNavigationDrawer", "PlainTooltip",
    "PrimaryTabRow", "RadioButton", "RangeSlider", "RichTooltip", "Row", "Scaffold", "ScrollField",
    "SearchBar", "SecondaryTabRow", "SegmentedButton", "SegmentedControl", "Slider", "Snackbar", "SnackbarHost", "Spacer", "Surface",
    "SuggestionChip", "Switch", "TabRow", "Text", "TextButton", "TextField", "TimePicker", "Tooltip", "TopAppBar",
    "TriStateCheckbox", "VerticalDivider",
]
