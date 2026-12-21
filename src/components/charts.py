"""Data-visualization components with vector rendering and surface framing."""
from __future__ import annotations

from dataclasses import dataclass
from math import cos, isfinite, pi, sin
from typing import Sequence

from layout import Insets, LayoutNode
from ._base import WidgetComponent, _row
from ._catalog import CatalogComponent
from .display import Text


def _clean_series(data: Sequence[float] | None) -> list[float]:
    values = []
    for item in (data or (28, 54, 42, 78, 62, 92)):
        try:
            values.append(float(item))
        except (TypeError, ValueError):
            continue
    return values or [0.0, 1.0]


def _chart_card(component: WidgetComponent, title: str, canvas: LayoutNode) -> LayoutNode:
    t = component.theme
    node = LayoutNode.column(
        Text(title, role="title-medium", weight="semibold", wrap=False, theme=t).build(),
        canvas,
        spacing=t.space_2,
        padding=Insets.all(t.space_3),
        background=t.surface,
        border_color=t.outline_variant,
        border_width=1,
        radius=t.radius_large,
        key=component.key,
        accessibility_role="image",
        accessibility_label=title,
    )
    node.shadow_elevation = 1
    return component.apply_modifier(node)


@dataclass
class BarChart(WidgetComponent):
    title: str = "Bar chart"
    data: Sequence[float] = (28, 54, 42, 78, 62, 92)
    width: float = 240
    height: float = 110

    def build(self):
        t = self.theme
        vals = _clean_series(self.data)
        peak = max(vals) or 1.0
        canvas = LayoutNode.box(width=self.width, height=self.height, accessibility_hidden=True)

        def paint(r, target):
            b = target.bounds
            for frac in (0.25, 0.5, 0.75, 1.0):
                y = b.bottom - b.height * frac
                r.draw_line(b.x, y, b.right, y, t.outline_variant, stroke_width=0.75)
            n = len(vals)
            gap = 8.0
            bw = max(8.0, (b.width - gap * (n - 1)) / max(1, n))
            for idx, v in enumerate(vals):
                h = max(4.0, (max(0.0, v) / peak) * (b.height - 6))
                x = b.x + idx * (bw + gap)
                y = b.bottom - h
                color = t.primary if idx == n - 1 else t.primary_soft
                r.draw_rect(x, y, bw, h, color, radius=min(6.0, bw / 2))

        canvas.paint_callback = paint
        return _chart_card(self, self.title, canvas)


@dataclass
class LineChart(WidgetComponent):
    title: str = "Line chart"
    data: Sequence[float] = (24, 48, 35, 76, 58, 88)
    width: float = 240
    height: float = 110
    filled: bool = False

    def build(self):
        t = self.theme
        vals = _clean_series(self.data)
        lo, hi = min(vals), max(vals)
        span = max(1e-6, hi - lo)
        canvas = LayoutNode.box(width=self.width, height=self.height, accessibility_hidden=True)

        def paint(r, target):
            b = target.bounds
            for frac in (0.25, 0.5, 0.75):
                y = b.bottom - b.height * frac
                r.draw_line(b.x, y, b.right, y, t.outline_variant, stroke_width=0.75)
            pts = []
            for idx, v in enumerate(vals):
                px = b.x + (idx / max(1, len(vals) - 1)) * b.width
                py = b.bottom - 6 - ((v - lo) / span) * max(1.0, b.height - 14)
                pts.append((px, py))
            for i in range(len(pts) - 1):
                r.draw_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], t.primary, stroke_width=2.5)
            for px, py in pts:
                r.draw_circle(px, py, 3.5, t.primary)
                r.draw_circle(px, py, 1.8, t.surface)

        canvas.paint_callback = paint
        return _chart_card(self, self.title, canvas)


@dataclass
class AreaChart(LineChart):
    title: str = "Area chart"
    filled: bool = True


@dataclass
class Sparkline(WidgetComponent):
    data: Sequence[float] = (18, 32, 26, 48, 40, 64)
    width: float = 120
    height: float = 36
    color: int | None = None
    title: str | None = None

    def build(self):
        t = self.theme
        vals = _clean_series(self.data)
        lo, hi = min(vals), max(vals)
        span = max(1e-6, hi - lo)
        stroke = self.color or t.primary
        node = LayoutNode.box(
            width=self.width, height=self.height, key=self.key,
            accessibility_role="image", accessibility_label=self.title or "Sparkline",
        )

        def paint(r, target):
            b = target.bounds
            pts = [
                (b.x + (i / max(1, len(vals) - 1)) * b.width,
                 b.bottom - 3 - ((v - lo) / span) * max(1.0, b.height - 6))
                for i, v in enumerate(vals)
            ]
            for i in range(len(pts) - 1):
                r.draw_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], stroke, stroke_width=2.0)

        node.paint_callback = paint
        return self.apply_modifier(node)


@dataclass
class DonutChart(WidgetComponent):
    title: str = "Distribution"
    data: Sequence[float] = (42, 28, 18, 12)
    size: float = 104
    ring_width: float = 14.0

    def build(self):
        t = self.theme
        vals = [max(0.0, v) for v in _clean_series(self.data)]
        total = sum(vals) or 1.0
        palette = (t.primary, t.success, t.warning, t.info, t.secondary)
        canvas = LayoutNode.box(width=self.size, height=self.size, accessibility_hidden=True)

        def paint(r, target):
            b = target.bounds
            cx, cy = b.x + b.width / 2, b.y + b.height / 2
            rad = max(8.0, min(b.width, b.height) / 2 - self.ring_width / 2)
            start = -90.0
            for idx, v in enumerate(vals):
                sweep = max(0.0, (v / total) * 360.0 - 3.0)
                if sweep > 0:
                    r.draw_arc(cx, cy, rad, start, sweep, palette[idx % len(palette)], stroke_width=self.ring_width)
                start += (v / total) * 360.0

        canvas.paint_callback = paint
        return _chart_card(self, self.title, canvas)


@dataclass
class PieChart(DonutChart):
    title: str = "Pie chart"
    ring_width: float = 36.0


@dataclass
class GaugeChart(WidgetComponent):
    title: str = "Score"
    value: float = 72.0
    maximum: float = 100.0
    size: float = 112

    def build(self):
        t = self.theme
        frac = max(0.0, min(1.0, self.value / max(1e-6, self.maximum)))
        canvas = LayoutNode.box(width=self.size, height=self.size * 0.65, accessibility_hidden=True)

        def paint(r, target):
            b = target.bounds
            cx, cy = b.x + b.width / 2, b.bottom - 10
            rad = min(b.width / 2, b.height) - 10
            r.draw_arc(cx, cy, rad, 180.0, 180.0, t.primary_soft, stroke_width=12.0)
            r.draw_arc(cx, cy, rad, 180.0, 180.0 * frac, t.primary, stroke_width=12.0)

        canvas.paint_callback = paint
        return _chart_card(self, self.title, canvas)


@dataclass
class CandlestickChart(WidgetComponent):
    title: str = "Price"
    data: Sequence[tuple[float, float, float, float]] = (
        (42, 54, 38, 50), (50, 58, 46, 48), (48, 62, 45, 60),
        (60, 68, 55, 57), (57, 72, 54, 70),
    )
    width: float = 240
    height: float = 110

    def build(self):
        t = self.theme
        candles = [c for c in self.data if isinstance(c, (tuple, list)) and len(c) == 4]
        if not candles:
            candles = [(42, 54, 38, 50), (50, 58, 46, 48), (48, 62, 45, 60)]
        lo = min(c[2] for c in candles)
        hi = max(c[1] for c in candles)
        span = max(1e-6, hi - lo)
        canvas = LayoutNode.box(width=self.width, height=self.height, accessibility_hidden=True)

        def paint(r, target):
            b = target.bounds
            n = len(candles)
            step = b.width / max(1, n)
            bw = max(6.0, min(18.0, step * 0.55))
            def y_at(val):
                return b.bottom - 4 - ((val - lo) / span) * max(1.0, b.height - 8)
            for idx, (op, high, low, cl) in enumerate(candles):
                cx = b.x + idx * step + step / 2
                color = t.success if cl >= op else t.danger
                r.draw_line(cx, y_at(high), cx, y_at(low), color, stroke_width=1.5)
                y_top, y_bot = min(y_at(op), y_at(cl)), max(y_at(op), y_at(cl))
                r.draw_rect(cx - bw / 2, y_top, bw, max(3.0, y_bot - y_top), color, radius=2)

        canvas.paint_callback = paint
        return _chart_card(self, self.title, canvas)


ProgressChart = GaugeChart
class StackedBarChart(BarChart):
    def build(self):
        bars = [tuple(v) if isinstance(v, (list, tuple)) else (v,) for v in self.data]
        if any(not isfinite(v) or v < 0 for row in bars for v in row):
            raise ValueError("Stacked values must be finite and nonnegative")
        peak = max(map(sum, bars), default=0) or 1
        colors = (self.theme.primary, self.theme.success, self.theme.warning, self.theme.danger)
        def paint(renderer, node):
            b = node.bounds
            step = b.width/max(1, len(bars))
            for i, values in enumerate(bars):
                y = b.bottom
                for j, value in enumerate(values):
                    h = value*b.height/peak
                    y -= h
                    renderer.draw_rect(b.x+(i+0.1)*step, y, step*0.8, h, colors[j%len(colors)])
        return _chart_card(self, self.title, LayoutNode.box(width=self.width, height=self.height,
                                                           paint_callback=paint))


def _xy_points(data, *, bubbles=False):
    """Normalize scatter/bubble tuples and reject non-finite coordinates."""
    points = []
    for index, item in enumerate(data or ()):
        try:
            if isinstance(item, (tuple, list)):
                if len(item) < (3 if bubbles else 2):
                    continue
                x, y = float(item[0]), float(item[1])
                radius = float(item[2]) if bubbles else 5.0
            else:
                x, y = float(index), float(item)
                radius = max(3.0, min(18.0, abs(y) ** 0.5)) if bubbles else 5.0
        except (TypeError, ValueError, OverflowError):
            continue
        if not isfinite(x) or not isfinite(y) or not isfinite(radius):
            continue
        points.append((x, y, max(2.0, min(24.0, abs(radius)))))
    return points


def _plot_bounds(points, bounds):
    xs = [point[0] for point in points]
    ys = [point[1] for point in points]
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    x_span, y_span = max(1e-9, x_max - x_min), max(1e-9, y_max - y_min)
    inset_x = min(16.0, bounds.width * 0.12)
    inset_y = min(16.0, bounds.height * 0.12)

    def project(x, y):
        px = bounds.x + inset_x + (x - x_min) / x_span * max(0.0, bounds.width - inset_x * 2)
        py = bounds.bottom - inset_y - (y - y_min) / y_span * max(0.0, bounds.height - inset_y * 2)
        return px, py

    return project


class ScatterChart(CatalogComponent):
    """Data-driven scatter plot using (x, y) pairs or scalar y values."""

    role = "chart"

    def build(self):
        title = str(getattr(self, "title", "Scatter chart"))
        points = _xy_points(getattr(self, "data", ())) or [(0.0, 0.0, 5.0)]
        width, height = getattr(self, "width", 240), getattr(self, "height", 120)
        t = self.theme
        canvas = LayoutNode.box(width=width, height=height, accessibility_hidden=True)

        def paint(renderer, target):
            b = target.bounds
            project = _plot_bounds(points, b)
            for frac in (0.25, 0.5, 0.75):
                y = b.y + b.height * frac
                renderer.draw_line(b.x, y, b.right, y, t.outline_variant, stroke_width=0.75)
            for x, y, _radius in points:
                px, py = project(x, y)
                renderer.draw_circle(px, py, 4.0, t.primary)
                renderer.draw_circle(px, py, 1.5, t.surface)

        canvas.paint_callback = paint
        return _chart_card(self, title, canvas)


class BubbleChart(CatalogComponent):
    """Bubble plot using (x, y, size) tuples; size controls bubble radius."""

    role = "chart"

    def build(self):
        title = str(getattr(self, "title", "Bubble chart"))
        points = _xy_points(getattr(self, "data", ()), bubbles=True) or [
            (0.0, 0.0, 8.0), (1.0, 1.0, 14.0), (2.0, 0.5, 10.0)
        ]
        width, height = getattr(self, "width", 240), getattr(self, "height", 120)
        t = self.theme
        canvas = LayoutNode.box(width=width, height=height, accessibility_hidden=True)

        def paint(renderer, target):
            b = target.bounds
            project = _plot_bounds(points, b)
            for frac in (0.25, 0.5, 0.75):
                y = b.y + b.height * frac
                renderer.draw_line(b.x, y, b.right, y, t.outline_variant, stroke_width=0.75)
            for x, y, radius in points:
                px, py = project(x, y)
                renderer.draw_circle(px, py, radius, t.primary_soft)
                renderer.draw_circle(px, py, max(1.0, radius * 0.28), t.primary)

        canvas.paint_callback = paint
        return _chart_card(self, title, canvas)


class RadarChart(CatalogComponent):
    """Radar plot for a sequence of non-negative metric values."""

    role = "chart"

    def build(self):
        title = str(getattr(self, "title", "Radar chart"))
        values = [max(0.0, value) for value in _clean_series(getattr(self, "data", None))]
        if len(values) < 3:
            values = [*values, *([0.0] * (3 - len(values)))]
        peak = max(values) or 1.0
        width, height = getattr(self, "width", 220), getattr(self, "height", 160)
        t = self.theme
        canvas = LayoutNode.box(width=width, height=height, accessibility_hidden=True)

        def paint(renderer, target):
            b = target.bounds
            cx, cy = b.x + b.width / 2, b.y + b.height / 2
            radius = max(1.0, min(b.width, b.height) * 0.42)
            count = len(values)

            def vertex(index, scale):
                angle = -pi / 2 + 2 * pi * index / count
                return cx + cos(angle) * radius * scale, cy + sin(angle) * radius * scale

            for ring in (0.25, 0.5, 0.75, 1.0):
                ring_points = [vertex(i, ring) for i in range(count)]
                for index, start in enumerate(ring_points):
                    end = ring_points[(index + 1) % count]
                    renderer.draw_line(*start, *end, t.outline_variant, stroke_width=0.75)
            data_points = [vertex(i, value / peak) for i, value in enumerate(values)]
            for index, point in enumerate(data_points):
                renderer.draw_line(cx, cy, *vertex(index, 1.0), t.outline_variant,
                                   stroke_width=0.75)
                renderer.draw_line(*point, *data_points[(index + 1) % count],
                                   t.primary, stroke_width=2.0)
                renderer.draw_circle(*point, 3.0, t.primary)

        canvas.paint_callback = paint
        return _chart_card(self, title, canvas)


class ChartLegend(CatalogComponent):
    """Legend for string labels or (label, color) pairs."""

    role = "row"

    def build(self):
        palette = (self.theme.primary, self.theme.success, self.theme.warning,
                   self.theme.info, self.theme.secondary)
        entries = getattr(self, "items", None)
        if entries is None:
            entries = getattr(self, "labels", None)
        if entries is None:
            entries = (getattr(self, "title", "Series"),)
        elif isinstance(entries, str):
            entries = (entries,)
        nodes = []
        for index, entry in enumerate(entries):
            if isinstance(entry, (tuple, list)):
                label = str(entry[0]) if entry else ""
                color = entry[1] if len(entry) > 1 else palette[index % len(palette)]
            else:
                label, color = str(entry), palette[index % len(palette)]
            swatch = LayoutNode.box(width=10, height=10, radius=5,
                                    background=color, accessibility_hidden=True)
            text = Text(label, role="label-small", theme=self.theme).build()
            nodes.append(_row(swatch, text, spacing=self.theme.space_1,
                              accessibility_role="listitem",
                              accessibility_label=label))
        orientation = getattr(self, "orientation", "horizontal")
        if orientation not in {"horizontal", "vertical"}:
            raise ValueError("orientation must be 'horizontal' or 'vertical'")
        if orientation == "vertical":
            root = LayoutNode.column(*nodes, spacing=self.theme.space_2,
                                     key=self.key, accessibility_role="list")
        else:
            root = _row(*nodes, spacing=self.theme.space_3, key=self.key,
                        accessibility_role="list")
        return self.apply_modifier(root)


class ChartTooltip(CatalogComponent):
    """Static, semantic tooltip card for a chart point or series."""

    role = "surface"

    def build(self):
        title = str(getattr(self, "title", None) or getattr(self, "label", "Data point"))
        value = getattr(self, "value", None)
        subtitle = getattr(self, "subtitle", None)
        children = [Text(title, role="label", weight="semibold", theme=self.theme).build()]
        if value is not None:
            children.append(Text(str(value), role="title-small", color=self.theme.primary,
                                 theme=self.theme).build())
        if subtitle:
            children.append(Text(str(subtitle), role="caption", color=self.theme.muted,
                                 theme=self.theme).build())
        root = LayoutNode.column(
            *children, spacing=self.theme.space_1,
            padding=Insets.all(self.theme.space_2),
            background=self.theme.surface_container_high,
            border_color=self.theme.outline_variant, border_width=1,
            radius=self.theme.radius_medium, key=self.key,
            accessibility_role="tooltip", accessibility_label=title,
            accessibility_value=None if value is None else str(value),
        )
        return self.apply_modifier(root)


class Axis(CatalogComponent):
    """Horizontal or vertical chart axis with optional endpoint labels."""

    role = "utility"

    def build(self):
        orientation = getattr(self, "orientation", "horizontal")
        if orientation not in {"horizontal", "vertical"}:
            raise ValueError("orientation must be 'horizontal' or 'vertical'")
        width, height = getattr(self, "width", 240), getattr(self, "height", 24)
        label = getattr(self, "label", None) or getattr(self, "title", None)
        start = getattr(self, "minimum", None)
        end = getattr(self, "maximum", None)
        t = self.theme
        node = LayoutNode.box(width=width, height=height, key=self.key,
                              accessibility_role="img",
                              accessibility_label=str(label or f"{orientation} axis"))

        def paint(renderer, target):
            b = target.bounds
            if orientation == "horizontal":
                y = b.y + b.height / 2
                renderer.draw_line(b.x, y, b.right, y, t.outline, stroke_width=1.0)
                for frac in (0.0, 0.5, 1.0):
                    x = b.x + b.width * frac
                    renderer.draw_line(x, y - 3, x, y + 3, t.outline, stroke_width=1.0)
            else:
                x = b.x + b.width / 2
                renderer.draw_line(x, b.y, x, b.bottom, t.outline, stroke_width=1.0)
                for frac in (0.0, 0.5, 1.0):
                    y = b.y + b.height * frac
                    renderer.draw_line(x - 3, y, x + 3, y, t.outline, stroke_width=1.0)

        node.paint_callback = paint
        if start is not None or end is not None:
            labels = [Text(str(start if start is not None else ""), role="label-small",
                           color=t.muted, theme=t).build(),
                      Text(str(end if end is not None else ""), role="label-small",
                           color=t.muted, theme=t).build()]
            return self.apply_modifier(_row(*labels, node, spacing=t.space_1,
                                            key=self.key, accessibility_role="group"))
        return self.apply_modifier(node)


class GridLines(CatalogComponent):
    """Chart plot grid with a configurable count and axis orientation."""

    role = "utility"

    def build(self):
        orientation = getattr(self, "orientation", "horizontal")
        if orientation not in {"horizontal", "vertical", "both"}:
            raise ValueError("orientation must be horizontal, vertical, or both")
        count = getattr(self, "count", 4)
        if isinstance(count, bool) or not isinstance(count, int) or count < 1:
            raise ValueError("count must be a positive integer")
        node = LayoutNode.box(width=getattr(self, "width", 240),
                              height=getattr(self, "height", 120), key=self.key,
                              accessibility_hidden=True)
        color = getattr(self, "color", self.theme.outline_variant)

        def paint(renderer, target):
            b = target.bounds
            for index in range(1, count + 1):
                frac = index / (count + 1)
                if orientation in {"horizontal", "both"}:
                    y = b.y + frac * b.height
                    renderer.draw_line(b.x, y, b.right, y, color, stroke_width=0.75)
                if orientation in {"vertical", "both"}:
                    x = b.x + frac * b.width
                    renderer.draw_line(x, b.y, x, b.bottom, color, stroke_width=0.75)

        node.paint_callback = paint
        node.accessibility_role = "img"
        node.accessibility_label = f"Chart grid, {count} divisions"
        return self.apply_modifier(node)


class Crosshair(CatalogComponent):
    """Static chart crosshair positioned by normalized x/y fractions."""

    role = "utility"

    def build(self):
        raw_x, raw_y = getattr(self, "x", 0.5), getattr(self, "y", 0.5)
        if isinstance(raw_x, bool) or isinstance(raw_y, bool):
            raise TypeError("crosshair x and y must be numeric fractions")
        x, y = float(raw_x), float(raw_y)
        if not isfinite(x) or not isfinite(y) or not 0 <= x <= 1 or not 0 <= y <= 1:
            raise ValueError("crosshair x and y must be fractions between 0 and 1")
        node = LayoutNode.box(width=getattr(self, "width", 240),
                              height=getattr(self, "height", 120), key=self.key,
                              accessibility_role="img",
                              accessibility_label=str(getattr(self, "title", "Chart crosshair")))
        color = getattr(self, "color", self.theme.outline)

        def paint(renderer, target):
            b = target.bounds
            px, py = b.x + x * b.width, b.y + y * b.height
            renderer.draw_line(px, b.y, px, b.bottom, color, stroke_width=1.0)
            renderer.draw_line(b.x, py, b.right, py, color, stroke_width=1.0)
            renderer.draw_circle(px, py, 4.0, self.theme.primary)

        node.paint_callback = paint
        node.accessibility_value = f"x={x:g}, y={y:g}"
        return self.apply_modifier(node)

__all__ = [
    "AreaChart", "Axis", "BarChart", "BubbleChart", "CandlestickChart",
    "ChartLegend", "ChartTooltip", "Crosshair", "DonutChart", "GaugeChart",
    "GridLines", "LineChart", "PieChart", "ProgressChart", "RadarChart",
    "ScatterChart", "Sparkline", "StackedBarChart",
]
