"""Form-field compositions over the shared text-input primitive."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from layout import Insets, LayoutNode
from ._base import Component
from .display import Text, _as_node
from .text_input import (
    CodeField, DateInput, EmailField, NumberField, OTPField, PhoneField,
    SearchBar, SecureField, TextArea, TextField, URLField,
)
from ._catalog import component_type


@dataclass
class FormField(Component):
    label: str
    value: str = ""
    placeholder: str = ""
    helper_text: str | None = None
    error_text: str | None = None
    on_change: Callable[[str], None] | None = None

    def build(self):
        t = self.theme
        children = [Text(self.label, role="label", weight="medium", theme=t).build()]
        children.append(TextField(value=self.value, placeholder=self.placeholder,
                                  label=self.label, error=self.error_text,
                                  on_change=self.on_change, theme=t).build())
        if self.error_text or self.helper_text:
            children.append(Text(self.error_text or self.helper_text,
                                 role="caption",
                                 color=t.danger if self.error_text else t.muted,
                                 theme=t).build())
        return LayoutNode.column(*children, spacing=t.space_1,
                                 key=self.key, accessibility_role="group",
                                 accessibility_label=self.label,
                                 accessibility_invalid=bool(self.error_text))


@dataclass
class FormGroup(Component):
    fields: tuple[Any, ...] = ()
    title: str | None = None

    def build(self):
        children = []
        if self.title:
            children.append(Text(self.title, role="title", weight="semibold", theme=self.theme).build())
        children.extend(_as_node(field) for field in self.fields)
        return LayoutNode.column(*children, spacing=self.theme.space_3, key=self.key,
                                 accessibility_role="group", accessibility_label=self.title)


OutlinedTextField = TextField
BasicTextField = TextField
PasswordField = SecureField
SearchField = TextField
MultilineField = TextArea
InputAccessory = component_type("InputAccessory", "row")
SearchField = SearchBar


@dataclass
class CharacterCounter(Component):
    current: int = 0
    maximum: int | None = None

    def build(self):
        text = f"{self.current}" if self.maximum is None else f"{self.current} / {self.maximum}"
        return Text(text, role="caption", color=self.theme.muted, theme=self.theme,
                    key=self.key).build()


@dataclass
class ValidationMessage(Component):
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
class HelperText(Component):
    text: str

    def build(self):
        return Text(self.text, role="caption", color=self.theme.muted,
                    theme=self.theme, key=self.key).build()

__all__ = ["BasicTextField", "CharacterCounter", "CodeField", "DateInput", "EmailField", "FormField", "FormGroup", "HelperText", "InputAccessory", "MultilineField", "NumberField", "OTPField", "OutlinedTextField", "PasswordField", "PhoneField", "SearchField", "SecureField", "TextArea", "TextField", "URLField", "ValidationMessage"]
