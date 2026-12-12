"""Gesture and touch affordance components."""
from ._catalog import component_type

SwipeToDismiss = component_type("SwipeToDismiss", "surface")
SwipeToReveal = component_type("SwipeToReveal", "surface")
Draggable = component_type("Draggable", "surface")
DragHandle = component_type("DragHandle", "utility")
Reorderable = component_type("Reorderable", "surface")
PullToRefresh = component_type("PullToRefresh", "progress")
Zoomable = component_type("Zoomable", "image")
ScrollContainer = component_type("ScrollContainer", "surface")
HorizontalPager = component_type("HorizontalPager", "row")
VerticalPager = component_type("VerticalPager", "surface")
SwipeablePager = component_type("SwipeablePager", "row")
Dismissible = component_type("Dismissible", "surface")
TouchTarget = component_type("TouchTarget", "utility")
Hoverable = component_type("Hoverable", "utility")
Focusable = component_type("Focusable", "utility")

__all__ = ["Dismissible", "DragHandle", "Draggable", "Focusable", "HorizontalPager", "Hoverable", "PullToRefresh", "Reorderable", "ScrollContainer", "SwipeToDismiss", "SwipeToReveal", "SwipeablePager", "TouchTarget", "VerticalPager", "Zoomable"]
