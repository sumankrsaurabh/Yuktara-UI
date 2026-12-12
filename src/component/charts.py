"""Data-visualization components share chart typography and surface framing."""
from ._catalog import component_type

LineChart = component_type("LineChart", "chart")
AreaChart = component_type("AreaChart", "chart")
BarChart = component_type("BarChart", "chart")
StackedBarChart = component_type("StackedBarChart", "chart")
PieChart = component_type("PieChart", "chart")
DonutChart = component_type("DonutChart", "chart")
RadarChart = component_type("RadarChart", "chart")
ScatterChart = component_type("ScatterChart", "chart")
BubbleChart = component_type("BubbleChart", "chart")
CandlestickChart = component_type("CandlestickChart", "chart")
Sparkline = component_type("Sparkline", "chart")
GaugeChart = component_type("GaugeChart", "chart")
ProgressChart = component_type("ProgressChart", "chart")
ChartLegend = component_type("ChartLegend", "row")
ChartTooltip = component_type("ChartTooltip", "surface")
Axis = component_type("Axis", "utility")
GridLines = component_type("GridLines", "utility")
Crosshair = component_type("Crosshair", "utility")

__all__ = ["AreaChart", "Axis", "BarChart", "BubbleChart", "CandlestickChart", "ChartLegend", "ChartTooltip", "Crosshair", "DonutChart", "GaugeChart", "GridLines", "LineChart", "PieChart", "ProgressChart", "RadarChart", "ScatterChart", "Sparkline", "StackedBarChart"]
