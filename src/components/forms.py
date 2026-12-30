"""Form-field compositions over the shared text-input primitive."""
from __future__ import annotations

from core.units import dp
from ._component_base import LayoutDimension
from compose.modifier import Modifier
from dataclasses import dataclass
from typing import Any, Callable

from layout import Insets, LayoutNode
from ._base import WidgetComponent
from .display import Text, _as_node
from .text_input import (
    CodeField, DateInput, EmailField, NumberField, OTPField, PhoneField,
    SearchBar, SecureField, TextArea, TextField, URLField,
)
from ._catalog import component_type


@dataclass
class FormField(WidgetComponent):
    label: str
    value: str = ""
    placeholder: str = ""
    helper_text: str | None = None
    error_text: str | None = None
    on_change: Callable[[str], None] | None = None
    required: bool = False
    prefix: str | None = None
    suffix: str | None = None
    leading_icon: str | None = None
    trailing_icon: str | None = None
    max_length: int | None = None
    show_counter: bool = False
    width = LayoutDimension(280)

    def build(self):
        return TextField(
            value=self.value,
            label=self.label,
            placeholder=self.placeholder,
            helper_text=self.helper_text,
            error=self.error_text,
            on_change=self.on_change,
            required=self.required,
            prefix=self.prefix,
            suffix=self.suffix,
            leading_icon=self.leading_icon,
            trailing_icon=self.trailing_icon,
            max_length=self.max_length,
            show_counter=self.show_counter,
            modifier=Modifier().width(dp(self.width)),
            theme=self.theme,
            key=self.key,
        ).build()


@dataclass
class FormGroup(WidgetComponent):
    fields: tuple[Any, ...] = ()
    title: str | None = None

    def build(self):
        children = []
        if self.title:
            children.append(Text(self.title, role="title", weight="semibold", theme=self.theme).build())
        children.extend(_as_node(field) for field in self.fields)
        return LayoutNode.column(*children, spacing=self.theme.space_3, key=self.key,
                                 accessibility_role="group", accessibility_label=self.title)


@dataclass
class InputAccessory(WidgetComponent):
    child: Any = None
    leading: Any = None
    trailing: Any = None

    def build(self):
        return LayoutNode.row(*(_as_node(x) for x in (self.leading, self.child, self.trailing)
                                if x is not None), spacing=self.theme.space_2, key=self.key)


@dataclass
class CharacterCounter(WidgetComponent):
    current: int = 0
    maximum: int | None = None

    def build(self):
        text = f"{self.current}" if self.maximum is None else f"{self.current} / {self.maximum}"
        return Text(text, role="caption", color=self.theme.muted, theme=self.theme,
                    key=self.key).build()


@dataclass
class ValidationMessage(WidgetComponent):
    text: str
    variant: str = "error"

    def build(self):
        colors = {
            "error": self.theme.danger,
            "success": self.theme.success,
            "warning": self.theme.warning_text,
            "info": self.theme.info,
        }
        if self.variant not in colors:
            raise ValueError("variant must be error, success, warning or info")
        node = Text(self.text, role="caption", color=colors[self.variant],
                    theme=self.theme, key=self.key).build()
        node.accessibility_role = "status"
        node.accessibility_live = "polite"
        return node


@dataclass
class HelperText(WidgetComponent):
    text: str

    def build(self):
        return Text(self.text, role="caption", color=self.theme.muted,
                    theme=self.theme, key=self.key).build()

__all__ = ["CharacterCounter", "FormField", "FormGroup", "HelperText", "InputAccessory", "ValidationMessage"]
