"""Two-pane and supporting-pane responsive patterns."""
from ._catalog import component_type

AdaptiveWorkspace = component_type("AdaptiveWorkspace", "row")
ListDetailItem = component_type("ListDetailItem", "list_item")
ListDetailPane = component_type("ListDetailPane", "row")
SplitPane = component_type("SplitPane", "row")
SupportingPane = component_type("SupportingPane", "surface")

__all__ = ["AdaptiveWorkspace", "ListDetailItem", "ListDetailPane", "SplitPane", "SupportingPane"]
