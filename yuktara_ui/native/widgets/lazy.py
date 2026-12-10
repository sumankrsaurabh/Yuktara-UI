"""Subcomposition and virtualized list containers."""
from __future__ import annotations

from contextvars import Context, copy_context
from dataclasses import dataclass, field
from math import isfinite, inf
from typing import Callable

from ..composition_local import LocalRules, LocalTheme
from ..layout import Alignment, Constraints, LayoutNode
from ..modifier import Modifier
from ..theme import NativeTheme


def _layout_node(value: object) -> LayoutNode:
    if isinstance(value, LayoutNode):
        return value
    build = getattr(value, "build", None)
    if callable(build):
        result = build()
        if isinstance(result, LayoutNode):
            return result
        raise TypeError(
            f"{type(value).__name__}.build() must return a LayoutNode, got {type(result).__name__}"
        )
    raise TypeError(f"Expected a LayoutNode or widget, got {type(value).__name__}")


def _finite_nonnegative(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite non-negative number")
    result = float(value)
    if not isfinite(result) or result < 0.0:
        raise ValueError(f"{name} must be a finite non-negative number")
    return result


@dataclass
class LazyColumn:
    """Viewport-virtualized vertical list that composes only visible items."""

    count: int
    item_content: Callable[[int], object]
    item_height: float = 48.0
    height: float = 400.0
    spacing: float | None = None
    overscan: int = 2
    modifier: Modifier = field(default_factory=Modifier)
    theme: NativeTheme | None = None

    def __post_init__(self) -> None:
        if isinstance(self.count, bool) or not isinstance(self.count, int) or self.count < 0:
            raise ValueError("LazyColumn count must be a non-negative integer")
        if not callable(self.item_content):
            raise TypeError("LazyColumn item_content must be callable")
        self.item_height = _finite_nonnegative(self.item_height, "item_height")
        self.height = _finite_nonnegative(self.height, "height")
        if self.item_height == 0.0 or self.height == 0.0:
            raise ValueError("LazyColumn item_height and height must be positive")
        if self.spacing is not None:
            self.spacing = _finite_nonnegative(self.spacing, "spacing")
        if isinstance(self.overscan, bool) or not isinstance(self.overscan, int) or self.overscan < 0:
            raise ValueError("LazyColumn overscan must be a non-negative integer")
        if not isinstance(self.modifier, Modifier):
            raise TypeError("LazyColumn modifier must be a Modifier")
        if self.theme is not None and not isinstance(self.theme, NativeTheme):
            raise TypeError("LazyColumn theme must be a NativeTheme or None")
        self.scroll_offset: float = 0.0
        self._viewport: LayoutNode | None = None
        self._composition_context: Context | None = None

    def _spacing(self) -> float:
        if self.spacing is not None:
            return self.spacing
        resolve = lambda: LocalRules.current.space(1)
        if self._composition_context is None:
            return resolve()
        return self._composition_context.copy().run(resolve)

    def _visible_range(self) -> tuple[int, int]:
        if self.count == 0:
            return (0, 0)
        stride = self.item_height + self._spacing()
        first = max(0, int(self.scroll_offset // stride) - self.overscan)
        visible_count = int(self.height // stride) + 1 + self.overscan * 2
        return first, min(self.count, first + visible_count)

    def _compose_window(self) -> list[LayoutNode]:
        gap = self._spacing()
        stride = self.item_height + gap
        first, last = self._visible_range()

        children: list[LayoutNode] = []
        # Account for the column's inter-child gap at both virtual boundaries.
        top_spacer = max(0.0, first * stride - gap)
        if top_spacer > 0:
            children.append(LayoutNode.box(height=top_spacer))

        for index in range(first, last):
            node = _layout_node(self.item_content(index))
            node.height = self.item_height
            children.append(node)

        bottom_spacer = max(0.0, (self.count - last) * stride - gap)
        if bottom_spacer > 0:
            children.append(LayoutNode.box(height=bottom_spacer))
        return children

    def _compose_in_captured_context(self) -> list[LayoutNode]:
        if self._composition_context is None:
            return self._compose_window()
        return self._composition_context.copy().run(self._compose_window)

    def scroll_to(self, offset_y: float) -> None:
        offset = _finite_nonnegative(offset_y, "offset_y")
        gap = self._spacing()
        content_height = self.count * self.item_height + max(0, self.count - 1) * gap
        max_scroll = max(0.0, content_height - self.height)
        self.scroll_offset = min(max_scroll, offset)
        if self._viewport is not None:
            self._viewport.children = self._compose_in_captured_context()
            self._viewport.text_scroll_y = self.scroll_offset

    def build(self) -> LayoutNode:
        theme = self.theme or LocalTheme.current
        self._composition_context = copy_context()
        column_node = LayoutNode.column(
            *self._compose_in_captured_context(),
            spacing=self._spacing(),
            height=self.height,
            text_clip=True,
            cross_align=Alignment.STRETCH,
            accessibility_role="list",
            accessibility_label="Lazy list",
        )
        self._viewport = column_node
        return self.modifier.apply(column_node, theme)


@dataclass
class LazyRow:
    """Horizontal counterpart to LazyColumn with fixed-width item virtualization."""

    count: int
    item_content: Callable[[int], object]
    item_width: float = 120.0
    width: float = 400.0
    height: float = 120.0
    spacing: float | None = None
    overscan: int = 2
    modifier: Modifier = field(default_factory=Modifier)
    theme: NativeTheme | None = None

    def __post_init__(self) -> None:
        if isinstance(self.count, bool) or not isinstance(self.count, int) or self.count < 0:
            raise ValueError("LazyRow count must be a non-negative integer")
        if not callable(self.item_content):
            raise TypeError("LazyRow item_content must be callable")
        self.item_width = _finite_nonnegative(self.item_width, "item_width")
        self.width = _finite_nonnegative(self.width, "width")
        self.height = _finite_nonnegative(self.height, "height")
        if min(self.item_width, self.width, self.height) <= 0:
            raise ValueError("LazyRow item_width, width and height must be positive")
        if self.spacing is not None:
            self.spacing = _finite_nonnegative(self.spacing, "spacing")
        if isinstance(self.overscan, bool) or not isinstance(self.overscan, int) or self.overscan < 0:
            raise ValueError("LazyRow overscan must be a non-negative integer")
        if not isinstance(self.modifier, Modifier):
            raise TypeError("LazyRow modifier must be a Modifier")
        if self.theme is not None and not isinstance(self.theme, NativeTheme):
            raise TypeError("LazyRow theme must be a NativeTheme or None")
        self.scroll_offset = 0.0
        self._viewport: LayoutNode | None = None
        self._composition_context: Context | None = None

    def _spacing(self) -> float:
        if self.spacing is not None:
            return self.spacing
        resolve = lambda: LocalRules.current.space(1)
        if self._composition_context is None:
            return resolve()
        return self._composition_context.copy().run(resolve)

    def _visible_range(self) -> tuple[int, int]:
        if self.count == 0:
            return (0, 0)
        stride = self.item_width + self._spacing()
        first = max(0, int(self.scroll_offset // stride) - self.overscan)
        visible = int(self.width // stride) + 1 + self.overscan * 2
        return first, min(self.count, first + visible)

    def _content_extent(self) -> float:
        return max(0.0, self.count * self.item_width + max(0, self.count - 1) * self._spacing())

    def _compose_window(self) -> list[LayoutNode]:
        first, last = self._visible_range()
        children = []
        stride = self.item_width + self._spacing()
        if first:
            children.append(LayoutNode.box(width=first * stride - self._spacing()))
        for index in range(first, last):
            item = _layout_node(self.item_content(index))
            item.width = self.item_width
            children.append(item)
        if last < self.count:
            children.append(LayoutNode.box(
                width=(self.count - last) * stride - self._spacing()
            ))
        return children

    def scroll_to(self, offset_x: float) -> None:
        offset = _finite_nonnegative(offset_x, "offset_x")
        content_width = self._content_extent()
        self.scroll_offset = min(max(0.0, content_width - self.width), offset)
        if self._viewport is not None:
            self._viewport.children[0].children = self._compose_in_captured_context()
            self._viewport.scroll_x = self.scroll_offset

    def _compose_in_captured_context(self) -> list[LayoutNode]:
        if self._composition_context is None:
            return self._compose_window()
        return self._composition_context.copy().run(self._compose_window)

    def build(self) -> LayoutNode:
        theme = self.theme or LocalTheme.current
        self._composition_context = copy_context()
        row_node = LayoutNode.row(
            *self._compose_in_captured_context(),
            spacing=self._spacing(), width=self._content_extent(),
            height=self.height, cross_align=Alignment.STRETCH,
        )
        viewport = LayoutNode.scroll(
            row_node, width=self.width, height=self.height, scroll_axis="horizontal",
            accessibility_role="list", accessibility_label="Lazy horizontal list",
        )
        self._viewport = viewport
        return self.modifier.apply(viewport, theme)


@dataclass
class BoxWithConstraints:
    """A box whose child is (re)composed with its current maximum constraints."""

    content: Callable[[Constraints], object]
    width: float | None = None
    height: float | None = None
    modifier: Modifier = field(default_factory=Modifier)
    theme: NativeTheme | None = None
    key: str | None = None

    def __post_init__(self) -> None:
        if not callable(self.content):
            raise TypeError("BoxWithConstraints content must be callable")
        if self.width is not None:
            self.width = _finite_nonnegative(self.width, "width")
        if self.height is not None:
            self.height = _finite_nonnegative(self.height, "height")
        if not isinstance(self.modifier, Modifier):
            raise TypeError("BoxWithConstraints modifier must be a Modifier")
        if self.theme is not None and not isinstance(self.theme, NativeTheme):
            raise TypeError("BoxWithConstraints theme must be a NativeTheme or None")
        if self.key is not None and not isinstance(self.key, str):
            raise TypeError("BoxWithConstraints key must be a string or None")
        self.constraints = Constraints(
            max_width=inf if self.width is None else self.width,
            max_height=inf if self.height is None else self.height,
        )
        self._viewport: LayoutNode | None = None
        self._composition_context: Context | None = None

    def _compose(self, constraints: Constraints) -> LayoutNode:
        child = _layout_node(self.content(constraints))
        self.constraints = constraints
        if self._viewport is not None:
            self._viewport.children = [child]
        return child

    def _compose_in_captured_context(self, constraints: Constraints) -> LayoutNode:
        if self._composition_context is None:
            return self._compose(constraints)
        return self._composition_context.copy().run(self._compose, constraints)

    def build(self) -> LayoutNode:
        self._composition_context = copy_context()
        child = self._compose_in_captured_context(self.constraints)
        box = LayoutNode.box(child, width=self.width, height=self.height, key=self.key)

        def on_viewport_resize(width: float, height: float) -> None:
            constraints = Constraints(max_width=width, max_height=height)
            self._compose_in_captured_context(constraints)

        box.on_viewport_resize = on_viewport_resize
        self._viewport = box
        theme = self.theme or LocalTheme.current
        result = self.modifier.apply(box, theme)
        if result is not box:
            result.on_viewport_resize = on_viewport_resize
        return result