"""Date and file selection widgets: Calendar, DatePicker and FilePicker."""
from __future__ import annotations

from ..composition_local import LocalTheme

import calendar as _calendar
from dataclasses import dataclass, field
from datetime import date, datetime
from math import isfinite
from typing import Callable, Sequence

from ..design_rules import LayoutRules
from ..layout import Alignment, Insets, LayoutNode
from ..theme import NativeTheme
from ._base import _text_node
from ._keycodes import (_ACTIVATE_KEYS, _KEY_DOWN, _KEY_END, _KEY_ESCAPE, _KEY_HOME, _KEY_LEFT, _KEY_PAGE_DOWN, _KEY_PAGE_UP, _KEY_RIGHT, _KEY_UP, _unmodified)
from .buttons import Button, IconButton
from .containers import Grid
from .text_input import TextField


def _rules(theme: NativeTheme) -> LayoutRules:
    return getattr(theme, "rules", LayoutRules())


def _positive_number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite positive number")
    result = float(value)
    if not isfinite(result) or result <= 0.0:
        raise ValueError(f"{name} must be a finite positive number")
    return result


def _validate_date(value: object, name: str) -> date:
    if not isinstance(value, date) or isinstance(value, datetime):
        raise TypeError(f"{name} must be a datetime.date (not datetime)")
    return value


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
class Calendar:
    """Month calendar with date constraints and native day selection."""
    value: date | None = None
    month: date | None = None
    min_date: date | None = None
    max_date: date | None = None
    on_change: Callable[[date], None] | None = None
    first_weekday: int = 0
    width: float | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None
    today: date | None = None
    on_dismiss: Callable[[], None] | None = None

    def __post_init__(self):
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        r = _rules(self.theme)
        if isinstance(self.first_weekday, bool) or self.first_weekday not in range(7):
            raise ValueError("first_weekday must be between 0 (Monday) and 6 (Sunday)")
        object.__setattr__(
            self,
            "width",
            _positive_number(r.calendar_width if self.width is None else self.width, "Calendar width"),
        )
        for name, value in (
            ("value", self.value),
            ("month", self.month),
            ("min_date", self.min_date),
            ("max_date", self.max_date),
        ):
            if value is not None:
                _validate_date(value, f"Calendar {name}")
        if self.min_date and self.max_date and self.min_date > self.max_date:
            raise ValueError("min_date cannot be after max_date")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("on_change must be callable")
        if self.on_dismiss is not None and not callable(self.on_dismiss):
            raise TypeError("on_dismiss must be callable")
        self.today = _validate_date(self.today, 'Calendar today') if self.today is not None else date.today()
        self.month = self._month_start(self.month or self.value or self.today)
        self.focused_date = self.value or self.today
        self._root: LayoutNode | None = None

    @staticmethod
    def _month_start(value: date) -> date:
        return date(value.year, value.month, 1)

    def _shift_month(self, delta: int) -> None:
        month_index = self.month.month - 1 + delta
        year = self.month.year + month_index // 12
        month = month_index % 12 + 1
        candidate = date(year, month, 1)
        if self.min_date and candidate.replace(day=_calendar.monthrange(year, month)[1]) < self.min_date:
            return
        if self.max_date and candidate > self.max_date:
            return
        self.month = candidate
        self.focused_date = date(year, month, min(self.focused_date.day, _calendar.monthrange(year, month)[1]))
        self._sync()

    def _move_focus(self, value: date) -> None:
        if self.min_date and value < self.min_date:
            value = self.min_date
        if self.max_date and value > self.max_date:
            value = self.max_date
        self.focused_date = value
        self.month = self._month_start(value)
        self._sync()

    def _day_key_down(self, event, value: date) -> bool:
        value = self.focused_date
        key = getattr(event, "key", None)
        code = getattr(key, "keycode", key)
        mod = int(getattr(key, "mod", getattr(event, "mod", 0)) or 0)
        if not _unmodified(mod) and not (mod == 0x0001 and code in (_KEY_PAGE_UP, _KEY_PAGE_DOWN)):
            return False
        delta = {_KEY_LEFT: -1, _KEY_RIGHT: 1, _KEY_UP: -7, _KEY_DOWN: 7}.get(code)
        if delta is not None:
            self._move_focus(value.fromordinal(value.toordinal() + delta))
            return True
        if code in (_KEY_PAGE_UP, _KEY_PAGE_DOWN):
            year_step = 12 if mod & 0x0001 else 1
            self._shift_month(-year_step if code == _KEY_PAGE_UP else year_step)
            return True
        if code == _KEY_HOME:
            self._move_focus(value.fromordinal(value.toordinal() - ((value.weekday() - self.first_weekday) % 7)))
            return True
        if code == _KEY_END:
            self._move_focus(value.fromordinal(value.toordinal() + (6 - ((value.weekday() - self.first_weekday) % 7))))
            return True
        if code in _ACTIVATE_KEYS:
            self._select(value)
            return True
        if code == _KEY_ESCAPE:
            if self.on_dismiss is not None:
                self.on_dismiss()
            return True
        return False

    def _select(self, value: date) -> None:
        if (self.min_date and value < self.min_date) or (self.max_date and value > self.max_date):
            return
        self.value = value
        self.month = self._month_start(value)
        self.focused_date = value
        self._sync()
        if self.on_change is not None:
            self.on_change(value)

    def _build_nodes(self) -> list[LayoutNode]:
        t = self.theme
        r = _rules(t)
        card_pad = r.space(2)
        inner_width = max(1.0, self.width - 2.0 * card_pad)
        month_label = date(self.month.year, self.month.month, 1).strftime("%B %Y")
        previous_month = date(self.month.year - (self.month.month == 1), 12 if self.month.month == 1 else self.month.month - 1, 1)
        next_month = date(self.month.year + (self.month.month == 12), 1 if self.month.month == 12 else self.month.month + 1, 1)
        previous_disabled = bool(self.min_date and previous_month.replace(day=_calendar.monthrange(previous_month.year, previous_month.month)[1]) < self.min_date)
        next_disabled = bool(self.max_date and next_month > self.max_date)
        previous = IconButton(
            "chevron-left",
            "Previous month",
            on_click=lambda _event=None: self._shift_month(-1),
            disabled=previous_disabled,
            theme=t,
        ).build()
        next_button = IconButton(
            "chevron-right",
            "Next month",
            on_click=lambda _event=None: self._shift_month(1),
            disabled=next_disabled,
            theme=t,
        ).build()
        heading = _text_node(
            month_label,
            color=t.foreground,
            size=t.type_title_medium,
            weight="semibold",
            font=t.font,
            align="center",
            wrap=False,
            role="heading",
            label=month_label,
        )
        heading.weight = 1.0
        header = LayoutNode.row(
            previous,
            heading,
            next_button,
            spacing=r.space(2),
            width=inner_width,
            cross_align=Alignment.CENTER,
        )

        names = list(_calendar.day_abbr)
        names = names[self.first_weekday:] + names[:self.first_weekday]
        weekdays = Grid(
            children=[
                _text_node(
                    name,
                    color=t.muted,
                    size=t.type_label_small,
                    weight="semibold",
                    font=t.font,
                    align="center",
                    wrap=False,
                )
                for name in names
            ],
            columns=7,
            column_gap=2,
            row_gap=2,
            width=inner_width,
            accessibility_label="Days of week",
        ).build()

        cal = _calendar.Calendar(firstweekday=self.first_weekday)
        weeks = cal.monthdatescalendar(self.month.year, self.month.month)
        while len(weeks) < 6:
            last_day = weeks[-1][-1]
            weeks.append([last_day.fromordinal(last_day.toordinal() + i) for i in range(1, 8)])

        day_nodes: list[LayoutNode] = []
        cell_height = r.control_height("small")
        cell_font_size = t.type_label_medium
        cell_v_pad = max(0.0, (cell_height - cell_font_size * 1.35) / 2.0)
        for week in weeks[:6]:
            for day in week:
                in_month = day.month == self.month.month
                disabled = (
                    (self.min_date is not None and day < self.min_date)
                    or (self.max_date is not None and day > self.max_date)
                )
                selected = self.value == day
                today = self.today == day
                focused = self.focused_date == day
                accessible_date = day.strftime("%A, %B %d, %Y")
                if disabled:
                    reason = "before the minimum date" if self.min_date and day < self.min_date else "after the maximum date"
                    accessible_date = f"{accessible_date}, unavailable: {reason}"
                node = _text_node(
                    str(day.day),
                    color=(
                        t.on_primary if selected else
                        t.disabled_text if disabled else
                        t.muted if not in_month else t.foreground
                    ),
                    size=cell_font_size,
                    weight="semibold" if selected or today else "normal",
                    font=t.font,
                    padding=Insets.symmetric(vertical=cell_v_pad, horizontal=0.0),
                    align="center",
                    wrap=False,
                    background=t.primary if selected else (t.primary_soft if focused else None),
                    radius=t.radius_small,
                    height=max(cell_height, t.minimum_touch_target),
                    role="button",
                    label=accessible_date,
                    disabled=disabled,
                    selected=selected,
                    on_click=None if disabled else (lambda _event=None, value=day: self._select(value)),
                )
                node.border_color = t.focus if focused else (t.on_primary if selected else t.primary) if today else None
                node.border_width = 2 if focused else (1 if today else 0)
                node.focus_ring_color = None if disabled else t.focus
                node.focus_ring_width = 0 if disabled else 2
                node.accessibility_focused = focused
                node.on_key_down = None if disabled else (lambda event, value=day: self._day_key_down(event, value))
                day_nodes.append(
                    LayoutNode.box(
                        node,
                        accessibility_role="button",
                        accessibility_label=accessible_date,
                        accessibility_value=day.isoformat(),
                        accessibility_disabled=disabled,
                        accessibility_selected=selected,
                        accessibility_focused=focused,
                    )
                )

        days = Grid(
            children=day_nodes,
            columns=7,
            column_gap=2,
            row_gap=2,
            min_column_width=None,
            width=inner_width,
            accessibility_label="Month days",
        ).build()
        return [header, weekdays, days]

    def _sync(self) -> None:
        if self._root is not None:
            self._root.children = self._build_nodes()

    def build(self) -> LayoutNode:
        r = _rules(self.theme)
        self._root = LayoutNode.column(
            *self._build_nodes(),
            spacing=r.space(2),
            padding=Insets.all(r.space(2)),
            width=self.width,
            background=self.theme.surface,
            radius=self.theme.radius_small,
            border_color=self.theme.border,
            border_width=1,
            key=self.key,
            accessibility_role="group",
            accessibility_label="Calendar",
        )
        self._root.focus_ring_color = self.theme.focus
        self._root.focus_ring_width = 2
        return self._root


@dataclass
class DatePicker:
    """Editable date field with an optional anchored calendar popover."""
    value: date | str | None = None
    placeholder: str = "Select date"
    min_date: date | None = None
    max_date: date | None = None
    on_change: Callable[[date | None], None] | None = None
    first_weekday: int = 0
    width: float | None = None
    expanded: bool = False
    disabled: bool = False
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None
    label: str | None = None
    helper_text: str | None = None
    error_text: str | None = None
    date_format: str = "%Y-%m-%d"
    overlay_manager: object | None = None
    clearable: bool = True

    def __post_init__(self):
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        r = _rules(self.theme)
        if isinstance(self.value, str):
            try:
                self.value = date.fromisoformat(self.value)
            except ValueError:
                try:
                    self.value = datetime.strptime(self.value, self.date_format).date()
                except (ValueError, TypeError) as exc:
                    raise ValueError('DatePicker value must match date_format or ISO YYYY-MM-DD') from exc
        if self.value is not None:
            _validate_date(self.value, "DatePicker value")
        for name, bound in (("min_date", self.min_date), ("max_date", self.max_date)):
            if bound is not None:
                _validate_date(bound, f"DatePicker {name}")
        if self.min_date and self.max_date and self.min_date > self.max_date:
            raise ValueError("min_date cannot be after max_date")
        if self.value is not None and (
            (self.min_date and self.value < self.min_date)
            or (self.max_date and self.value > self.max_date)
        ):
            raise ValueError("DatePicker value is outside the allowed date range")
        if isinstance(self.first_weekday, bool) or self.first_weekday not in range(7):
            raise ValueError("first_weekday must be between 0 (Monday) and 6 (Sunday)")
        if not isinstance(self.date_format, str) or not self.date_format.strip():
            raise ValueError("date_format must be a non-empty strftime format")
        try:
            date(2026, 3, 14).strftime(self.date_format)
        except (TypeError, ValueError) as exc:
            raise ValueError("date_format must be a valid strftime format") from exc
        for name in ("label", "helper_text", "error_text"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"{name} must be a non-empty string when provided")
        if not isinstance(self.expanded, bool) or not isinstance(self.disabled, bool) or not isinstance(self.clearable, bool):
            raise TypeError("expanded, disabled and clearable must be booleans")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("on_change must be callable")
        object.__setattr__(
            self, "width",
            _positive_number(r.calendar_width if self.width is None else self.width, "DatePicker width"),
        )
        if self.disabled:
            self.expanded = False
        self.is_open = bool(self.expanded)
        self._root: LayoutNode | None = None
        self._trigger: LayoutNode | None = None
        self._field: TextField | None = None
        self._message_node: LayoutNode | None = None
        self._overlay_handle = None
        self._draft = self._formatted_value()
        self._validation_error: str | None = None
        if self.overlay_manager is not None:
            self._validate_overlay_manager(self.overlay_manager)

    def _formatted_value(self) -> str:
        return self.value.strftime(self.date_format) if self.value else ""

    @staticmethod
    def _validate_overlay_manager(manager):
        if not callable(getattr(manager, "show_popover", None)) or not callable(getattr(manager, "dismiss", None)):
            raise TypeError("overlay_manager must provide show_popover() and dismiss()")

    def attach_overlay_manager(self, manager):
        if manager is not None:
            self._validate_overlay_manager(manager)
        was_open = self.is_open
        if was_open:
            self._set_open(False)
        self.overlay_manager = manager
        if was_open:
            self._set_open(True)
        return self

    def _set_message(self, message: str | None, *, error: bool = False) -> None:
        self._validation_error = message if error else None
        if self._message_node is not None and message:
            self._message_node.text = message
            self._message_node.text_color = self.theme.danger if error else self.theme.muted
            self._message_node.accessibility_label = message
        elif self._message_node is not None and not message:
            if self._root is not None and self._message_node in self._root.children:
                self._root.children.remove(self._message_node)
            self._message_node = None
        elif message and self._root is not None:
            self._message_node = _text_node(
                message,
                color=self.theme.danger if error else self.theme.muted,
                size=self.theme.type_body_small,
                font=self.theme.font,
                wrap=True,
            )
            self._root.children.insert(2 if self.label else 1, self._message_node)

    def _typed_changed(self, value: str) -> None:
        self._draft = value
        candidate = None
        try:
            candidate = datetime.strptime(value.strip(), self.date_format).date()
        except (ValueError, TypeError):
            self._set_message("Enter a valid date in the shown format.", error=True)
            return
        if (self.min_date and candidate < self.min_date) or (self.max_date and candidate > self.max_date):
            self._set_message("Date is outside the allowed range.", error=True)
            return
        self._set_message(self.helper_text, error=False)
        changed = candidate != self.value
        self.value = candidate
        if changed and self.on_change is not None:
            self.on_change(candidate)

    def _typed_submit(self, _value: str) -> None:
        self._typed_changed(self._draft)
        if self._validation_error is None:
            self._set_open(False)

    def _picked(self, value: date) -> None:
        if self.disabled:
            return
        self.value = value
        self._draft = self._formatted_value()
        self._set_message(self.helper_text, error=False)
        if self._field is not None:
            self._field.value = self._draft
            self._field.cursor = len(self._draft)
            self._field.anchor = self._field.cursor
            self._field._sync_node()
        self._set_open(False)
        if self.on_change is not None:
            self.on_change(value)

    def _clear(self, _event=None) -> None:
        if self.disabled or not self.clearable:
            return
        changed = self.value is not None
        self.value = None
        self._draft = ""
        self._set_message(self.helper_text, error=False)
        if self._field is not None:
            self._field.value = ""
            self._field.cursor = self._field.anchor = 0
            self._field._sync_node()
        if changed and self.on_change is not None:
            self.on_change(None)

    def _pick_today(self, _event=None) -> None:
        today = date.today()
        if (self.min_date and today < self.min_date) or (self.max_date and today > self.max_date):
            return
        self._picked(today)

    def _set_open(self, opened: bool) -> None:
        opened = bool(opened)
        if self.disabled or opened == self.is_open:
            return
        if self.overlay_manager is None:
            self.is_open = opened
            self.expanded = opened
            if self._root is not None:
                self._sync()
            return
        if opened:
            from .overlays import Popover
            self.is_open = self.expanded = True
            calendar = self._calendar_content()
            popover = Popover(
                calendar,
                width=self.width,
                padding=_rules(self.theme).space(2),
                spacing=0,
                theme=self.theme,
            )
            try:
                self._overlay_handle = self.overlay_manager.show_popover(
                    popover,
                    anchor=self._trigger,
                    placement="bottom",
                    on_dismiss=self._overlay_dismissed,
                )
            except Exception:
                self._overlay_dismissed("show-failed")
                raise
        else:
            self.is_open = self.expanded = False
            handle = self._overlay_handle
            self._overlay_handle = None
            if handle is not None:
                self.overlay_manager.dismiss(handle, reason="programmatic")
            if self._trigger is not None:
                self._trigger.accessibility_expanded = False

    def _overlay_dismissed(self, _reason="programmatic") -> None:
        self._overlay_handle = None
        self.is_open = self.expanded = False
        if self._trigger is not None:
            self._trigger.accessibility_expanded = False

    def _toggle(self, _event=None) -> None:
        self._set_open(not self.is_open)

    def _calendar_content(self) -> LayoutNode:
        calendar = Calendar(
            value=self.value,
            min_date=self.min_date,
            max_date=self.max_date,
            on_change=self._picked,
            first_weekday=self.first_weekday,
            width=self.width,
            theme=self.theme,
            on_dismiss=lambda: self._set_open(False),
        ).build()
        actions = [
            Button("Today", variant="text", on_click=self._pick_today, theme=self.theme).build(),
        ]
        if self.clearable:
            actions.append(Button("Clear", variant="text", on_click=self._clear, theme=self.theme).build())
        calendar.children.append(
            LayoutNode.row(*actions, spacing=_rules(self.theme).space(2), width=calendar.width)
        )
        return calendar

    def _sync(self) -> None:
        if self._root is None:
            return
        self._field = TextField(
            value=self._draft,
            placeholder=self.placeholder,
            width=max(1.0, self.width - self.theme.control_height_medium - self.theme.space_2),
            on_change=self._typed_changed,
            on_submit=self._typed_submit,
            disabled=self.disabled,
            theme=self.theme,
        )
        field_node = self._field.build()
        field_node.accessibility_label = self.label or self.placeholder
        field_node.accessibility_value = self._draft or None
        icon = IconButton(
            "calendar-days", "Open calendar",
            on_click=self._toggle, disabled=self.disabled, theme=self.theme,
        ).build()
        self._trigger = LayoutNode.row(
            field_node, icon,
            spacing=_rules(self.theme).space(1),
            width=self.width,
            cross_align=Alignment.CENTER,
            accessibility_role="group",
            accessibility_label=self.label or self.placeholder,
            accessibility_expanded=self.is_open,
            accessibility_disabled=self.disabled,
        )
        self._trigger.on_click = None if self.disabled else self._toggle
        self._trigger.focus_ring_color = None if self.disabled else self.theme.focus
        self._trigger.focus_ring_width = 0 if self.disabled else 2
        self._trigger.accessibility_invalid = bool(self.error_text or self._validation_error)
        self._trigger.accessibility_hint = self.error_text or self._validation_error or self.helper_text
        self._trigger.on_key_down = None if self.disabled else self._trigger_key_down
        children = []
        if self.label:
            children.append(_text_node(
                self.label, color=self.theme.foreground,
                size=self.theme.type_label_large, font=self.theme.font, wrap=False,
            ))
        children.append(self._trigger)
        message = self.error_text or self._validation_error or self.helper_text
        if message:
            self._message_node = _text_node(
                message,
                color=self.theme.danger if self.error_text or self._validation_error else self.theme.muted,
                size=self.theme.type_body_small,
                font=self.theme.font,
                wrap=True,
            )
            children.append(self._message_node)
        else:
            self._message_node = None
        if self.is_open and self.overlay_manager is None:
            children.append(self._calendar_content())
        self._root.children = children
        if self.is_open and self.overlay_manager is not None and self._overlay_handle is None:
            self._set_open(True)

    def _trigger_key_down(self, event) -> bool:
        key = getattr(event, "key", None)
        code = getattr(key, "keycode", key)
        mod = int(getattr(key, "mod", getattr(event, "mod", 0)) or 0)
        if _unmodified(mod) and code in _ACTIVATE_KEYS:
            self._toggle()
            return True
        if _unmodified(mod) and code == _KEY_ESCAPE and self.is_open:
            self._set_open(False)
            return True
        return False

    def build(self) -> LayoutNode:
        was_open = self.is_open
        self._root = LayoutNode.column(
            spacing=_rules(self.theme).space(2),
            width=self.width,
            key=self.key,
            accessibility_role="group",
            accessibility_label=self.label or self.placeholder,
        )
        self.is_open = self.expanded = False
        self._sync()
        if was_open:
            self._set_open(True)
        return self._root


@dataclass
class FilePicker:
    """Button that launches an SDL-backed open/save/folder dialog service."""
    dialog_service: object
    mode: str = "open"
    label: str = "Choose file"
    filters: Sequence[tuple[str, str]] = ()
    default_location: str | None = None
    allow_many: bool = False
    disabled: bool = False
    on_change: Callable[[tuple[str, ...]], None] | None = None
    on_error: Callable[[], None] | None = None
    theme: NativeTheme = field(default_factory=lambda: LocalTheme.current)
    key: str | None = None

    _DIALOG_METHODS = {
        "open": "show_open_file_dialog",
        "save": "show_save_file_dialog",
        "folder": "show_open_folder_dialog",
    }

    def __post_init__(self):
        if self.mode not in self._DIALOG_METHODS:
            raise ValueError("FilePicker mode must be open, save or folder")
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("FilePicker label must not be empty")
        if self.default_location is not None and (
            not isinstance(self.default_location, str) or not self.default_location.strip()
        ):
            raise ValueError("default_location must be a non-empty string or None")
        if isinstance(self.filters, (str, bytes)):
            raise TypeError("filters must be (display_name, extension_pattern) pairs")
        normalized_filters = tuple(
            tuple(item) if isinstance(item, (tuple, list)) else ()
            for item in self.filters
        )
        for item in normalized_filters:
            if len(item) != 2 or not all(isinstance(value, str) and value for value in item):
                raise ValueError("filters must be (display_name, extension_pattern) pairs")
        object.__setattr__(self, "filters", normalized_filters)
        if self.mode == "folder" and self.filters:
            raise ValueError("Folder pickers do not accept file filters")
        if self.mode == "save" and self.allow_many:
            raise ValueError("Save file pickers do not support allow_many=True")
        if not isinstance(self.allow_many, bool) or not isinstance(self.disabled, bool):
            raise TypeError("allow_many and disabled must be booleans")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("on_change must be callable")
        if self.on_error is not None and not callable(self.on_error):
            raise TypeError("on_error must be callable")
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme instance")
        method_name = self._DIALOG_METHODS[self.mode]
        if not callable(getattr(self.dialog_service, method_name, None)):
            raise TypeError(f"dialog_service must implement {method_name}()")
        self.value: tuple[str, ...] = ()
        self._button: LayoutNode | None = None

    def _completed(self, paths, _filter_index=-1) -> None:
        if paths is None:
            if self.on_error is not None:
                self.on_error()
            return
        if isinstance(paths, str):
            paths = (paths,)
        else:
            try:
                paths = tuple(paths)
            except TypeError as exc:
                raise TypeError("FilePicker result must be a path or a sequence of paths") from exc
        if not paths:
            return
        if any(not isinstance(path, str) or not path for path in paths):
            raise ValueError("FilePicker results must contain non-empty path strings")
        self.value = paths
        if self._button is not None:
            self._button.text = ", ".join(paths)
            self._button.accessibility_value = self._button.text
        if self.on_change is not None:
            self.on_change(paths)

    def _open(self, _event=None) -> None:
        if self.disabled:
            return
        method_name = self._DIALOG_METHODS[self.mode]
        method = getattr(self.dialog_service, method_name, None)
        if not callable(method):
            raise TypeError(f"dialog_service must implement {method_name}()")
        kwargs: dict[str, object] = {"default_location": self.default_location}
        if self.mode != "folder":
            kwargs["filters"] = self.filters
        if self.mode in {"open", "folder"}:
            kwargs["allow_many"] = self.allow_many
        method(self._completed, **kwargs)

    def build(self) -> LayoutNode:
        display = ", ".join(self.value) if self.value else self.label
        self._button = Button(
            display,
            on_click=self._open,
            variant="outline",
            disabled=self.disabled,
            theme=self.theme,
            key=self.key,
        ).build()
        self._button.accessibility_label = self.label
        self._button.accessibility_value = display if self.value else None
        return self._button