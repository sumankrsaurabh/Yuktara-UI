"""Single-line and multi-line text editing controls: TextField and TextArea."""
from __future__ import annotations

from ..composition_local import LocalTheme

from dataclasses import dataclass, field
from math import isfinite
from typing import Callable

from ..design_rules import LayoutRules
from ..design_math import MD as CONTROL_MD
from ..layout import Insets, LayoutNode
from ..text.measure import (
    grapheme_spans,
    next_grapheme_boundary,
    normalize_grapheme_boundary,
    previous_grapheme_boundary,
)
from ..theme import NativeTheme
from ._keycodes import (
    _KEY_BACKSPACE,
    _KEY_DELETE,
    _KEY_DOWN,
    _KEY_END,
    _KEY_ESCAPE,
    _KEY_HOME,
    _KEY_KP_ENTER,
    _KEY_LEFT,
    _KEY_RETURN,
    _KEY_RIGHT,
    _KEY_UP,
    _MOD_CTRL,
    _MOD_SHIFT,
)


def _rules(theme: NativeTheme) -> LayoutRules:
"""Return the spacing and sizing rules configured by the active theme."""
    return getattr(theme, "rules", LayoutRules())


def _positive_number(value: float, name: str) -> float:
"""Validate a finite numeric value greater than zero."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite positive number")
    result = float(value)
    if not isfinite(result) or result <= 0.0:
        raise ValueError(f"{name} must be a finite positive number")
    return result


@dataclass
class TextField:
    """Single-line native text input with keyboard focus and editing."""
    value: str = ""
    placeholder: str = ""
    width: float = 240
    height: float | None = None
    on_change: Callable[[str], None] | None = None
    on_submit: Callable[[str], None] | None = None
    max_length: int | None = None
    disabled: bool = False
    read_only: bool = False
    font_size: float = 15
    font_family: str | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    multiline: bool = False
    secure: bool = False
    clipboard: object | None = field(default=None, repr=False, compare=False)
    text_input: object | None = field(default=None, repr=False, compare=False)
    key: str | None = None
    label: str | None = None
    error_text: str | None = None

    def __post_init__(self):
    """Validate editor options and initialize cursor, selection and IME state."""
        if not isinstance(self.value, str) or not isinstance(self.placeholder, str):
            raise TypeError("TextField value and placeholder must be strings")
        if self.label is not None and (not isinstance(self.label, str) or not self.label.strip()):
            raise ValueError("label must be a non-empty string or None")
        if self.error_text is not None and (not isinstance(self.error_text, str) or not self.error_text.strip()):
            raise ValueError("error_text must be a non-empty string or None")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        resolved_height = CONTROL_MD["height"] if self.height is None else self.height
        object.__setattr__(self, "width", _positive_number(self.width, "TextField width"))
        object.__setattr__(self, "height", _positive_number(resolved_height, "TextField height"))
        object.__setattr__(self, "font_size", _positive_number(self.font_size, "TextField font_size"))
        if self.font_family is None:
            self.font_family = self.theme.font.family
        elif not isinstance(self.font_family, str) or not self.font_family.strip():
            raise ValueError("TextField font_family must be a non-empty string")
        if self.max_length is not None:
            if isinstance(self.max_length, bool) or not isinstance(self.max_length, int) or self.max_length < 0:
                raise ValueError("max_length must be a non-negative integer")
            if len(self.value) > self.max_length:
                self.value = self.value[:normalize_grapheme_boundary(self.value, self.max_length, forward=False)]
        if not isinstance(self.disabled, bool) or not isinstance(self.read_only, bool) or not isinstance(self.multiline, bool) or not isinstance(self.secure, bool):
            raise TypeError("disabled, read_only, multiline and secure must be booleans")
        if self.secure and self.multiline:
            raise ValueError("Secure text fields must be single-line")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("on_change must be callable")
        if self.on_submit is not None and not callable(self.on_submit):
            raise TypeError("on_submit must be callable")
        self.cursor = len(self.value)
        self.anchor = self.cursor
        self._focused = False
        self._hovered = False
        self._selecting = False
        self._composition_text = ""
        self._composition_range = (self.cursor, self.cursor)
        self._composition_original_selection = (self.anchor, self.cursor)
        self._composition_cursor = 0
        self._composition_selection_length = 0
        self._built_node: LayoutNode | None = None

    def _ime_service(self):
    """Return the text-input service, falling back to the configured clipboard."""
        return self.text_input if self.text_input is not None else self.clipboard

    @property
    def selection(self) -> tuple[int, int]:
    """Return the selected range with the lower offset first."""
        limit = len(self.value)
        anchor = max(0, min(limit, self.anchor))
        cursor = max(0, min(limit, self.cursor))
        return (min(anchor, cursor), max(anchor, cursor))

    def _display_text(self) -> str:
    """Build visible text, including the placeholder or temporary IME composition."""
        if self._composition_text:
            start, end = self._composition_range
            display = self.value[:start] + self._composition_text + self.value[end:]
            return self._mask(display) if self.secure else display
        if not self.value and not self._focused:
            return self.placeholder
        return self._mask(self.value) if self.secure else self.value

    @staticmethod
    def _mask(value: str) -> str:
    """Mask password characters while preserving newline positions."""
        return "".join("\n" if char == "\n" else "•" for char in value)

    def _visual_cursor(self) -> int:
    """Return the caret offset including any active IME composition."""
        if self._composition_text:
            return self._composition_range[0] + self._composition_cursor
        return max(0, min(len(self.value), self.cursor))

    def _clear_composition(self, *, restore_selection: bool = True) -> bool:
    """End IME composition and optionally restore the selection from before it began."""
        if not self._composition_text:
            return False
        if restore_selection:
            self.anchor, self.cursor = self._composition_original_selection
        self._composition_text = ""
        self._composition_range = (self.cursor, self.cursor)
        self._composition_original_selection = (self.anchor, self.cursor)
        self._composition_cursor = 0
        self._composition_selection_length = 0
        if self._built_node is not None:
            self._built_node.text_composition = None
            self._built_node.text_layout = None
        return True

    def _sync_scroll(self, node: LayoutNode, visual_cursor: int) -> None:
    """Scroll the text viewport only when needed to keep the caret visible."""
        if not self._focused:
            return
        layout = node.text_layout
        caret_x = visual_cursor * self.font_size * 0.55
        caret_y = 0.0
        line_height = max(self.font_size * 1.35, 1.0)
        if layout is not None and callable(getattr(layout, "caret_position", None)):
            caret_x, caret_y, line_index = layout.caret_position(visual_cursor)
            if getattr(layout, "lines", None):
                line_height = layout.lines[line_index].height or layout.line_height
        visible_width = node.content_bounds.width
        visible_height = node.content_bounds.height
        if visible_width > 0:
            if caret_x - node.text_scroll_x > visible_width - 3:
                node.text_scroll_x = max(0.0, caret_x - visible_width + 3)
            elif caret_x < node.text_scroll_x:
                node.text_scroll_x = caret_x
        if self.multiline and visible_height > 0:
            if caret_y + line_height - node.text_scroll_y > visible_height:
                node.text_scroll_y = max(0.0, caret_y + line_height - visible_height)
            elif caret_y < node.text_scroll_y:
                node.text_scroll_y = caret_y

    def _sync_node(self) -> None:
    """Synchronize editor state with the retained layout node used by the renderer."""
        node = self._built_node
        if node is None:
            return
        limit = len(self.value)
        self.cursor = max(0, min(limit, self.cursor))
        self.anchor = max(0, min(limit, self.anchor))
        display_text = self._display_text()
        if node.text != display_text:
            node.text_layout = None
        node.text = display_text
        node.text_color = (
            self.theme.disabled_text if self.disabled else
            self.theme.muted if not self.value else self.theme.foreground
        )
        node.accessibility_value = (
            "Password entered" if self.secure and self.value else
            "" if self.secure else self.value
        )
        node.accessibility_focused = self._focused

        visual_cursor = min(len(node.text or ""), self._visual_cursor())
        if self._composition_text:
            composition_start = self._composition_range[0]
            node.text_composition = (
                composition_start,
                composition_start + len(self._composition_text),
            )
            if self._composition_selection_length:
                selection_start = composition_start + self._composition_cursor
                node.text_selection = (
                    selection_start,
                    selection_start + self._composition_selection_length,
                )
            else:
                node.text_selection = None
        else:
            node.text_composition = None
            node.text_selection = (
                self.selection if self._focused and self.selection[0] != self.selection[1]
                else None
            )
        node.text_cursor = visual_cursor if self._focused else None
        self._sync_scroll(node, visual_cursor)

    def _update_text_input_area(self, _node=None) -> None:
    """Update the platform IME candidate-window rectangle from the current caret."""
        node = self._built_node
        if not self._focused or node is None:
            return
        visual_cursor = min(len(node.text or ""), self._visual_cursor())
        self._sync_scroll(node, visual_cursor)
        set_input_area = getattr(self._ime_service(), "set_text_input_area", None)
        if not callable(set_input_area):
            return
        layout = node.text_layout
        if layout is None or not callable(getattr(layout, "caret_position", None)):
            return
        caret_x, caret_y, line_index = layout.caret_position(visual_cursor)
        line_height = layout.lines[line_index].height or layout.line_height
        area = node.content_bounds
        if area.width <= 0 or area.height <= 0:
            return
        geometry = (
            round(area.x),
            round(area.y + caret_y - node.text_scroll_y),
            max(1, round(area.width)),
            max(1, round(line_height)),
            min(max(0, round(caret_x - node.text_scroll_x)), max(1, round(area.width))),
        )
        if geometry == getattr(self, "_last_text_input_area", None):
            return
        set_input_area(*geometry)
        self._last_text_input_area = geometry

    def build(self) -> LayoutNode:
    """Create the text node and connect keyboard, pointer, focus and IME handlers."""
        r = _rules(self.theme)
        node = LayoutNode(
            "text",
            text=self._display_text(),
            width=self.width,
            height=self.height,
            padding=Insets.symmetric(
                horizontal=CONTROL_MD["pad_x"],
                vertical=CONTROL_MD["pad_y"],
            ),
            text_vertical_align="start" if self.multiline else "center",
            min_height=CONTROL_MD["hit"],
            background=self.theme.disabled_surface if self.disabled else self.theme.surface_container_lowest,
            radius=CONTROL_MD["radius"],
            border_color=(
                self.theme.danger if self.error_text else
                self.theme.focus if self._focused else
                self.theme.outline if self._hovered else self.theme.outline_variant
            ),
            border_width=2 if self._focused or self.error_text else 1,
            focus_ring_color=self.theme.focus,
            text_color=(
                self.theme.disabled_text if self.disabled else
                self.theme.muted if not self.value else self.theme.foreground
            ),
            font_size=self.font_size,
            font_family=self.font_family,
            text_wrap=self.multiline,
            text_clip=True,
            key=self.key,
            accessibility_role="textbox",
            accessibility_label=self.label or self.placeholder or ("Text area" if self.multiline else "Text field"),
            accessibility_hint=self.error_text,
            accessibility_invalid=self.error_text is not None,
            accessibility_value=self.value,
            accessibility_disabled=self.disabled,
            accessibility_read_only=self.read_only,
            on_pointer_down=None if self.disabled else self._pointer_down,
            on_pointer_move=None if self.disabled else self._pointer_move,
            on_pointer_up=None if self.disabled else self._pointer_up,
            on_key_down=None if self.disabled else self._key_down,
            on_text_input=None if self.disabled else self._text_input,
            on_text_editing=None if self.disabled else self._text_editing,
            on_text_layout=self._update_text_input_area,
            on_pointer_enter=None if self.disabled else self._pointer_enter,
            on_pointer_leave=None if self.disabled else self._pointer_leave,
            on_focus=self._focus,
            on_blur=self._blur,
        )
        node.text_line_height = CONTROL_MD["line"]
        self._built_node = node
        self._sync_node()
        return node

    def _focus(self, _event=None) -> None:
    """Start native text input and update the editor's focused appearance."""
        self._focused = True
        self._last_text_input_area = None
        service = self._ime_service()
        start_text_input = getattr(service, "start_text_input", None)
        if callable(start_text_input) and not self.disabled and not self.read_only:
            start_text_input()
        self._sync_node()
        if self._built_node is not None:
            self._built_node.border_color = self.theme.danger if self.error_text else self.theme.focus
            self._built_node.border_width = 2

    def _pointer_enter(self, _event=None) -> None:
    """Apply the hover border when the editor is not focused."""
        self._hovered = True
        if self._built_node is not None and not self._focused:
            self._built_node.border_color = self.theme.danger if self.error_text else self.theme.outline

    def _pointer_leave(self, _event=None) -> None:
    """Restore the resting border when the pointer leaves the editor."""
        self._hovered = False
        if self._built_node is not None and not self._focused:
            self._built_node.border_color = self.theme.danger if self.error_text else self.theme.outline_variant

    def _blur(self, _event=None) -> None:
    """Stop native text input and clear temporary composition and selection state."""
        self._clear_composition(restore_selection=True)
        self._focused = False
        self._selecting = False
        self._last_text_input_area = None
        service = self._ime_service()
        stop_text_input = getattr(service, "stop_text_input", None)
        if callable(stop_text_input):
            stop_text_input()
        clear_composition = getattr(service, "clear_composition", None)
        if callable(clear_composition):
            clear_composition()
        self.anchor = self.cursor
        self._sync_node()
        if self._built_node is not None:
            self._built_node.border_color = self.theme.danger if self.error_text else self.theme.outline_variant
            self._built_node.border_width = 2 if self.error_text else 1

    def _offset_from_pointer(self, event) -> int:
    """Convert pointer coordinates into a valid text offset."""
        pointer = getattr(event, "pointer", None)
        node = self._built_node
        if pointer is None or node is None or not self.value:
            return 0 if not self.value else self.cursor
        local_x = pointer.x - node.content_bounds.x + node.text_scroll_x
        local_y = pointer.y - node.content_bounds.y + node.text_scroll_y
        layout = node.text_layout
        if (
            layout is not None
            and not self._composition_text
            and node.text == self.value
            and callable(getattr(layout, "offset_at", None))
        ):
            return normalize_grapheme_boundary(
                self.value, layout.offset_at(local_x, local_y), forward=False
            )
        char_width = max(1.0, self.font_size * 0.55)
        line_height = max(self.font_size * 1.35, 1.0)
        spans = grapheme_spans(self.value)
        if self.multiline:
            line_index = max(0, int(local_y // line_height))
            lines = self.value.split("\n")
            line_index = min(line_index, max(0, len(lines) - 1))
            line_start = sum(len(part) + 1 for part in lines[:line_index])
            line_text = lines[line_index] if lines else ""
            clusters = list(grapheme_spans(line_text))
            column_x = max(0.0, local_x)
            for a, b in clusters:
                if column_x < (a + b) * 0.5 * char_width:
                    return line_start + a
            return line_start + len(line_text)
        column_x = max(0.0, local_x)
        for a, b in spans:
            if column_x < ((a + b) / 2) * char_width:
                return a
        return len(self.value)

    def _pointer_down(self, event) -> None:
    """Move the caret to the pointer and begin drag-selection tracking."""
        if self.disabled:
            return
        self._clear_composition(restore_selection=True)
        self.cursor = self._offset_from_pointer(event)
        self.anchor = self.cursor
        self._selecting = True
        self._sync_node()

    def _pointer_move(self, event) -> None:
    """Extend the current text selection while the pointer is dragged."""
        if not getattr(self, "_selecting", False) or self.disabled:
            return
        self.cursor = self._offset_from_pointer(event)
        self._sync_node()

    def _pointer_up(self, _event=None) -> None:
    """Finish pointer-driven text selection."""
        self._selecting = False

    def _clipboard_get(self) -> str | None:
    """Read text from the clipboard when a getter is available."""
        getter = getattr(self.clipboard, "get_text", None)
        return getter() if callable(getter) else None

    def _clipboard_set(self, value: str) -> bool:
    """Write text to the clipboard and report whether it was supported."""
        setter = getattr(self.clipboard, "set_text", None)
        if callable(setter):
            setter(value)
            return True
        return False

    def _previous_word_boundary(self, pos: int) -> int:
    """Find the start offset of the word before the supplied position."""
        idx = max(0, min(len(self.value), pos))
        while idx > 0 and self.value[idx - 1].isspace():
            idx = previous_grapheme_boundary(self.value, idx)
        while idx > 0 and not self.value[idx - 1].isspace():
            idx = previous_grapheme_boundary(self.value, idx)
        return idx

    def _next_word_boundary(self, pos: int) -> int:
    """Find the end offset of the word after the supplied position."""
        limit = len(self.value)
        idx = max(0, min(limit, pos))
        while idx < limit and self.value[idx].isspace():
            idx = next_grapheme_boundary(self.value, idx)
        while idx < limit and not self.value[idx].isspace():
            idx = next_grapheme_boundary(self.value, idx)
        return idx

    def _replace_selection(self, inserted: str) -> bool:
    """Replace selected text while respecting editability and maximum length."""
        if self.disabled or self.read_only:
            return False
        start, end = self.selection
        start = normalize_grapheme_boundary(self.value, start)
        end = normalize_grapheme_boundary(self.value, end, forward=True)
        room = (
            None
            if self.max_length is None
            else max(0, self.max_length - (len(self.value) - (end - start)))
        )
        if room is not None and len(inserted) > room:
            inserted = inserted[:normalize_grapheme_boundary(inserted, room, forward=False)]
        if not inserted and start == end:
            return False
        self.value = self.value[:start] + inserted + self.value[end:]
        self.cursor = start + len(inserted)
        self.anchor = self.cursor
        self._sync_node()
        if self.on_change is not None:
            self.on_change(self.value)
        return True

    def _text_editing(self, event) -> bool:
    """Update temporary text composition received from the platform input method."""
        if self.disabled or self.read_only:
            return False
        text = getattr(event, "text", None) or ""
        if not text:
            changed = self._clear_composition(restore_selection=True)
            if changed:
                self._sync_node()
            return True

        if not self._composition_text:
            self._composition_original_selection = (self.anchor, self.cursor)
            self._composition_range = self.selection

        try:
            start = int(getattr(event, "text_start", -1))
        except (TypeError, ValueError):
            start = -1
        try:
            length = int(getattr(event, "text_length", -1))
        except (TypeError, ValueError):
            length = -1
        if start < 0:
            start = len(text)
        start = normalize_grapheme_boundary(text, min(len(text), start), forward=False)
        end = start if length <= 0 else min(len(text), start + length)
        end = normalize_grapheme_boundary(text, end, forward=True)
        self._composition_text = text
        self._composition_cursor = start
        self._composition_selection_length = max(0, end - start)
        self._sync_node()
        return True

    def _text_input(self, event) -> bool:
    """Insert committed text received from the platform input method."""
        if self.disabled or self.read_only:
            return False
        text = getattr(event, "text", None) or ""
        if not text:
            return False
        self._clear_composition(restore_selection=True)
        if not self.multiline:
            text = text.replace("\r", "").replace("\n", "")
        return self._replace_selection(text)

    def _key_down(self, event) -> bool:
    """Handle editing shortcuts, cursor navigation and submit keys."""
        if self.disabled:
            return False
        key = getattr(event, "key", None)
        if key is None:
            return False
        code = getattr(key, "keycode", key)
        mods = int(getattr(key, "modifiers", getattr(key, "mod", getattr(event, "mod", 0))) or 0)
        if self._composition_text:
            if code == _KEY_ESCAPE:
                self._clear_composition(restore_selection=True)
                clear_composition = getattr(self._ime_service(), "clear_composition", None)
                if callable(clear_composition):
                    clear_composition()
                self._sync_node()
                return True
            self._clear_composition(restore_selection=True)
            self._sync_node()
        shift = bool(mods & _MOD_SHIFT)
        control = bool(mods & _MOD_CTRL)
        if control and code in (ord("a"), ord("A")):
            self.anchor, self.cursor = 0, len(self.value)
            self._sync_node()
            return True
        if control and code in (ord("c"), ord("C")):
            start, end = self.selection
            if start != end:
                self._clipboard_set(self.value[start:end])
            return True
        if control and code in (ord("x"), ord("X")):
            start, end = self.selection
            if start != end and not self.read_only:
                if self._clipboard_set(self.value[start:end]):
                    return self._replace_selection("")
            return True
        if control and code in (ord("v"), ord("V")):
            if not self.read_only:
                value = self._clipboard_get()
                if isinstance(value, str):
                    if not self.multiline:
                        value = value.replace("\r", "").replace("\n", "")
                    return self._replace_selection(value)
                return True
            return True
        if code in (_KEY_RETURN, _KEY_KP_ENTER):
            if self.multiline:
                return self._replace_selection("\n")
            if self.on_submit is not None:
                self.on_submit(self.value)
            return True
        if code == _KEY_ESCAPE:
            return True
        if code == _KEY_BACKSPACE:
            if self.read_only:
                return True
            if self.selection[0] == self.selection[1] and self.cursor > 0:
                self.anchor = (
                    self._previous_word_boundary(self.cursor)
                    if control
                    else previous_grapheme_boundary(self.value, self.cursor)
                )
            return self._replace_selection("")
        if code == _KEY_DELETE:
            if self.read_only:
                return True
            if self.selection[0] == self.selection[1] and self.cursor < len(self.value):
                self.anchor = (
                    self._next_word_boundary(self.cursor)
                    if control
                    else next_grapheme_boundary(self.value, self.cursor)
                )
            return self._replace_selection("")
        if code in (_KEY_LEFT, _KEY_RIGHT, _KEY_HOME, _KEY_END):
            if code == _KEY_LEFT:
                if not shift and self.selection[0] != self.selection[1]:
                    next_cursor = self.selection[0]
                elif control:
                    next_cursor = self._previous_word_boundary(self.cursor)
                else:
                    next_cursor = previous_grapheme_boundary(self.value, self.cursor)
            elif code == _KEY_RIGHT:
                if not shift and self.selection[0] != self.selection[1]:
                    next_cursor = self.selection[1]
                elif control:
                    next_cursor = self._next_word_boundary(self.cursor)
                else:
                    next_cursor = next_grapheme_boundary(self.value, self.cursor)
            elif code == _KEY_HOME:
                if self.multiline and not control:
                    next_cursor = self.value.rfind("\n", 0, self.cursor) + 1
                else:
                    next_cursor = 0
            else:
                if self.multiline and not control:
                    next_cursor = self.value.find("\n", self.cursor)
                    if next_cursor < 0:
                        next_cursor = len(self.value)
                else:
                    next_cursor = len(self.value)
            if not shift:
                self.anchor = next_cursor
            self.cursor = next_cursor
            self._sync_node()
            return True
        if self.multiline and code in (_KEY_UP, _KEY_DOWN):
            layout = self._built_node.text_layout if self._built_node is not None else None
            if layout is not None and callable(getattr(layout, "caret_position", None)):
                x, y, _line = layout.caret_position(self.cursor)
                target_y = y - layout.line_height if code == _KEY_UP else y + layout.line_height
                next_cursor = normalize_grapheme_boundary(
                    self.value, layout.offset_at(x, max(0.0, target_y)), forward=False
                )
            else:
                current_line_start = self.value.rfind("\n", 0, self.cursor) + 1
                column = self.cursor - current_line_start
                if code == _KEY_UP:
                    previous_end = current_line_start - 1
                    previous_start = self.value.rfind("\n", 0, max(0, previous_end)) + 1
                    previous_text = self.value[previous_start:max(previous_start, previous_end)]
                    boundaries = [0] + [b for _, b in grapheme_spans(previous_text)]
                    next_cursor = previous_start + max((b for b in boundaries if b <= column), default=0)
                else:
                    current_end = self.value.find("\n", self.cursor)
                    current_end = len(self.value) if current_end < 0 else current_end
                    next_start = current_end + 1
                    if next_start > len(self.value):
                        return True
                    next_end = self.value.find("\n", next_start)
                    next_end = len(self.value) if next_end < 0 else next_end
                    target_text = self.value[next_start:next_end]
                    boundaries = [0] + [b for _, b in grapheme_spans(target_text)]
                    next_cursor = next_start + max((b for b in boundaries if b <= column), default=0)
            if not shift:
                self.anchor = next_cursor
            self.cursor = next_cursor
            self._sync_node()
            return True
        return False


@dataclass
class TextArea(TextField):
    """Multi-line text editor with basic line and cursor navigation."""
    height: float = 128
    multiline: bool = True


@dataclass
class SecureField(TextField):
    """Single-line password editor that masks both visual and semantic values."""
    secure: bool = True