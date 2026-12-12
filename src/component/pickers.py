"""Calendar and file/value picker components."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
import calendar as _calendar
from typing import Callable, Sequence

from layout import Alignment, Insets, LayoutNode, MainAxisAlignment
from ._base import Component, _row, _text_node
from ._catalog import component_type
from ._lucide import paint_lucide_icon


@dataclass
class Calendar(Component):
    value: date | None = None
    min_date: date | None = None
    max_date: date | None = None
    today: date | None = None
    on_change: Callable[[date], None] | None = None
    width: float = 280
    disabled: bool = False

    def __post_init__(self):
        super().__post_init__()
        if self.min_date is not None and self.max_date is not None and self.min_date > self.max_date:
            raise ValueError("min_date must not be after max_date")
        if self.value is not None and not isinstance(self.value, date):
            raise TypeError("value must be a date or None")
        self.month = date((self.value or date.today()).year, (self.value or date.today()).month, 1)
        self.focused_date = self.value

    def _build_month(self):
        t = self.theme
        year, month = self.month.year, self.month.month
        title = f"{_calendar.month_name[month]} {year}"

        def nav(icon, label, delta):
            node = LayoutNode.box(width=36, height=36, radius=t.radius_small,
                                  accessibility_role="button", accessibility_label=label)
            node.paint_callback = lambda renderer,target: paint_lucide_icon(
                renderer, icon, target.bounds, t.foreground, 18)
            if not self.disabled:
                node.on_click = lambda _e=None, d=delta: self._move_month(d)
            return node

        header = LayoutNode.row(
            nav("chevron-left", "Previous month", -1),
            _text_node(title, color=t.foreground, size=t.type_title_medium,
                       weight="semibold", font=t.font, align="center", role="text"),
            nav("chevron-right", "Next month", 1),
            spacing=t.space_2, main_align=MainAxisAlignment.CENTER, cross_align=Alignment.CENTER,
            height=44,
        )
        header.children[1].weight = 1

        weekdays = LayoutNode.row(*[
            _text_node(day, color=t.muted, size=t.type_label_small, align="center",
                       font=t.font, role="text")
            for day in ("Mon","Tue","Wed","Thu","Fri","Sat","Sun")
        ], spacing=0, height=28)

        first = date(year, month, 1)
        monday_offset = (first.weekday()) % 7
        start = first - timedelta(days=monday_offset)
        cells=[]
        for index in range(42):
            day=start+timedelta(days=index)
            disabled = self.disabled or (
                (self.min_date is not None and day < self.min_date) or
                (self.max_date is not None and day > self.max_date)
            )
            selected = self.value == day
            is_today = (self.today or date.today()) == day
            focused = self.focused_date == day
            label=f"{day.strftime('%A')}, {day.strftime('%B')} {day.day:02d}, {day.year}"
            button=LayoutNode.box(
                width=34, height=34, radius=t.radius_small,
                text=f"{day.day}", text_color=t.foreground,
                font_size=t.type_body_medium,
                text_align="center", text_vertical_align="center",
                background=t.primary_soft if selected else None,
                border_color=t.primary if is_today else None,
                border_width=1 if is_today else 0,
                accessibility_role="button", accessibility_label=label,
                accessibility_value=day.isoformat(),
                accessibility_selected=selected,
                accessibility_focused=focused,
                accessibility_disabled=disabled,
                focus_ring_color=None if disabled else t.focus,
                focus_ring_width=0 if disabled else 2,
            )
            if not disabled:
                button.on_click=lambda _e=None,d=day: self._select(d)
            def key_down(event=None,d=day):
                from ._keys import _KEY_RIGHT,_KEY_LEFT,_KEY_UP,_KEY_DOWN,_KEY_PAGE_DOWN
                code=getattr(getattr(event,"key",None),"keycode",None)
                if code == _KEY_RIGHT: target=d+timedelta(days=1)
                elif code == _KEY_LEFT: target=d-timedelta(days=1)
                elif code == _KEY_DOWN: target=d+timedelta(days=7)
                elif code == _KEY_UP: target=d-timedelta(days=7)
                elif code == _KEY_PAGE_DOWN:
                    next_month=date(d.year+(d.month==12), d.month%12+1, 1)
                    self.month=next_month
                    self.focused_date=d
                    self._rebuild_calendar()
                    return True
                else:
                    return False
                self.focused_date=target
                if target.month != self.month.month or target.year != self.month.year:
                    self.month=date(target.year,target.month,1)
                self._rebuild_calendar()
                return True
            button.on_key_down=key_down
            cell=LayoutNode.box(button, width=36, height=36,
                                accessibility_value=day.isoformat(),
                                accessibility_label=label)
            cells.append(cell)
        grid=LayoutNode("grid", cells, grid_columns=7, grid_column_gap=2,
                        grid_row_gap=2, width=self.width, height=252)
        today_button=_text_node("Today",color=t.primary,size=t.type_label_medium,
                                 weight="semibold",font=t.font,align="center",
                                 padding=Insets.symmetric(horizontal=8,vertical=4),
                                 role="button",on_click=lambda _e=None:self._select(self.today or date.today()))
        footer=LayoutNode.row(LayoutNode.box(width=0,weight=1),today_button,
                              spacing=t.space_2,height=36)
        root=LayoutNode.column(header, weekdays, grid, footer, spacing=t.space_1,
                               width=self.width, padding=Insets.all(t.space_2),
                               background=t.surface, radius=t.radius_large,
                               border_color=t.outline_variant,border_width=1,
                               key=self.key, accessibility_role="grid",
                               accessibility_label="Calendar")
        self._root=root
        return root

    def build(self):
        return self._build_month()

    def _rebuild_calendar(self):
        if hasattr(self,"_root"):
            root=self._root
            rebuilt=self._build_month()
            root.children=rebuilt.children
            root.accessibility_label="Calendar"
            self._root=root
            for cell in rebuilt.children[2].children:
                button=cell.children[0]
                button.accessibility_focused = button.accessibility_value == (
                    self.focused_date.isoformat() if self.focused_date else None
                )
                cell.accessibility_focused=button.accessibility_focused

    def _move_month(self, delta):
        month=self.month.month-1+delta
        year=self.month.year+month//12
        month=month%12+1
        self.month=date(year,month,1)
        self._rebuild_calendar()

    def _select(self, day):
        if self.disabled:
            return
        if self.min_date and day<self.min_date or self.max_date and day>self.max_date:
            return
        self.value=day
        self.focused_date=day
        if self.on_change:
            self.on_change(day)


@dataclass
class DatePicker(Component):
    value: date | str | None = None
    date_format: str = "%Y-%m-%d"
    label: str | None = None
    helper_text: str | None = None
    error_text: str | None = None
    on_change: Callable[[date | None], None] | None = None
    disabled: bool = False
    expanded: bool = False
    min_date: date | None = None
    max_date: date | None = None
    overlay_manager: object | None = None

    def __post_init__(self):
        super().__post_init__()
        if isinstance(self.value,str):
            try:
                self.value=datetime.strptime(self.value,"%Y-%m-%d").date()
            except ValueError:
                pass
        self._validation_error=None

    def _formatted(self):
        if not isinstance(self.value,date):
            return ""
        return self.value.strftime(self.date_format)

    def build(self):
        t=self.theme
        field=_text_node(self._formatted(), color=t.foreground, size=t.type_body_medium,
                         font=t.font, role="textbox", label=self.label or "Date",
                         padding=Insets.symmetric(horizontal=t.space_2,vertical=t.space_1),
                         border_color=t.danger if self._validation_error else t.outline_variant,
                         border_width=1,radius=t.radius_small,height=44,
                         width=280)
        field.accessibility_role="combobox"
        field.accessibility_label=self.label or "Date"
        field.accessibility_value=self._formatted()
        field.focus_ring_color=None if self.disabled else t.focus
        field.focus_ring_width=0 if self.disabled else 2
        field.on_click=None if self.disabled else self._toggle
        self._trigger=field
        field_container=LayoutNode.box(field,width=280,height=44,
                                       accessibility_role="group")
        field_container.on_click=field.on_click
        field_container.focus_ring_color=field.focus_ring_color
        field_container.focus_ring_width=field.focus_ring_width
        children=[]
        if self.label:
            children.append(_text_node(self.label, color=t.foreground, size=t.type_label_medium,
                                       weight="semibold", font=t.font, role="text"))
        children.append(field_container)
        if self._validation_error:
            message=_text_node(self._validation_error,color=t.danger,size=t.type_body_small,
                               font=t.font,role="text")
            self._message_node=message
            children.append(message)
        root=LayoutNode.column(*children,spacing=t.space_1,key=self.key,
                              accessibility_role="group")
        if self.expanded:
            calendar=Calendar(value=self.value if isinstance(self.value,date) else date.today(),
                              on_change=self._commit,min_date=self.min_date,max_date=self.max_date,
                              theme=t).build()
            root.children.append(calendar)
        self._root=root
        return root

    def _toggle(self,_event=None):
        self.expanded=not self.expanded
        if self.overlay_manager is not None:
            if self.expanded:
                calendar=Calendar(value=self.value if isinstance(self.value,date) else date.today(),
                                  on_change=self._commit,min_date=self.min_date,max_date=self.max_date,
                                  theme=self.theme).build()
                self.overlay_manager.show(calendar,kind="popover",anchor=self._trigger)
            else:
                self.overlay_manager.dismiss_all()
        elif hasattr(self,"_root"):
            if self.expanded:
                calendar=Calendar(value=self.value if isinstance(self.value,date) else date.today(),
                                  on_change=self._commit,min_date=self.min_date,max_date=self.max_date,
                                  theme=self.theme).build()
                self._root.children.append(calendar)
            elif len(self._root.children)>1:
                self._root.children.pop()

    def _set_open(self,value):
        self.expanded=value
        if not value and self.overlay_manager is not None:
            self.overlay_manager.dismiss_all()
        elif value and self.overlay_manager is not None:
            calendar=Calendar(value=self.value if isinstance(self.value,date) else date.today(),
                              on_change=self._commit,min_date=self.min_date,max_date=self.max_date,
                              theme=self.theme).build()
            self.overlay_manager.show(calendar,kind="popover",anchor=self._trigger)

    def attach_overlay_manager(self,manager):
        self.overlay_manager=manager
        return self

    @property
    def is_open(self):
        return self.expanded

    def _typed_changed(self,text):
        try:
            value=datetime.strptime(text,self.date_format).date()
        except (ValueError,TypeError):
            self._validation_error="Enter a valid date in the shown format."
            self._message_node=_text_node(self._validation_error,color=self.theme.danger,
                                           size=self.theme.type_body_small,font=self.theme.font,
                                           role="text")
            if hasattr(self,"_root"):
                self._root.children.append(self._message_node)
            return
        self._validation_error=None
        self.value=value
        if self.on_change:
            self.on_change(value)

    def _commit(self,value):
        self.value=value
        self.expanded=False
        if self.on_change:
            self.on_change(value)

    def _clear(self):
        self.value=None
        self.expanded=False
        if self.on_change:
            self.on_change(None)


@dataclass
class FilePicker(Component):
    service: object
    mode: str = "open"
    filters: tuple = ()
    on_change: Callable[[tuple[str,...]],None] | None = None
    on_error: Callable[[],None] | None = None
    label: str = "Choose file"

    def __post_init__(self):
        super().__post_init__()
        if self.mode not in {"open","save","folder"}:
            raise ValueError("mode must be open, save or folder")

    def build(self):
        t=self.theme
        node=_text_node(self.value if isinstance(getattr(self,"value",None),str)
                        else self.label,
                        color=t.foreground,size=t.type_body_medium,
                        weight="medium",font=t.font,align="center",
                        padding=Insets.symmetric(horizontal=t.space_3,vertical=t.space_2),
                        background=t.surface,border_color=t.outline_variant,border_width=1,
                        radius=t.radius_small,role="button",label=self.label,
                        height=44,on_click=self._open)
        self._button=node
        return node

    def _open(self,_event=None):
        def done(paths,status):
            if status in {-1,1} or not paths:
                if self.on_error:
                    self.on_error()
                return
            values=tuple(paths)
            self.value=values
            if hasattr(self,"_button"):
                self._button.text=str(values[0]) if len(values)==1 else str(values)
            if self.on_change:
                self.on_change(values if len(values)>1 else values)
        kwargs={"filters":self.filters} if self.filters else {}
        if self.mode=="save":
            method=getattr(self.service,"show_save_file_dialog",None)
        elif self.mode=="folder":
            method=getattr(self.service,"show_open_folder_dialog",None)
        else:
            method=getattr(self.service,"show_open_file_dialog",None)
        if method is None:
            if self.on_error:
                self.on_error()
            return
        method(done,**kwargs)


CalendarDay = component_type("CalendarDay","chip")
CalendarHeader = component_type("CalendarHeader","row")
DateRangePicker = component_type("DateRangePicker","field")
DatePickerDialog = component_type("DatePickerDialog","dialog")
DateRangeField = component_type("DateRangeField","field")
WeekPicker = component_type("WeekPicker","field")
MonthPicker = component_type("MonthPicker","field")
YearPicker = component_type("YearPicker","field")
TimePicker = component_type("TimePicker","field")
TimeInput = component_type("TimeInput","field")
Countdown = component_type("Countdown","status")
Timer = component_type("Timer","status")
NumberPicker = component_type("NumberPicker","field")
WheelPicker = component_type("WheelPicker","field")
ColorPicker = component_type("ColorPicker","field")
RatingBar = component_type("RatingBar","field")
RatingIndicator = component_type("RatingIndicator","status")
Dial = component_type("Dial","field")

__all__=["Calendar","CalendarDay","CalendarHeader","ColorPicker","Countdown","DatePicker","DatePickerDialog","DateRangeField","DateRangePicker","Dial","FilePicker","MonthPicker","NumberPicker","RatingBar","RatingIndicator","TimeInput","TimePicker","Timer","WeekPicker","WheelPicker","YearPicker"]
