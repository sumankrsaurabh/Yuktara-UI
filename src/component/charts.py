"""Data-visualization components with Skia vector rendering and surface framing."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from layout import Insets, LayoutNode
from ._base import Component, _row
from ._catalog import component_type
from .display import Text


def _clean_series(data: Sequence[float] | None) -> list[float]:
    values = []
    for item in (data or (28, 54, 42, 78, 62, 92)):
        try:
            values.append(float(item))
        except (TypeError, ValueError):
            continue
    return values or [0.0, 1.0]


def _chart_card(component: Component, title: str, canvas: LayoutNode) -> LayoutNode:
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
class BarChart(Component):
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
class LineChart(Component):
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
class Sparkline(Component):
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
class DonutChart(Component):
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
class GaugeChart(Component):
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
class CandlestickChart(Component):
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
StackedBarChart = BarChart
RadarChart = component_type("RadarChart", "chart")
ScatterChart = component_type("ScatterChart", "chart")
BubbleChart = component_type("BubbleChart", "chart")
ChartLegend = component_type("ChartLegend", "row")
ChartTooltip = component_type("ChartTooltip", "surface")
Axis = component_type("Axis", "utility")
GridLines = component_type("GridLines", "utility")
Crosshair = component_type("Crosshair", "utility")

__all__ = [
    "AreaChart", "Axis", "BarChart", "BubbleChart", "CandlestickChart",
    "ChartLegend", "ChartTooltip", "Crosshair", "DonutChart", "GaugeChart",
    "GridLines", "LineChart", "PieChart", "ProgressChart", "RadarChart",
    "ScatterChart", "Sparkline", "StackedBarChart",
]
