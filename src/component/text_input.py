"""Text entry controls with clear focus, padding, and error states."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Callable

from layout import Alignment, Insets, LayoutNode
from rendering.design_math import tracking_em
from ._base import Component, _row, _text_node
from ._lucide import paint_lucide_icon
from ._keys import (
    _KEY_BACKSPACE, _KEY_DELETE, _KEY_END, _KEY_HOME, _KEY_LEFT,
    _KEY_RETURN, _KEY_RIGHT, _MOD_CTRL, _MOD_SHIFT,
)
from text.measure import next_grapheme_boundary, previous_grapheme_boundary


@dataclass
class TextField(Component):
    value: str = ""
    label: str | None = None
    placeholder: str = ""
    on_change: Callable[[str], None] | None = None
    disabled: bool = False
    error: str | None = None
    leading_icon: str | None = None
    trailing_icon: str | None = None
    width: float = 280
    password: bool = False
    variant: str = "outlined"
    max_length: int | None = None
    read_only: bool = False
    multiline: bool = False
    letter_spacing: float = 0.0
    on_submit: Callable[[str], None] | None = None
    cursor: int | None = None
    password_visible: bool = False

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.value, str):
            raise TypeError("TextField value must be a string")
        if self.label is not None and (
            not isinstance(self.label, str) or not self.label.strip()
        ):
            raise ValueError("label must be a non-empty string or None")
        if not isinstance(self.placeholder, str):
            raise TypeError("placeholder must be a string")
        if self.error is not None and not isinstance(self.error, str):
            raise TypeError("error must be a string or None")
        if isinstance(self.width, bool) or not isinstance(self.width, (int, float)):
            raise TypeError("width must be a finite positive number")
        if not isfinite(float(self.width)) or self.width <= 0:
            raise ValueError("width must be a finite positive number")
        if self.variant not in {"outlined", "filled", "underlined"}:
            raise ValueError("variant must be outlined, filled or underlined")
        for name in ("disabled", "password", "password_visible", "multiline", "read_only"):
            if not isinstance(getattr(self, name), bool):
                raise TypeError(f"{name} must be a bool")
        if isinstance(self.letter_spacing, bool) or not isfinite(float(self.letter_spacing)):
            raise ValueError("letter_spacing must be finite")
        if self.max_length is not None and (
            isinstance(self.max_length, bool) or not isinstance(self.max_length, int)
            or self.max_length < 0
        ):
            raise ValueError("max_length must be a non-negative integer or None")
        if self.cursor is not None and (
            isinstance(self.cursor, bool) or not isinstance(self.cursor, int)
            or self.cursor < 0
        ):
            raise ValueError("cursor must be a non-negative integer or None")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("on_change must be callable or None")
        if self.on_submit is not None and not callable(self.on_submit):
            raise TypeError("on_submit must be callable or None")

    def build(self):
        t = self.theme
        self._preedit_text = getattr(self, "_preedit_text", "")
        children = []
        if self.cursor is None:
            self.cursor = len(self.value)
        else:
            self.cursor = min(self.cursor, len(self.value))
        if self.leading_icon:
            icon = LayoutNode.box(width=20, height=20)
            icon.paint_callback = lambda r, n: paint_lucide_icon(r, self.leading_icon, n.bounds, t.muted, 18)
            children.append(icon)
        editor = LayoutNode(
            "text",
            text=self._display_value() if self.value or self._preedit_text else self.placeholder,
            text_color=t.foreground if self.value or self._preedit_text else t.muted,
            font_family=t.font.family,
            font_size=t.type_body_medium,
            font_weight="normal",
            text_letter_spacing=self.letter_spacing,
            text_vertical_align="center",
            text_wrap=self.multiline,
            text_clip=True,
            text_cursor=self.cursor,
            accessibility_role="textbox",
            accessibility_label=self.label or self.placeholder or "Text field",
            accessibility_disabled=self.disabled,
            accessibility_read_only=self.read_only,
            accessibility_value=self.value,
            accessibility_invalid=bool(self.error),
            accessibility_hint=self.error or None,
        )
        editor.weight = 1
        editor.on_text_input = self._input
        editor.on_text_editing = self._editing
        editor.on_key_down = self._key_down
        editor.on_click = self._position_cursor
        editor.focus_ring_color = t.focus
        editor.focus_ring_width = 0
        children.append(editor)
        if self.trailing_icon and (self.trailing_icon != "x" or self.value):
            trailing = LayoutNode.box(width=36, height=36)
            trailing.paint_callback = lambda r, n: paint_lucide_icon(
                r,
                ("eye" if self.password and not self.password_visible else
                 "eye-off" if self.password else self.trailing_icon),
                n.bounds, t.muted, 20,
            )
            if self.password and not self.disabled and not self.read_only:
                trailing.accessibility_role = "button"
                trailing.accessibility_label = "Show password" if not self.password_visible else "Hide password"
                trailing.on_click = self._toggle_password
            elif self.trailing_icon == "x" and self.value and not self.disabled and not self.read_only:
                trailing.accessibility_role = "button"
                trailing.accessibility_label = "Clear text"
                trailing.on_click = self._clear
            if trailing.on_click:
                trailing.focus_ring_color = t.focus
                trailing.focus_ring_width = 2
            children.append(trailing)
        background = (
            t.surface_container_high if self.variant == "filled" else t.surface
        )
        border_color = t.danger if self.error else t.outline_variant
        border_width = 1.0 if self.variant == "outlined" else 0.0
        has_label_or_error = bool(self.label or self.error)
        input_node = _row(
            *children,
            spacing=t.space_2,
            padding=Insets.symmetric(horizontal=t.space_2, vertical=t.space_1),
            width=self.width,
            height=44,
            min_height=44,
            background=t.disabled_surface if self.disabled else background,
            radius=t.radius_medium if self.variant != "underlined" else 0,
            border_color=border_color,
            border_width=border_width,
            key=None if has_label_or_error else self.key,
            accessibility_role=None if has_label_or_error else "group",
            accessibility_label=(
                None if has_label_or_error else self.label or "Text field"
            ),
            accessibility_invalid=bool(self.error),
            accessibility_disabled=self.disabled,
        )
        input_node.children = children
        def focus(_event=None):
            input_node.border_color = t.focus
            input_node.border_width = 1 if self.variant != "underlined" else 0

        def blur(_event=None):
            input_node.border_color = border_color
            input_node.border_width = border_width

        input_node.on_focus = focus
        input_node.on_blur = blur
        editor.on_focus = focus
        editor.on_blur = blur
        if self.variant == "underlined":
            input_node.paint_callback = lambda renderer, target: renderer.draw_line(
                target.bounds.x,
                target.bounds.bottom - 1,
                target.bounds.right,
                target.bounds.bottom - 1,
                input_node.border_color,
                stroke_width=1,
            )
        root = input_node
        if has_label_or_error:
            wrapper_children = []
            if self.label:
                wrapper_children.append(
                    _text_node(
                        self.label,
                        color=t.foreground,
                        size=t.type_label_large,
                        weight="semibold",
                        font=t.font,
                        wrap=False,
                        role="label",
                        label=self.label,
                    )
                )
            wrapper_children.append(input_node)
            if self.error:
                wrapper_children.append(
                    _text_node(
                        self.error,
                        color=t.danger,
                        size=t.type_label_medium,
                        weight="medium",
                        font=t.font,
                        wrap=False,
                        role="alert",
                        label=self.error,
                    )
                )
            root = LayoutNode.column(
                *wrapper_children,
                spacing=t.space_1,
                width=self.width,
                key=self.key,
                accessibility_role="group",
                accessibility_label=self.label or "Text field",
                accessibility_invalid=bool(self.error),
                accessibility_hint=self.error or None,
                accessibility_disabled=self.disabled,
            )
            root.accessibility_value = self.value
        input_node._editor_node = editor
        root._input_node = input_node
        root._editor_node = editor
        self._editor_node = editor
        self._root_node = root
        return root

    def _input(self, event):
        if self.disabled or self.read_only:
            return False
        incoming = self.filter_input(getattr(event, "text", None) or "")
        if not incoming:
            return True
        self._preedit_text = ""
        start, end = self._selection_bounds()
        available = None if self.max_length is None else max(
            0, self.max_length - (len(self.value) - (end - start))
        )
        if available is not None:
            incoming = incoming[:available]
        self.value = self.value[:start] + incoming + self.value[end:]
        self.cursor = start + len(incoming)
        self._sync_editor()
        self._emit_change()
        return True

    def filter_input(self, text: str) -> str:
        """Subclasses may filter committed input before it changes the value."""
        return text

    def _selection_bounds(self):
        selection = getattr(getattr(self, "_editor_node", None), "text_selection", None)
        if selection is not None and selection[0] != selection[1]:
            return min(selection), max(selection)
        cursor = max(0, min(len(self.value), self.cursor or 0))
        return cursor, cursor

    def _display_value(self):
        text = self.value[:self.cursor or 0] + getattr(self, "_preedit_text", "") + self.value[self.cursor or 0:]
        return "•" * len(text) if self.password and not self.password_visible else text

    def _sync_editor(self):
        editor = getattr(self, "_editor_node", None)
        if editor is None:
            return
        has_text = bool(self.value or getattr(self, "_preedit_text", ""))
        editor.text = self._display_value() if has_text else self.placeholder
        editor.text_color = self.theme.foreground if has_text else self.theme.muted
        editor.text_cursor = self.cursor
        editor.text_selection = None
        preedit = getattr(self, "_preedit_text", "")
        editor.text_composition = (
            (self.cursor or 0, (self.cursor or 0) + len(preedit)) if preedit else None
        )
        root = getattr(self, "_root_node", None)
        if root is not None:
            root.accessibility_value = self.value
        if editor is not None:
            editor.accessibility_value = self.value

    def _toggle_password(self, _event=None):
        self.password_visible = not self.password_visible
        self._sync_editor()
        return True

    def _emit_change(self):
        if self.on_change:
            self.on_change(self.value)

    def _clear(self, _event=None):
        if self.disabled or self.read_only:
            return False
        self.value = ""
        self.cursor = 0
        self._sync_editor()
        self._emit_change()
        return True

    def _editing(self, event):
        editor = getattr(self, "_editor_node", None)
        if editor is None:
            return False
        text = getattr(event, "text", None) or ""
        start = max(0, int(getattr(event, "text_start", 0)))
        length = max(0, int(getattr(event, "text_length", 0)))
        self._preedit_text = text
        self._sync_editor()
        if text:
            editor.text_cursor = (self.cursor or 0) + min(len(text), start + length)
        return True

    def _position_cursor(self, event=None):
        editor = getattr(self, "_editor_node", None)
        pointer = getattr(event, "pointer", None)
        layout = getattr(editor, "text_layout", None)
        if editor is None or pointer is None or layout is None:
            return False
        area = editor.content_bounds
        offset = layout.offset_at(
            pointer.x - area.x + editor.text_scroll_x,
            pointer.y - area.y + editor.text_scroll_y,
        )
        self.cursor = min(len(self.value), max(0, offset))
        editor.text_selection = None
        editor.text_cursor = self.cursor
        return True

    def _key_down(self, event):
        if self.disabled or self.read_only:
            return False
        key = getattr(event, "key", None)
        if key is None:
            return False
        code = key.keycode
        modifiers = key.modifiers
        start, end = self._selection_bounds()
        cursor = self.cursor or 0
        editor = getattr(self, "_editor_node", None)
        if modifiers & _MOD_CTRL and code in (ord("a"), ord("A")):
            editor.text_selection = (0, len(self.value))
            editor.text_cursor = len(self.value)
            self.cursor = len(self.value)
            return True
        if code in (_KEY_LEFT, _KEY_RIGHT, _KEY_HOME, _KEY_END):
            if code == _KEY_HOME:
                target = 0
            elif code == _KEY_END:
                target = len(self.value)
            elif code == _KEY_LEFT:
                target = start if start != end else previous_grapheme_boundary(self.value, cursor)
            else:
                target = end if start != end else next_grapheme_boundary(self.value, cursor)
            if modifiers & _MOD_SHIFT:
                anchor = start if start != end and cursor == end else end if start != end else cursor
                editor.text_selection = (min(anchor, target), max(anchor, target))
            else:
                editor.text_selection = None
            self.cursor = target
            editor.text_cursor = target
            return True
        if code in (_KEY_BACKSPACE, _KEY_DELETE):
            if start == end:
                if code == _KEY_BACKSPACE:
                    start = previous_grapheme_boundary(self.value, cursor)
                else:
                    end = next_grapheme_boundary(self.value, cursor)
            if start != end:
                self.value = self.value[:start] + self.value[end:]
                self.cursor = start
                self._sync_editor()
                self._emit_change()
            return True
        if code == _KEY_RETURN:
            if self.multiline:
                return self._input(type("TextInput", (), {"text": "\n"})())
            if self.on_submit:
                self.on_submit(self.value)
            return True
        return False


@dataclass
class TextArea(TextField):
    rows: int = 4
    multiline: bool = True

    def __post_init__(self):
        super().__post_init__()
        if isinstance(self.rows, bool) or not isinstance(self.rows, int) or self.rows < 1:
            raise ValueError("rows must be a positive integer")

    def build(self):
        node = super().build()
        input_node = node._input_node
        input_node.height = max(96, self.rows * self.theme.type_body_line_height)
        node._editor_node.text_wrap = True
        node._editor_node.text_vertical_align = "start"
        return node


@dataclass
class SecureField(TextField):
    password: bool = True
    trailing_icon: str | None = "eye"


@dataclass
class SearchBar(TextField):
    placeholder: str = "Search"
    leading_icon: str | None = "search"
    trailing_icon: str | None = "x"
    label: str | None = "Search"


@dataclass
class NumberField(TextField):
    label: str | None = "Number"
    placeholder: str = "0"
    decimal: bool = True
    allow_negative: bool = False

    def filter_input(self, text: str) -> str:
        result = []
        has_decimal = "." in self.value
        for character in text:
            if character.isdigit():
                result.append(character)
            elif character == "." and self.decimal and not has_decimal:
                result.append(character)
                has_decimal = True
            elif character == "-" and self.allow_negative and (self.cursor or 0) == 0 and not self.value.startswith("-"):
                result.append(character)
        return "".join(result)


@dataclass
class EmailField(TextField):
    label: str | None = "Email"
    placeholder: str = "name@example.com"
    variant: str = "outlined"


@dataclass
class PhoneField(TextField):
    label: str | None = "Phone"
    placeholder: str = "Phone number"

    def filter_input(self, text: str) -> str:
        return "".join(char for char in text if char.isdigit() or char in "+()- ")


@dataclass
class URLField(TextField):
    label: str | None = "Website"
    placeholder: str = "https://example.com"


@dataclass
class DateInput(TextField):
    label: str | None = "Date"
    placeholder: str = "YYYY-MM-DD"
    max_length: int | None = 10


@dataclass
class OTPField(TextField):
    label: str | None = "Verification code"
    placeholder: str = "Enter code"
    max_length: int | None = 6

    def filter_input(self, text: str) -> str:
        return "".join(char for char in text if char.isdigit())


@dataclass
class CodeField(TextField):
    label: str | None = "Code"
    placeholder: str = "Enter code"


__all__ = ["CodeField", "DateInput", "EmailField", "NumberField", "OTPField", "PhoneField", "SearchBar", "SecureField", "TextArea", "TextField", "URLField"]
