"""Text entry controls with clear focus, padding, and error states."""
from __future__ import annotations

from core.units import dp
from ._component_base import LayoutDimension
from dataclasses import KW_ONLY, dataclass
from math import isfinite
from typing import Callable

from core.shapes import Shape
from layout import Alignment, Insets, LayoutNode
from rendering.design_math import tracking_em
from ._base import WidgetComponent, _animate_node_border, _row, _text_node
from ._lucide import paint_lucide_icon
from ._keys import (
    _KEY_BACKSPACE, _KEY_DELETE, _KEY_END, _KEY_HOME, _KEY_LEFT,
    _KEY_RETURN, _KEY_RIGHT, _MOD_CTRL, _MOD_SHIFT,
)
from text.measure import next_grapheme_boundary, previous_grapheme_boundary


@dataclass
class TextField(WidgetComponent):
    value: str = ""
    _: KW_ONLY
    shape: Shape | None = None
    label: str | None = None
    placeholder: str = ""
    on_change: Callable[[str], None] | None = None
    disabled: bool = False
    error: str | None = None
    leading_icon: str | None = None
    trailing_icon: str | None = None
    width = LayoutDimension(320)
    password: bool = False
    max_length: int | None = None
    read_only: bool = False
    multiline: bool = False
    letter_spacing: float = 0.0
    on_submit: Callable[[str], None] | None = None
    cursor: int | None = None
    password_visible: bool = False
    prefix: str | None = None
    suffix: str | None = None
    helper_text: str | None = None
    required: bool = False
    optional_text: str | None = None
    show_counter: bool = False
    success: bool | str | None = None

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
        if self.helper_text is not None and not isinstance(self.helper_text, str):
            raise TypeError("helper_text must be a string or None")
        if self.prefix is not None and not isinstance(self.prefix, str):
            raise TypeError("prefix must be a string or None")
        if self.suffix is not None and not isinstance(self.suffix, str):
            raise TypeError("suffix must be a string or None")
        if self.optional_text is not None and not isinstance(self.optional_text, str):
            raise TypeError("optional_text must be a string or None")
        if isinstance(self.width, bool) or not isinstance(self.width, (int, float)):
            raise TypeError("width must be a finite positive number")
        if not isfinite(float(self.width)) or self.width <= 0:
            raise ValueError("width must be a finite positive number")
        for name in ("disabled", "password", "password_visible", "multiline", "read_only", "required", "show_counter"):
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
        focused_state = [False]
        is_error = bool(self.error)
        is_success = bool(self.success) and not is_error
        children = []
        if self.cursor is None:
            self.cursor = len(self.value)
        else:
            self.cursor = min(self.cursor, len(self.value))
        if self.leading_icon:
            icon = LayoutNode.box(width=20, height=20, accessibility_hidden=True)
            icon.paint_callback = lambda r, n: paint_lucide_icon(
                r,
                self.leading_icon,
                n.bounds,
                t.disabled_text if self.disabled else (t.danger if is_error else (t.primary if focused_state[0] else t.muted)),
                18,
            )
            children.append(icon)
        if self.prefix:
            children.append(
                _text_node(
                    self.prefix,
                    color=t.disabled_text if self.disabled else t.muted,
                    size=t.type_body_medium,
                    weight="medium",
                    font=t.font,
                    wrap=False,
                    role="text",
                )
            )
        has_text = bool(self.value or self._preedit_text)
        editor = LayoutNode(
            "text",
            text=self._display_value() if has_text else self.placeholder,
            text_color=t.disabled_text if self.disabled else (t.foreground if has_text else t.muted),
            font_family=t.font.family,
            font_size=t.type_body_medium,
            font_weight="normal",
            text_letter_spacing=self.letter_spacing,
            text_line_height=t.type_body_line_height,
            text_vertical_align="center",
            text_wrap=self.multiline,
            text_clip=True,
            text_cursor=self.cursor,
            accessibility_role="textbox",
            accessibility_label=self.label or self.placeholder or "Text field",
            accessibility_disabled=self.disabled,
            accessibility_read_only=self.read_only,
            accessibility_required=self.required,
            accessibility_value=self._accessible_value(),
            accessibility_invalid=is_error,
            accessibility_hint=self.error or self.helper_text or None,
        )
        editor.weight = 1
        editor.on_text_input = self._input
        editor.on_text_editing = self._editing
        editor.on_key_down = self._key_down
        editor.on_click = self._position_cursor
        editor.focus_ring_color = t.focus
        editor.focus_ring_width = 0
        children.append(editor)
        if self.suffix:
            children.append(
                _text_node(
                    self.suffix,
                    color=t.disabled_text if self.disabled else t.muted,
                    size=t.type_body_medium,
                    weight="medium",
                    font=t.font,
                    wrap=False,
                    role="text",
                )
            )
        effective_trailing = self.trailing_icon
        if effective_trailing is None:
            if is_error:
                effective_trailing = "triangle-alert"
            elif is_success:
                effective_trailing = "circle-check"
        if effective_trailing and (effective_trailing != "x" or self.value):
            trailing = LayoutNode.box(width=32, height=32, align=Alignment.CENTER)
            trailing_color = (
                t.disabled_text if self.disabled
                else (t.danger if effective_trailing == "triangle-alert" or is_error
                      else (t.success if effective_trailing == "circle-check"
                            else t.muted))
            )
            if effective_trailing == "x":
                clear_pill = LayoutNode.box(
                    width=18, height=18, radius=9,
                    background=t.surface_container_high,
                    accessibility_hidden=True,
                )
                clear_pill.paint_callback = lambda r, n: paint_lucide_icon(
                    r, "x", n.bounds, trailing_color, 12,
                )
                trailing.children.append(clear_pill)
            else:
                trailing.paint_callback = lambda r, n: paint_lucide_icon(
                    r,
                    ("eye" if self.password and not self.password_visible else
                     "eye-off" if self.password else effective_trailing),
                    n.bounds, trailing_color, 18,
                )
            if self.password and not self.disabled and not self.read_only:
                trailing.accessibility_role = "button"
                trailing.accessibility_label = "Show password" if not self.password_visible else "Hide password"
                trailing.on_click = self._toggle_password
            elif effective_trailing == "x" and self.value and not self.disabled and not self.read_only:
                trailing.accessibility_role = "button"
                trailing.accessibility_label = "Clear text"
                trailing.on_click = self._clear
            if trailing.on_click:
                trailing.focus_ring_color = t.focus
                trailing.focus_ring_width = 2
            children.append(trailing)
        background = (
            t.disabled_surface if self.disabled
            else t.surface_container_low
        )
        border_color = (
            t.border if self.disabled
            else (t.danger if is_error
                  else (t.success if is_success else t.outline_variant))
        )
        border_width = 1.0
        show_counter = self.show_counter and self.max_length is not None
        success_msg = self.success if isinstance(self.success, str) and self.success.strip() else None
        assistive_msg = self.error or success_msg or self.helper_text
        has_wrapper = bool(self.label or assistive_msg or show_counter)
        label_node = None
        label_backing = None
        shape = self.shape or Shape(dp(t.radius_large))
        input_node = _row(
            *children,
            spacing=t.space_2,
            padding=Insets.symmetric(horizontal=t.space_4, vertical=t.space_2),
            width=self.width,
            height=max(t.minimum_touch_target, t.type_body_line_height + 2 * t.space_2),
            min_height=t.minimum_touch_target,
            background=background,
            radius=shape.radius, corner_radii=shape.corner_radii, outline=shape.outline,
            border_color=border_color,
            border_width=border_width,
            key=None if has_wrapper else self.key,
            accessibility_role=None if has_wrapper else "group",
            accessibility_label=(
                None if has_wrapper else self.label or "Text field"
            ),
            accessibility_invalid=is_error,
            accessibility_disabled=self.disabled,
        )
        input_layer = input_node
        input_node.children = children
        input_node.focus_ring_color = t.danger if is_error else (t.success if is_success else t.focus)
        input_node.focus_ring_width = 2.0
        # The editor owns focus; use its modality flag to keep pointer focus
        # from painting a keyboard-only ring around the complete field.
        input_node._focus_visibility_node = editor

        def focus(_event=None):
            if self.disabled:
                return
            focused_state[0] = True
            if label_node is not None and not self.disabled:
                label_node.text_color = t.primary
            if not self.disabled and not self.read_only:
                input_node.background = t.surface_container
            _animate_node_border(input_node, t.danger if is_error else (t.success if is_success else t.focus))
            input_node.border_width = 2.0

        def blur(_event=None):
            focused_state[0] = False
            if label_node is not None:
                label_node.text_color = t.disabled_text if self.disabled else t.foreground
            input_node.background = background
            _animate_node_border(input_node, border_color)
            input_node.border_width = border_width

        def hover_enter(_event=None):
            if self.disabled or focused_state[0] or is_error or is_success:
                return
            _animate_node_border(input_node, t.outline)

        def hover_leave(_event=None):
            if self.disabled or focused_state[0]:
                return
            _animate_node_border(input_node, border_color)

        input_node.on_focus = focus
        input_node.on_blur = blur
        input_node.on_pointer_enter = hover_enter
        input_node.on_pointer_leave = hover_leave
        editor.on_focus = focus
        editor.on_blur = blur
        root = input_node
        counter_node = None
        if has_wrapper:
            wrapper_children = []
            if self.label:
                label_node = _text_node(
                        self.label,
                        color=t.disabled_text if self.disabled else t.foreground,
                        size=t.type_label_large,
                        weight="semibold",
                        font=t.font,
                        wrap=False,
                        role="label",
                        label=self.label,
                    )
                label_row_items = [label_node]
                if self.required:
                    label_row_items.append(
                        _text_node("*", color=t.danger, size=t.type_label_medium,
                                   weight="bold", font=t.font, wrap=False)
                    )
                elif self.optional_text:
                    label_row_items.append(
                        _text_node(f"({self.optional_text})", color=t.muted,
                                   size=t.type_label_medium, weight="normal",
                                   font=t.font, wrap=False)
                    )
                label_content = (
                    label_row_items[0] if len(label_row_items) == 1
                    else _row(*label_row_items, spacing=t.space_1)
                )
                label_backing = LayoutNode.box(
                    label_content,
                    position="absolute",
                    top=0,
                    left=16,
                    padding=Insets.symmetric(horizontal=6),
                    background=t.surface,
                    radius=4,
                )
                input_node.position = "absolute"
                input_node.top = 8
                input_node.left = 0
                input_layer = LayoutNode.stack(
                    input_node,
                    label_backing,
                    width=self.width,
                    height=input_node.height + 8,
                )
            wrapper_children.append(input_layer)
            if assistive_msg or show_counter:
                assistive_items = []
                if assistive_msg:
                    msg_color = t.danger if is_error else (t.success if is_success else t.muted)
                    msg_node = _text_node(
                        assistive_msg,
                        color=msg_color,
                        size=t.type_label_medium,
                        weight="medium" if (is_error or is_success) else "normal",
                        font=t.font,
                        wrap=True,
                        role="alert" if is_error else "text",
                        label=assistive_msg,
                    )
                    msg_node.weight = 1
                    assistive_items.append(msg_node)
                else:
                    spacer = LayoutNode.box(width=0, height=1)
                    spacer.weight = 1
                    assistive_items.append(spacer)
                if show_counter:
                    counter_color = (
                        t.danger if len(self.value) >= self.max_length else t.muted
                    )
                    counter_node = _text_node(
                        f"{len(self.value)}/{self.max_length}",
                        color=counter_color,
                        size=t.type_label_medium,
                        weight="normal",
                        font=t.font,
                        align="end",
                        wrap=False,
                    )
                    assistive_items.append(counter_node)
                wrapper_children.append(_row(*assistive_items, spacing=t.space_2, width=self.width))
            root = LayoutNode.column(
                *wrapper_children,
                spacing=t.space_1,
                width=self.width,
                key=self.key,
                accessibility_role="group",
                accessibility_label=self.label or "Text field",
                accessibility_invalid=is_error,
                accessibility_required=self.required,
                accessibility_hint=self.error or self.helper_text or None,
                accessibility_disabled=self.disabled,
            )
            root.accessibility_value = self._accessible_value()
        input_node._editor_node = editor
        root._input_node = input_node
        root._input_layer = input_layer
        root._editor_node = editor
        self._editor_node = editor
        self._counter_node = counter_node
        self._root_node = root
        return root

    def _input(self, event):
        if self.disabled or self.read_only:
            return False
        incoming = self.filter_input(getattr(event, "text", None) or "")
        if not incoming:
            if getattr(self, "_preedit_text", ""):
                self._editing(None)
            return True
        self._preedit_text = ""
        start, end = self._selection_bounds()
        available = None if self.max_length is None else max(
            0, self.max_length - (len(self.value) - (end - start))
        )
        if available is not None:
            incoming = incoming[:available]
        if not incoming:
            return True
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

    def _accessible_value(self):
        return "•" * len(self.value) if self.password else self.value

    def _display_value(self):
        preedit = getattr(self, "_preedit_text", "")
        text = self.value
        if preedit:
            start, end = self._selection_bounds()
            text = text[:start] + preedit + text[end:]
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
            root.accessibility_value = self._accessible_value()
        if editor is not None:
            editor.accessibility_value = self._accessible_value()
        counter = getattr(self, "_counter_node", None)
        if counter is not None and self.max_length is not None:
            counter.text = f"{len(self.value)}/{self.max_length}"
            counter.text_color = (
                self.theme.danger if len(self.value) >= self.max_length else self.theme.muted
            )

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
        if editor is None or self.disabled or self.read_only:
            return False
        text = getattr(event, "text", None) or ""
        start = max(0, int(getattr(event, "text_start", 0)))
        length = max(0, int(getattr(event, "text_length", 0)))
        selection = editor.text_selection
        offset, _ = self._selection_bounds()
        self._preedit_text = text
        self._sync_editor()
        editor.text_selection = selection
        if text:
            editor.text_composition = (offset, offset + len(text))
            editor.text_cursor = offset + min(len(text), start + length)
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
        if self.disabled:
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
                target = start if start != end and not modifiers & _MOD_SHIFT else previous_grapheme_boundary(self.value, cursor)
            else:
                target = end if start != end and not modifiers & _MOD_SHIFT else next_grapheme_boundary(self.value, cursor)
            if modifiers & _MOD_SHIFT:
                anchor = start if start != end and cursor == end else end if start != end else cursor
                editor.text_selection = None if anchor == target else (min(anchor, target), max(anchor, target))
            else:
                editor.text_selection = None
            self.cursor = target
            editor.text_cursor = target
            return True
        if self.read_only:
            return False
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
        input_node.padding = Insets.all(self.theme.space_3)
        input_node.cross_align = Alignment.START
        if self.label:
            node._input_layer.height = input_node.height + 8
        node._editor_node.text_wrap = True
        node._editor_node.text_vertical_align = "start"
        return node


@dataclass
class SecureField(TextField):
    password: bool = True
    trailing_icon: str | None = "eye"


@dataclass(kw_only=True)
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
    width = LayoutDimension(180)

    def filter_input(self, text: str) -> str:
        # Reject invalid commits as a unit. Stripping a decimal or sign changes the amount.
        start, end = self._selection_bounds()
        candidate = self.value[:start] + text + self.value[end:]
        if self.max_length is not None and len(candidate) > self.max_length:
            return ""
        if self.allow_negative:
            candidate = candidate.removeprefix("-")
        if self.decimal:
            candidate = candidate.replace(".", "", 1)
        return text if not candidate or candidate.isdecimal() else ""


@dataclass
class EmailField(TextField):
    label: str | None = "Email"
    placeholder: str = "name@example.com"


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
    placeholder: str = "000000"
    max_length: int | None = 6
    width = LayoutDimension(180)
    letter_spacing: float = 6.0
    show_counter: bool = True

    def build(self):
        node = super().build()
        node._editor_node.text_align = "center"
        return node

    def filter_input(self, text: str) -> str:
        return "".join(char for char in text if char.isdigit())


@dataclass
class CodeField(TextField):
    label: str | None = "Code"
    placeholder: str = "Enter code"


__all__ = ["CodeField", "DateInput", "EmailField", "NumberField", "OTPField", "PhoneField", "SearchBar", "SecureField", "TextArea", "TextField", "URLField"]
