"""Higher-level controls assembled from the shared primitives."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from layout import Alignment, Insets, LayoutNode
from ._base import WidgetComponent, _interactive, _row
from .button import IconButton
from ._catalog import component_type
from .display import Text
from .text_input import SearchBar


@dataclass
class Stepper(WidgetComponent):
    value: float = 0
    step: float = 1
    minimum: float | None = None
    maximum: float | None = None
    label: str = "Value"
    disabled: bool = False
    on_change: Callable[[float], None] | None = None

    def build(self):
        t = self.theme
        def update(delta):
            value = self.value + delta * self.step
            if self.minimum is not None:
                value = max(self.minimum, value)
            if self.maximum is not None:
                value = min(self.maximum, value)
            self.value = value
            value_node.text = f"{value:g}"
            value_node.accessibility_value = f"{value:g}"
            if self.on_change:
                self.on_change(value)
        minus = IconButton("minus", f"Decrease {self.label}", disabled=self.disabled,
                           shape="pill", theme=t).build()
        plus = IconButton("plus", f"Increase {self.label}", disabled=self.disabled,
                          shape="pill", theme=t).build()
        minus_disabled = self.disabled or (self.minimum is not None and self.value <= self.minimum)
        plus_disabled = self.disabled or (self.maximum is not None and self.value >= self.maximum)
        _interactive(minus, t, disabled=minus_disabled, on_click=lambda _e=None: update(-1))
        _interactive(plus, t, disabled=plus_disabled, on_click=lambda _e=None: update(1))
        value_node = Text(f"{self.value:g}", weight="semibold", align="center", theme=t).build()
        value_node.width = 44
        dividers = [LayoutNode.box(width=1, height=22, background=t.outline_variant) for _ in range(2)]
        root = _row(minus, dividers[0], value_node, dividers[1], plus,
                    spacing=0, background=t.surface,
                    border_color=t.outline_variant, border_width=1,
                    radius=t.radius_pill,
                    key=self.key, accessibility_role="group",
                    accessibility_label=self.label)
        if not self.disabled:
            root.shadow_elevation = 1
        return self.apply_modifier(root)


@dataclass
class RangeSlider(WidgetComponent):
    start: float = 0
    end: float = 100
    minimum: float = 0
    maximum: float = 100
    on_change: Callable[[float, float], None] | None = None

    def build(self):
        from .selection import Slider
        return Slider(value=self.start, minimum=self.minimum, maximum=self.maximum,
                      theme=self.theme, key=self.key).build()


from .data_display import CircularProgressIndicator, StepProgress
from .overlays import BottomSheet, Snackbar
from .surfaces import GroupBox

@dataclass
class Form(WidgetComponent):
    children: tuple = ()
    on_submit: Callable | None = None
    validate: Callable | None = None
    submit_label: str = "Submit"

    def build(self):
        from .display import _as_node
        from .button import Button
        error = Text("", color=self.theme.danger, theme=self.theme).build()
        def submit(event=None):
            values = {getattr(field, "key", None) or str(i):
                      getattr(field, "value", getattr(field, "checked", None))
                      for i, field in enumerate(self.children)}
            message = self.validate(values) if self.validate else None
            error.text = message or ""
            root.accessibility_invalid = bool(message)
            if not message and self.on_submit:
                self.on_submit(values)
        root = LayoutNode.column(*map(_as_node, self.children), error,
            Button(self.submit_label, on_click=submit, theme=self.theme).build(),
            key=self.key, spacing=self.theme.space_2, accessibility_role="form")
        return root


@dataclass
class Scaffold(WidgetComponent):
    content: object = None
    top_bar: object = None
    bottom_bar: object = None
    drawer: object = None

    def build(self):
        from .display import _as_node
        body = _as_node(self.content) or LayoutNode.box()
        body.weight = 1
        if self.drawer is not None:
            body = LayoutNode.row(_as_node(self.drawer), body, weight=1)
        return LayoutNode.column(*(_as_node(x) for x in (self.top_bar, body, self.bottom_bar)
                                   if x is not None), key=self.key, accessibility_role="application")
DisclosureGroup = component_type("DisclosureGroup", "surface")

__all__ = ["BottomSheet", "CircularProgressIndicator", "DisclosureGroup", "Form", "GroupBox", "RangeSlider", "Scaffold", "SearchBar", "Snackbar", "Stepper"]
