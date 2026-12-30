"""Gesture and touch affordance components."""
from __future__ import annotations

from . import button as _buttons
from ._component_base import LayoutDimension
from dataclasses import dataclass, field
from math import isfinite
from typing import Any, Callable, Sequence

from layout import Alignment, Constraints, CustomLayout, LayoutNode, Rect
from ._base import WidgetComponent, _interactive
from ._keys import _ACTIVATE_KEYS, _KEY_DELETE, _KEY_DOWN, _KEY_LEFT, _KEY_RIGHT, _KEY_UP
from .display import Text, _as_node


def _positive(value):
    if type(value) not in (int, float) or not isfinite(value) or value <= 0:
        raise ValueError("gesture distance must be finite and positive")
    return value


def _content(child):
    node = _as_node(child)
    if node is None:
        raise ValueError("gesture content is required")
    return node


def _axis(axis):
    if axis not in ("horizontal", "vertical", "both"):
        raise ValueError("axis must be horizontal, vertical or both")

    def accepts(dx, dy):
        if axis == "both":
            return True
        return abs(dx) > abs(dy) if axis == "horizontal" else abs(dy) > abs(dx)

    return accepts


def _sliding_content(widget, child, *, trailing=None, action_width=0, clip=True):
    offset = [0.0, 0.0]

    def measure(children, constraints, measure_child):
        size = measure_child(children[0], constraints.loosen())
        if len(children) > 1:
            measure_child(children[1], Constraints(max_width=action_width, max_height=size.height))
        return size

    def place(children, bounds):
        x, y = bounds.x + offset[0], bounds.y + offset[1]
        result = [Rect(x, y, bounds.width, bounds.height)]
        if len(children) > 1:
            result.append(Rect(x + bounds.width, y, action_width, bounds.height))
        return result

    children = [_content(child)]
    if trailing is not None:
        children.append(_content(trailing))
    node = LayoutNode("custom", children, custom_layout=CustomLayout(measure, place),
                      key=widget.key, clip_children=clip, accessibility_role="group")
    node.focus_ring_color = widget.theme.focus
    return node, offset


@dataclass
class Draggable(WidgetComponent):
    child: Any
    axis: str = "both"
    on_drag: Callable[[float, float], None] | None = None
    on_drop: Callable[[float, float], None] | None = None

    def build(self):
        node, offset = _sliding_content(self, self.child, clip=False)
        node.drag_handler = _axis(self.axis)
        committed = [0.0, 0.0]

        def drag(phase, dx, dy):
            if phase == "cancel":
                offset[:] = committed
                return
            offset[0] = committed[0] + (0 if self.axis == "vertical" else dx)
            offset[1] = committed[1] + (0 if self.axis == "horizontal" else dy)
            if phase == "end":
                committed[:] = offset
                if self.on_drop:
                    self.on_drop(*offset)
            elif self.on_drag:
                self.on_drag(*offset)

        node.on_drag = drag
        return node


@dataclass
class SwipeToDismiss(WidgetComponent):
    child: Any
    on_dismiss: Callable[[], None]
    threshold: float = 80

    def build(self):
        _positive(self.threshold)
        if not callable(self.on_dismiss):
            raise TypeError("on_dismiss must be callable")
        node, offset = _sliding_content(self, self.child)
        node.drag_handler = _axis("horizontal")
        node.accessibility_hint = "Swipe horizontally or press Delete to dismiss"

        def drag(phase, dx, dy):
            offset[0] = dx if phase == "move" else 0
            if phase == "end" and abs(dx) >= self.threshold:
                self.on_dismiss()

        def key(event):
            if event.key.keycode != _KEY_DELETE or event.key.repeat:
                return False
            self.on_dismiss()
            return True

        node.on_drag = drag
        node.on_key_down = key
        return node


@dataclass
class SwipeToReveal(WidgetComponent):
    child: Any
    action: Any
    action_width: float = 88
    expanded: bool = False
    on_change: Callable[[bool], None] | None = None

    def build(self):
        width = _positive(self.action_width)
        action = _content(self.action)
        node, offset = _sliding_content(self, self.child, trailing=action, action_width=width)
        node.drag_handler = _axis("horizontal")
        node.accessibility_hint = "Left to reveal actions, Right to close"

        def show(expanded):
            changed = expanded != self.expanded
            self.expanded = node.accessibility_expanded = expanded
            offset[0] = -width if expanded else 0
            node.children[1:] = [action] if expanded else []
            if changed and self.on_change:
                self.on_change(expanded)

        def drag(phase, dx, dy):
            if phase == "move":
                node.children[1:] = [action]
                offset[0] = max(-width, min(0, dx - (width if self.expanded else 0)))
            elif phase == "cancel":
                show(self.expanded)
            else:
                show(dx <= (width / 2 if self.expanded else -width / 2))

        def key(event):
            code = event.key.keycode
            if code not in (_KEY_LEFT, _KEY_RIGHT):
                return False
            show(code == _KEY_LEFT)
            return True

        show(self.expanded)
        node.on_drag = drag
        node.on_key_down = key
        return node


@dataclass
class PullToRefresh(WidgetComponent):
    child: Any
    on_refresh: Callable[[], None]
    threshold: float = 64
    refreshing: bool = False

    def build(self):
        distance = _positive(self.threshold)
        if not callable(self.on_refresh):
            raise TypeError("on_refresh must be callable")
        content = _content(self.child)
        node, offset = _sliding_content(self, content)
        indicator = Text("Refreshing…" if self.refreshing else "Pull to refresh",
                         role="label", theme=self.theme).build()
        root = LayoutNode.stack(indicator, node, key=self.key, clip_children=True,
                                accessibility_role="group", accessibility_label="Refresh")
        node.key = None
        indicator.accessibility_hidden = not self.refreshing
        indicator.opacity = 1 if self.refreshing else 0
        offset[1] = 32 if self.refreshing else 0
        root.drag_handler = lambda dx, dy: (
            not self.refreshing and dy > abs(dx) and content.scroll_y <= 0
        )

        def drag(phase, dx, dy):
            moving = phase == "move"
            offset[1] = min(distance, max(0, dy)) if moving else 0
            indicator.opacity = min(1, offset[1] / 32)
            indicator.accessibility_hidden = not moving
            indicator.text = "Release to refresh" if dy >= distance else "Pull to refresh"
            if phase == "end" and dy >= distance and not self.refreshing:
                self.on_refresh()

        def key(event):
            if event.key.keycode not in _ACTIVATE_KEYS or self.refreshing or event.key.repeat:
                return False
            self.on_refresh()
            return True

        root.on_key_down = key
        root.on_drag = drag
        return root


@dataclass
class ScrollContainer(WidgetComponent):
    child: Any
    axis: str = "vertical"
    width = LayoutDimension(None)
    height = LayoutDimension(None)

    def build(self):
        return LayoutNode.scroll(_content(self.child), scroll_axis=self.axis,
                                 width=self.width, height=self.height, key=self.key)


@dataclass
class SwipeablePager(WidgetComponent):
    pages: Sequence[Any]
    index: int = 0
    axis: str = "horizontal"
    threshold: float = 48
    on_change: Callable[[int], None] | None = None

    def build(self):
        if type(self.index) is not int or not 0 <= self.index < len(self.pages):
            raise ValueError("index must identify a page")
        if self.axis not in ("horizontal", "vertical"):
            raise ValueError("pager axis must be horizontal or vertical")
        distance = _positive(self.threshold)
        horizontal = self.axis == "horizontal"
        node, offset = _sliding_content(self, self.pages[self.index])
        node.drag_handler = _axis(self.axis)
        node.accessibility_label = "Pages"
        node.accessibility_value = f"{self.index + 1} of {len(self.pages)}"

        def step(delta):
            index = self.index + delta
            if not 0 <= index < len(self.pages):
                return False
            node.children[0] = _content(self.pages[index])
            self.index = index
            node.accessibility_value = f"{index + 1} of {len(self.pages)}"
            if self.on_change:
                self.on_change(index)
            return True

        def drag(phase, dx, dy):
            amount = dx if horizontal else dy
            offset[0 if horizontal else 1] = amount if phase == "move" else 0
            if phase == "end" and abs(amount) >= distance:
                step(1 if amount < 0 else -1)

        def key(event):
            previous, following = (_KEY_LEFT, _KEY_RIGHT) if horizontal else (_KEY_UP, _KEY_DOWN)
            code = event.key.keycode
            return step(-1 if code == previous else 1) if code in (previous, following) else False

        node.on_drag = drag
        node.on_key_down = key
        return node


@dataclass
class HorizontalPager(SwipeablePager):
    axis: str = field(default="horizontal", init=False)


@dataclass
class VerticalPager(SwipeablePager):
    axis: str = field(default="vertical", init=False)


@dataclass
class DragHandle(WidgetComponent):
    on_move: Callable[[int], None]
    step: float = 48
    label: str = "Move item"

    def build(self):
        step = _positive(self.step)
        t = self.theme
        grip = LayoutNode.column(
            *(LayoutNode.box(width=16, height=2, radius=1, background=t.muted) for _ in range(3)),
            spacing=3,
        )
        node = LayoutNode.box(grip, width=44, height=44, align=Alignment.CENTER,
                              key=self.key, accessibility_role="button", accessibility_label=self.label,
                              accessibility_hint="Drag vertically or press Up or Down", focus_ring_color=t.focus)
        node.drag_handler = _axis("vertical")

        def drag(phase, dx, dy):
            node.background = t.primary_soft if phase == "move" else None
            steps = int(abs(dy) / step + 0.5)
            if phase == "end" and steps:
                self.on_move(steps if dy > 0 else -steps)

        def key(event):
            code = event.key.keycode
            if code not in (_KEY_UP, _KEY_DOWN):
                return False
            self.on_move(-1 if code == _KEY_UP else 1)
            return True

        node.on_drag = drag
        node.on_key_down = key
        return node


@dataclass
class Reorderable(WidgetComponent):
    items: Sequence[Any]
    on_move: Callable[[int, int], None] | None = None
    row_height: float = 48

    def build(self):
        height = _positive(self.row_height)
        root = LayoutNode.column(key=self.key, accessibility_role="list")

        def move(row, delta):
            source = next(i for i, candidate in enumerate(root.children) if candidate is row)
            destination = max(0, min(len(root.children) - 1, source + delta))
            if source != destination:
                root.children.insert(destination, root.children.pop(source))
                if self.on_move:
                    self.on_move(source, destination)

        for item in self.items:
            content = LayoutNode.box(_content(item), weight=1)
            row = LayoutNode.row(content, height=height, cross_align=Alignment.CENTER,
                                 accessibility_role="listitem")
            handle = DragHandle(lambda delta, row=row: move(row, delta), step=height,
                                label=f"Move {item}" if isinstance(item, str) else "Move item",
                                theme=self.theme).build()
            row.children.append(handle)
            root.children.append(row)
        return root


@dataclass
class Zoomable(WidgetComponent):
    """Resize and pan responsive content within a clipped viewport."""

    child: Any
    zoom: float = 1
    max_zoom: float = 4
    on_change: Callable[[float], None] | None = None

    def build(self):
        if not 1 <= _positive(self.zoom) <= _positive(self.max_zoom):
            raise ValueError("zoom must be between 1 and max_zoom")
        pan = [0.0, 0.0]
        preview = [0.0, 0.0]

        def measure(children, constraints, measure_child):
            return measure_child(children[0], constraints.loosen())

        def place(children, bounds):
            extra_x = bounds.width * (self.zoom - 1)
            extra_y = bounds.height * (self.zoom - 1)
            x = bounds.x - min(extra_x, max(0, extra_x / 2 - preview[0]))
            y = bounds.y - min(extra_y, max(0, extra_y / 2 - preview[1]))
            return (Rect(x, y, bounds.width * self.zoom, bounds.height * self.zoom),)

        node = LayoutNode("custom", [_content(self.child)], key=self.key, clip_children=True,
                          custom_layout=CustomLayout(measure, place), accessibility_role="group",
                          accessibility_label="Zoom", accessibility_value=f"{self.zoom:.0%}",
                          accessibility_hint="Use +, - or 0 to reset", focus_ring_color=self.theme.focus)
        node._native_zoom = (float(self.zoom), preview[0], preview[1])

        def change(value):
            value = max(1, min(value, self.max_zoom))
            if self.zoom != value:
                self.zoom = value
                pan[:] = preview[:] = [0.0, 0.0]
                node._native_zoom = (float(self.zoom), preview[0], preview[1])
                node.accessibility_value = f"{value:.0%}"
                if self.on_change:
                    self.on_change(value)

        def key(event):
            code = event.key.keycode
            if code in (ord("+"), ord("=")):
                change(self.zoom * 1.25)
            elif code == ord("-"):
                change(self.zoom / 1.25)
            elif code == ord("0"):
                change(1)
            else:
                return False
            return True

        def drag(phase, dx, dy):
            for i, (distance, extent) in enumerate(((dx, node.bounds.width), (dy, node.bounds.height))):
                limit = extent * (self.zoom - 1) / 2
                preview[i] = max(-limit, min(limit, pan[i] + distance))
            if phase == "end":
                pan[:] = preview
            node._native_zoom = (float(self.zoom), preview[0], preview[1])

        node.on_key_down = key
        node.on_double_click = lambda _: change(2 if self.zoom == 1 else 1)
        node.drag_handler = lambda dx, dy: self.zoom > 1
        node.on_drag = drag
        return node


@dataclass
class Dismissible(WidgetComponent):
    child: Any
    on_dismiss: Callable[[], None]
    label: str = "Dismiss"

    def build(self):
        close = _buttons.IconButton(
            lambda: self.on_dismiss(),
            'x',
            content_description=self.label,
            theme=self.theme,
        )
        return LayoutNode.row(LayoutNode.box(_content(self.child), weight=1), close,
                              cross_align=Alignment.CENTER, key=self.key)


@dataclass
class TouchTarget(WidgetComponent):
    child: Any
    on_click: Callable
    label: str
    size: float = 44

    def build(self):
        size = _positive(self.size)
        node = LayoutNode.box(_content(self.child), min_width=size, min_height=size,
                              align=Alignment.CENTER, key=self.key, accessibility_label=self.label)
        return _interactive(node, self.theme, on_click=self.on_click)


def _observe(node, name, callback, value):
    previous = getattr(node, name)

    def notify(event):
        if previous:
            previous(event)
        callback(value)

    setattr(node, name, notify)


@dataclass
class Hoverable(WidgetComponent):
    child: Any
    on_change: Callable[[bool], None]

    def build(self):
        node = _content(self.child)
        node.key = self.key or node.key
        _observe(node, "on_pointer_enter", self.on_change, True)
        _observe(node, "on_pointer_leave", self.on_change, False)
        return node


@dataclass
class Focusable(WidgetComponent):
    child: Any
    on_change: Callable[[bool], None]

    def build(self):
        node = _content(self.child)
        node.key = self.key or node.key
        node.focus_ring_color = self.theme.focus
        if not node.on_key_down and not node.on_click:
            node.on_key_down = lambda event: False
        _observe(node, "on_focus", self.on_change, True)
        _observe(node, "on_blur", self.on_change, False)
        return node

__all__ = ["Dismissible", "DragHandle", "Draggable", "Focusable", "HorizontalPager", "Hoverable", "PullToRefresh", "Reorderable", "ScrollContainer", "SwipeToDismiss", "SwipeToReveal", "SwipeablePager", "TouchTarget", "VerticalPager", "Zoomable"]
