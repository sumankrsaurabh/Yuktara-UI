"""Window-size-aware composition shells."""
from ._catalog import component_type

AdaptiveLayout = component_type("AdaptiveLayout", "surface")
AdaptiveVariant = component_type("AdaptiveVariant", "surface")
Responsive = component_type("Responsive", "surface")
ResponsiveVariant = component_type("ResponsiveVariant", "surface")
AdaptiveNavigation = component_type("AdaptiveNavigation", "navigation")
ResponsiveGrid = component_type("ResponsiveGrid", "row")
ResponsiveContainer = component_type("ResponsiveContainer", "surface")
WindowInsets = component_type("WindowInsets", "utility")
SafeArea = component_type("SafeArea", "surface")

__all__ = ["AdaptiveLayout", "AdaptiveNavigation", "AdaptiveVariant", "Responsive", "ResponsiveContainer", "ResponsiveGrid", "ResponsiveVariant", "SafeArea", "WindowInsets"]
