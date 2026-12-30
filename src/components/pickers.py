"""Calendar and file/value picker components."""
from __future__ import annotations
from . import button as _buttons
from ._component_base import LayoutDimension

from dataclasses import KW_ONLY, dataclass
from datetime import date, datetime, timedelta
import calendar as _calendar
from typing import Callable, Sequence

from layout import Alignment, Insets, LayoutNode, MainAxisAlignment
from ._base import WidgetComponent, _interactive, _row, _text_node
from ._catalog import CatalogComponent
from .display import Text
from ._lucide import paint_lucide_icon


@dataclass
class Calendar(WidgetComponent):
    value: date | None = None
    min_date: date | None = None
    max_date: date | None = None
    today: date | None = None
    on_change: Callable[[date], None] | None = None
    width = LayoutDimension(280)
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
            node = LayoutNode.box(width=36, height=36, radius=18,
                                  accessibility_role="button", accessibility_label=label)
            node.paint_callback = lambda renderer,target: paint_lucide_icon(
                renderer, icon, target.bounds, t.disabled_text if self.disabled else t.foreground, 18)
            _interactive(node, t, disabled=self.disabled,
                         on_click=lambda _e=None, d=delta: self._move_month(d))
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
            in_month = day.month == month
            focused = self.focused_date == day
            label=f"{day.strftime('%A')}, {day.strftime('%B')} {day.day:02d}, {day.year}"
            day_fg = (
                t.disabled_text if disabled
                else (t.on_primary if selected else (t.primary if is_today else (t.foreground if in_month else t.muted)))
            )
            button=LayoutNode.box(
                width=34, height=34, radius=17,
                text=f"{day.day}", text_color=day_fg,
                font_size=t.type_body_medium,
                font_weight="semibold" if (selected or is_today) else "normal",
                text_align="center", text_vertical_align="center",
                background=t.primary if selected else None,
                border_color=t.primary if (is_today and not selected) else None,
                border_width=1.5 if (is_today and not selected) else 0,
                accessibility_role="button", accessibility_label=label,
                accessibility_value=day.isoformat(),
                accessibility_selected=selected,
                accessibility_focused=focused,
                accessibility_disabled=disabled,
                focus_ring_color=None if disabled else t.focus,
                focus_ring_width=0 if disabled else 2,
            )
            _interactive(button, t, disabled=disabled,
                         on_click=lambda _e=None, d=day: self._select(d))
            def key_down(event=None,d=day):
                from ._keys import _KEY_RIGHT,_KEY_LEFT,_KEY_UP,_KEY_DOWN,_KEY_PAGE_DOWN
                code=getattr(getattr(event,"key",None),"keycode",None)
                if code == _KEY_RIGHT:
                    target = d + timedelta(days=1)
                elif code == _KEY_LEFT:
                    target = d - timedelta(days=1)
                elif code == _KEY_DOWN:
                    target = d + timedelta(days=7)
                elif code == _KEY_UP:
                    target = d - timedelta(days=7)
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
                               width=self.width, padding=Insets.all(t.space_3),
                               background=t.surface, radius=t.radius_large,
                               border_color=t.outline_variant,border_width=1,
                               key=self.key, accessibility_role="grid",
                               accessibility_label="Calendar")
        root.shadow_elevation = 1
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
class DatePicker(WidgetComponent):
    value: date | str | None = None
    _: KW_ONLY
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
class FilePicker(WidgetComponent):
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


@dataclass
class ColorPicker(WidgetComponent):
    value: int = 0xFF0088FF
    swatches: Sequence[int] = (
        0xFF0088FF, 0xFF5856D6, 0xFF34C759, 0xFFFF9500,
        0xFFFF3B30, 0xFFAF52DE, 0xFF00C7BE, 0xFF1E293B,
    )
    on_change: Callable[[int], None] | None = None
    title: str = "Color"

    def build(self):
        t = self.theme
        nodes = []
        for color in self.swatches:
            selected = color == self.value
            swatch = LayoutNode.box(
                width=28, height=28, radius=14,
                background=color,
                border_color=t.foreground if selected else t.outline_variant,
                border_width=2.5 if selected else 1,
                accessibility_role="button",
                accessibility_label=f"#{color & 0xFFFFFF:06X}",
                accessibility_selected=selected,
            )
            def pick(_e=None, c=color):
                self.value = c
                for item, sw in zip(nodes, self.swatches):
                    sel = sw == c
                    item.border_color = t.foreground if sel else t.outline_variant
                    item.border_width = 2.5 if sel else 1
                    item.accessibility_selected = sel
                hex_lbl.text = f"#{c & 0xFFFFFF:06X}"
                if self.on_change:
                    self.on_change(c)
            swatch.on_click = pick
            nodes.append(swatch)
        hex_lbl = _text_node(
            f"#{self.value & 0xFFFFFF:06X}",
            color=t.muted, size=t.type_label_medium, weight="semibold", font=t.font, wrap=False,
        )
        header = _row(
            _text_node(self.title, color=t.foreground, size=t.type_label_large, weight="semibold", font=t.font, wrap=False),
            LayoutNode.box(width=0, height=1, weight=1),
            hex_lbl,
            spacing=t.space_2,
        )
        grid = LayoutNode.row(*nodes, spacing=t.space_2, flex_wrap=True, wrap_spacing=t.space_2)
        root = LayoutNode.column(
            header, grid,
            spacing=t.space_2,
            padding=Insets.all(t.space_3),
            background=t.surface,
            border_color=t.outline_variant,
            border_width=1,
            radius=t.radius_large,
            key=self.key,
            accessibility_role="group",
            accessibility_label=self.title,
        )
        root.shadow_elevation = 1
        return root


@dataclass
class TimePicker(WidgetComponent):
    hour: int = 9
    minute: int = 30
    _: KW_ONLY
    on_change: Callable[[int, int], None] | None = None
    title: str = "Time"

    def build(self):
        t = self.theme
        h_text = _text_node(f"{self.hour:02d}", color=t.primary, size=t.type_headline_medium,
                            weight="bold", font=t.font, align="center",
                            padding=Insets.symmetric(horizontal=t.space_3, vertical=t.space_2),
                            background=t.primary_soft, radius=t.radius_medium, wrap=False)
        colon = _text_node(":", color=t.foreground, size=t.type_headline_medium,
                           weight="bold", font=t.font, wrap=False)
        m_text = _text_node(f"{self.minute:02d}", color=t.foreground, size=t.type_headline_medium,
                            weight="bold", font=t.font, align="center",
                            padding=Insets.symmetric(horizontal=t.space_3, vertical=t.space_2),
                            background=t.surface_container, radius=t.radius_medium, wrap=False)
        def bump_h(delta):
            self.hour = (self.hour + delta) % 24
            h_text.text = f"{self.hour:02d}"
            if self.on_change:
                self.on_change(self.hour, self.minute)
        def bump_m(delta):
            self.minute = (self.minute + delta) % 60
            m_text.text = f"{self.minute:02d}"
            if self.on_change:
                self.on_change(self.hour, self.minute)
        h_text.on_click = lambda _e=None: bump_h(1)
        m_text.on_click = lambda _e=None: bump_m(5)
        root = LayoutNode.column(
            _text_node(self.title, color=t.muted, size=t.type_label_medium, weight="semibold", font=t.font, wrap=False),
            _row(h_text, colon, m_text, spacing=t.space_2),
            spacing=t.space_2,
            padding=Insets.all(t.space_3),
            background=t.surface,
            border_color=t.outline_variant,
            border_width=1,
            radius=t.radius_large,
            key=self.key,
            accessibility_role="group",
            accessibility_label=self.title,
        )
        root.shadow_elevation = 1
        return root


@dataclass
class Timer(WidgetComponent):
    seconds: int = 90
    title: str = "Timer"
    icon: str = "activity"

    def build(self):
        t = self.theme
        mins, secs = divmod(max(0, int(self.seconds)), 60)
        hrs, mins = divmod(mins, 60)
        formatted = f"{hrs:02d}:{mins:02d}:{secs:02d}" if hrs else f"{mins:02d}:{secs:02d}"
        ic = LayoutNode.box(width=18, height=18, accessibility_hidden=True)
        ic.paint_callback = lambda r, n: paint_lucide_icon(r, self.icon, n.bounds, t.primary, 16)
        node = _row(
            ic,
            _text_node(formatted, color=t.foreground, size=t.type_title_medium,
                       weight="semibold", font=t.font, wrap=False),
            spacing=t.space_2,
            padding=Insets.symmetric(horizontal=t.space_3, vertical=t.space_2),
            background=t.surface,
            border_color=t.outline_variant,
            border_width=1,
            radius=t.radius_pill,
            key=self.key,
            accessibility_role="timer",
            accessibility_label=f"{self.title}: {formatted}",
        )
        node.shadow_elevation = 1
        return node


Countdown = Timer
class _Picker(CatalogComponent):
    def change(self, value):
        self.value = value
        if getattr(self, "on_change", None):
            self.on_change(value)


class NumberPicker(_Picker):
    minimum, maximum, step = 0, 100, 1

    def build(self):
        from math import isfinite
        self.value = getattr(self, "value", self.minimum)
        if (not all(map(isfinite, (self.minimum, self.maximum, self.value, self.step)))
                or not self.minimum <= self.value <= self.maximum or self.step <= 0):
            raise ValueError("Invalid picker range or step")
        label = Text(self.format_value(), theme=self.theme).build()
        def move(delta):
            value = min(self.maximum, max(self.minimum, self.value + delta*self.step))
            if value != self.value:
                self.change(value)
                label.text = root.accessibility_value = self.format_value()
        root = _row(_buttons.Button(lambda: move(-1), '-', theme=self.theme),
                    label, _buttons.Button(lambda: move(1), '+', theme=self.theme),
                    spacing=self.theme.space_2, key=self.key, accessibility_role="spinbutton",
                    accessibility_label=getattr(self, "title", type(self).__name__),
                    accessibility_value=label.text)
        return root

    def format_value(self):
        return str(self.value)


class MonthPicker(NumberPicker):
    minimum, maximum = 1, 12

    def format_value(self):
        return _calendar.month_name[self.value]


class YearPicker(NumberPicker):
    minimum, maximum = 1, 9999
    value = date.today().year


class WeekPicker(NumberPicker):
    minimum = 1

    def build(self):
        self.maximum = date(getattr(self, "year", date.today().year), 12, 28).isocalendar().week
        return super().build()


class WheelPicker(_Picker):
    def build(self):
        items = tuple(getattr(self, "items", ()))
        if not items:
            raise ValueError("WheelPicker requires items")
        index = items.index(getattr(self, "value", items[0]))
        label = Text(str(items[index]), theme=self.theme).build()
        def move(delta):
            nonlocal index
            index = (index + delta) % len(items)
            label.text = str(items[index])
            self.change(items[index])
        return LayoutNode.column(
            _buttons.Button(lambda: move(-1), 'Previous', theme=self.theme),
            label, _buttons.Button(lambda: move(1), 'Next', theme=self.theme),
            key=self.key, accessibility_role="spinbutton")


class Dial(NumberPicker):
    def build(self):
        from math import atan2, cos, pi, sin
        controls = super().build()
        if self.minimum == self.maximum:
            raise ValueError("Dial requires a nonzero range")
        def paint(renderer, node):
            b = node.bounds
            angle = 2*pi*(self.value-self.minimum)/(self.maximum-self.minimum)
            renderer.draw_circle(b.x+48, b.y+48, 42, self.theme.surface_container)
            renderer.draw_circle(b.x+48+32*sin(angle), b.y+48-32*cos(angle), 6, self.theme.primary)
        def pick(event):
            b = face.bounds
            fraction = (atan2(event.pointer.x-b.x-48, b.y+48-event.pointer.y) % (2*pi))/(2*pi)
            self.change(min(self.maximum, self.minimum+round(fraction*(self.maximum-self.minimum)/self.step)*self.step))
            controls.children[1].text = controls.accessibility_value = self.format_value()
        face = LayoutNode.box(width=96, height=96, paint_callback=paint, on_click=pick)
        return LayoutNode.column(face, controls)


class CalendarDay(_Picker):
    def build(self):
        day = getattr(self, "value", getattr(self, "title", date.today()))
        node = (_buttons.Button if getattr(self, 'selected', False) else _buttons.TextButton)(
            lambda: self.change(day),
            str(day.day if isinstance(day, date) else day),
            enabled=not (getattr(self, 'disabled', False)),
            theme=self.theme,
        )
        node.accessibility_label = str(day)
        return node


class CalendarHeader(_Picker):
    def build(self):
        self.value = getattr(self, "value", date.today()).replace(day=1)
        label = Text(self.value.strftime("%B %Y"), theme=self.theme).build()
        def move(delta):
            year, month = divmod(self.value.year*12+self.value.month-1+delta, 12)
            if 1 <= year <= 9999:
                self.change(date(year, month+1, 1))
                label.text = self.value.strftime("%B %Y")
        return _row(_buttons.Button(lambda: move(-1), 'Previous', theme=self.theme),
                    label, _buttons.Button(lambda: move(1), 'Next', theme=self.theme))


class DateRangeField(_Picker):
    picker = DatePicker

    def build(self):
        start, end = getattr(self, "value", (None, None))
        if start and end and start > end:
            raise ValueError("Start must precede end")
        def update(i, day):
            days[i] = day
            if all(days) and days[0] > days[1]:
                days[1-i] = day
            self.change(tuple(days))
            root.children[:] = fields()
        days = [start, end]
        def fields():
            return [self.picker(value=day, theme=self.theme,
                                on_change=lambda value, index=i: update(index, value),
                                min_date=getattr(self, "min_date", None),
                                max_date=getattr(self, "max_date", None)).build()
                    for i, day in enumerate(days)]
        root = _row(*fields(), spacing=self.theme.space_2, key=self.key)
        return root


@dataclass
class DateRangePicker(DateRangeField):
    value: tuple[date | None, date | None] = (None, None)
    _: KW_ONLY
    on_change: Callable[[tuple[date | None, date | None]], None] | None = None
    min_date: date | None = None
    max_date: date | None = None

    picker = Calendar


class DatePickerDialog(_Picker):
    def build(self):
        from .overlays import Dialog
        calendar = Calendar(value=getattr(self, "value", None), theme=self.theme)
        return Dialog(title=getattr(self, "title", "Choose date"), content=calendar,
                      on_confirm=lambda e=None: self.change(calendar.value),
                      on_cancel=getattr(self, "on_cancel", None), theme=self.theme, key=self.key).build()


class TimeInput(_Picker):
    def build(self):
        from .text_input import TextField
        def submit(text):
            try:
                value = datetime.strptime(text, "%H:%M").time()
            except ValueError:
                root.accessibility_invalid = True
                error.text = "Enter a valid time (HH:MM)"
                return
            root.accessibility_invalid = False
            error.text = ""
            self.change(value.strftime("%H:%M"))
        error = Text("", color=self.theme.danger, theme=self.theme).build()
        root = LayoutNode.column(TextField(value=getattr(self, "value", ""), label="Time (HH:MM)",
                                           on_submit=submit, theme=self.theme).build(), error, key=self.key)
        return root

__all__=["Calendar","CalendarDay","CalendarHeader","ColorPicker","Countdown","DatePicker","DatePickerDialog","DateRangeField","DateRangePicker","Dial","FilePicker","MonthPicker","NumberPicker","TimeInput","TimePicker","Timer","WeekPicker","WheelPicker","YearPicker"]
