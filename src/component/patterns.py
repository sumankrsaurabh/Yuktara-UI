"""Common content patterns composed from core surfaces and type."""
from ._catalog import component_type

Breadcrumbs = component_type("Breadcrumbs", "navigation")
Callout = component_type("Callout", "surface")
KeyValueList = component_type("KeyValueList", "list_item")
Pagination = component_type("Pagination", "navigation")
ProgressSteps = component_type("ProgressSteps", "status")
Skeleton = component_type("Skeleton", "surface")
EmptyState = component_type("EmptyState", "surface")
ErrorState = component_type("ErrorState", "surface")
MetricCard = component_type("MetricCard", "surface")
StatusIndicator = component_type("StatusIndicator", "status")
Banner = component_type("Banner", "status")
DescriptionList = component_type("DescriptionList", "list_item")
Stat = component_type("Stat", "surface")
StatGroup = component_type("StatGroup", "row")
SortControl = component_type("SortControl", "button")
FilterControl = component_type("FilterControl", "field")

__all__ = ["Banner", "Breadcrumbs", "Callout", "DescriptionList", "EmptyState", "ErrorState", "FilterControl", "KeyValueList", "MetricCard", "Pagination", "ProgressSteps", "Skeleton", "SortControl", "Stat", "StatGroup", "StatusIndicator"]
