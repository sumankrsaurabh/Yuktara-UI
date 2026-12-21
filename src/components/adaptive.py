"""Adaptive and responsive components backed by layout-engine variants."""
from __future__ import annotations

from collections.abc import Mapping

from layout import Alignment, Insets, LayoutNode
from ._catalog import CatalogComponent
from .display import Text, _as_node


_WIDTH_CLASSES = {"compact": 0.0, "medium": 600.0, "expanded": 840.0}


def _number(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a finite non-negative number")
    number = float(value)
    if not 0 <= number < float("inf"):
        raise ValueError(f"{name} must be a finite non-negative number")
    return number


def _responsive_entries(component):
    values = getattr(component, "variants", None)
    if values is None:
        values = []
        for name, default in _WIDTH_CLASSES.items():
            content = getattr(component, name, None)
            if content is not None:
                values.append((getattr(component, f"{name}_min_width", default), content))
    elif isinstance(values, Mapping):
        entries = []
        for threshold, content in values.items():
            if isinstance(threshold, str):
                if threshold not in _WIDTH_CLASSES:
                    raise ValueError(f"unknown responsive width class: {threshold!r}")
                threshold = getattr(component, f"{threshold}_min_width", _WIDTH_CLASSES[threshold])
            entries.append((threshold, content))
        values = entries
    entries = []
    for entry in values:
        if isinstance(entry, ResponsiveVariant):
            threshold = entry.minimum_width
            content = entry.content
        else:
            try:
                threshold, content = entry
            except (TypeError, ValueError):
                threshold = getattr(entry, "responsive_min_width", None)
                content = entry
                if threshold is None:
                    raise TypeError("responsive variants must be (minimum_width, content) pairs") from None
        entries.append((_number(threshold, "minimum_width"), _as_node(content)))
    entries.sort(key=lambda pair: pair[0])
    if not entries:
        raise ValueError("Responsive requires at least one variant")
    if entries[0][0] != 0:
        raise ValueError("Responsive variants must include a 0-width fallback")
    if any(entries[index][0] == entries[index - 1][0] for index in range(1, len(entries))):
        raise ValueError("Responsive variant thresholds must be unique")
    return tuple(entries)


def _adaptive_entries(component):
    values = getattr(component, "variants", None)
    if values is None:
        values = []
        for name, min_width in _WIDTH_CLASSES.items():
            content = getattr(component, name, None)
            if content is not None:
                values.append((
                    getattr(component, f"{name}_min_width", min_width),
                    getattr(component, f"{name}_min_height", 0), content,
                ))
    entries = []
    for entry in values:
        if isinstance(entry, AdaptiveVariant):
            min_width, min_height, content = entry.minimum_width, entry.minimum_height, entry.content
        else:
            try:
                min_width, min_height, content = entry
            except (TypeError, ValueError):
                min_width = getattr(entry, "adaptive_min_width", None)
                min_height = getattr(entry, "adaptive_min_height", None)
                content = entry
                if min_width is None or min_height is None:
                    raise TypeError(
                        "adaptive variants must be (minimum_width, minimum_height, content) triples"
                    ) from None
        entries.append((
            _number(min_width, "minimum_width"),
            _number(min_height, "minimum_height"),
            _as_node(content),
        ))
    entries.sort(key=lambda item: (item[0] + item[1], item[0], item[1]))
    if not entries:
        raise ValueError("AdaptiveLayout requires at least one variant")
    if not any(width == 0 and height == 0 for width, height, _node in entries):
        raise ValueError("AdaptiveLayout variants must include a 0x0 fallback")
    if len({(width, height) for width, height, _node in entries}) != len(entries):
        raise ValueError("AdaptiveLayout variant thresholds must be unique")
    return tuple(entries)


class Responsive(CatalogComponent):
    """Select content by available width using retained responsive variants.

    Supply ``variants={minimum_width: content}`` or compact/medium/expanded
    content slots. A zero-width fallback is required.
    """

    role = "surface"

    def build(self):
        node = LayoutNode("responsive", responsive_variants=_responsive_entries(self), key=self.key)
        node.accessibility_role = "group"
        node.accessibility_label = str(getattr(self, "title", "Responsive content"))
        return self.apply_modifier(node)


class ResponsiveVariant(CatalogComponent):
    """Variant descriptor used by ``Responsive``; not a standalone wrapper."""

    role = "utility"

    @property
    def minimum_width(self):
        return _number(self.__dict__.get("min_width", self.__dict__.get("minimum_width", 0)), "min_width")

    @property
    def content(self):
        value = self.__dict__.get("content")
        return value if value is not None else getattr(self, "child", None)

    def build(self):
        node = _as_node(self.content)
        if node is None:
            raise ValueError("ResponsiveVariant requires content or child")
        node.responsive_min_width = self.minimum_width
        return self.apply_modifier(node)


class AdaptiveVariant(CatalogComponent):
    """Width-and-height variant descriptor used by ``AdaptiveLayout``."""

    role = "utility"

    @property
    def minimum_width(self):
        return _number(self.__dict__.get("min_width", self.__dict__.get("minimum_width", 0)), "min_width")

    @property
    def minimum_height(self):
        return _number(self.__dict__.get("min_height", self.__dict__.get("minimum_height", 0)), "min_height")

    @property
    def content(self):
        value = self.__dict__.get("content")
        return value if value is not None else getattr(self, "child", None)

    def build(self):
        node = _as_node(self.content)
        if node is None:
            raise ValueError("AdaptiveVariant requires content or child")
        node.adaptive_min_width = self.minimum_width
        node.adaptive_min_height = self.minimum_height
        return self.apply_modifier(node)


class AdaptiveLayout(CatalogComponent):
    """Select a width/height layout variant through the adaptive layout node."""

    role = "surface"

    def build(self):
        node = LayoutNode("adaptive", adaptive_variants=_adaptive_entries(self), key=self.key)
        node.accessibility_role = "group"
        node.accessibility_label = str(getattr(self, "title", "Adaptive content"))
        return self.apply_modifier(node)


class ResponsiveGrid(CatalogComponent):
    """Grid using minimum cell width to adapt column count to its viewport."""

    role = "row"

    def build(self):
        from .containers import Grid

        children = getattr(self, "children", None)
        if children is None:
            children = getattr(self, "items", ())
        grid = Grid(
            children=tuple(children or ()),
            columns=getattr(self, "columns", 2),
            min_column_width=getattr(self, "min_column_width", 220),
            gap=getattr(self, "gap", self.theme.space_2),
            theme=self.theme, key=self.key,
        ).build()
        grid.accessibility_role = "grid"
        grid.accessibility_label = str(getattr(self, "title", "Responsive grid"))
        return self.apply_modifier(grid)


class ResponsiveContainer(CatalogComponent):
    """Centered content container capped by the current theme's width rules."""

    role = "surface"

    def build(self):
        child = getattr(self, "content", None)
        if child is None:
            child = getattr(self, "child", None)
        if child is None:
            child = getattr(self, "children", ())
        node = LayoutNode.box(
            _as_node(child), width=getattr(self, "width", "100%"),
            max_width=getattr(self, "max_width", None) or self.theme.rules.max_content_width_lg,
            padding=getattr(self, "padding", Insets()),
            cross_align=Alignment.CENTER, key=self.key,
            accessibility_role="group",
            accessibility_label=str(getattr(self, "title", "Responsive container")),
        )
        return self.apply_modifier(node)


class AdaptiveNavigation(CatalogComponent):
    """Switch between a compact bottom bar and expanded navigation rail."""

    role = "navigation"

    def build(self):
        from .navigation import NavigationBar, NavigationRail

        items = getattr(self, "items", ())
        selected = getattr(self, "selected", 0)
        callback = getattr(self, "on_select", None)
        content = _as_node(getattr(self, "content", None) or getattr(self, "child", None))
        compact = LayoutNode.column(
            content if content is not None else LayoutNode.box(),
            NavigationBar(items=items, selected=selected, on_select=callback,
                          theme=self.theme).build(),
            key=self.key, accessibility_role="application",
        )
        expanded = LayoutNode.row(
            NavigationRail(items=items, selected=selected, on_select=callback,
                           theme=self.theme).build(),
            content if content is not None else LayoutNode.box(),
            key=self.key, accessibility_role="application",
        )
        node = LayoutNode(
            "responsive", responsive_variants=((0, compact), (840, expanded)),
            key=self.key, accessibility_role="application",
            accessibility_label=str(getattr(self, "title", "Adaptive navigation")),
        )
        return self.apply_modifier(node)


class WindowInsets(CatalogComponent):
    """Apply explicitly supplied insets; no platform insets are queried."""

    role = "utility"

    def build(self):
        child = getattr(self, "content", None)
        if child is None:
            child = getattr(self, "child", None)
        raw = getattr(self, "insets", Insets())
        if isinstance(raw, Insets):
            insets = raw
        elif isinstance(raw, Mapping):
            insets = Insets(
                top=float(raw.get("top", 0)), right=float(raw.get("right", 0)),
                bottom=float(raw.get("bottom", 0)), left=float(raw.get("left", 0)),
            )
        elif isinstance(raw, (int, float)) and not isinstance(raw, bool):
            insets = Insets.all(float(raw))
        else:
            raise TypeError("insets must be Insets, a mapping, or a number")
        node = LayoutNode.box(_as_node(child), padding=insets, key=self.key,
                              accessibility_role="group",
                              accessibility_label=str(getattr(self, "title", "Inset content")))
        return self.apply_modifier(node)


class SafeArea(WindowInsets):
    """Apply caller-provided safe insets (defaults to zero on desktop)."""

    def build(self):
        if not hasattr(self, "insets"):
            self.insets = Insets()
        node = super().build()
        node.accessibility_label = str(getattr(self, "title", "Safe area"))
        return node


__all__ = [
    "AdaptiveLayout", "AdaptiveNavigation", "AdaptiveVariant", "Responsive",
    "ResponsiveContainer", "ResponsiveGrid", "ResponsiveVariant", "SafeArea",
    "WindowInsets",
]
