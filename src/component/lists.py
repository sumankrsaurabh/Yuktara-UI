"""Collection aliases over the shared row and grid patterns."""
from .data_views import Table, TreeItem, TreeView
from .lazy import LazyColumn, LazyHorizontalGrid, LazyRow, LazyStaggeredGrid, LazyVerticalGrid
from .surfaces import ListTile
from ._catalog import component_type

ListItem = ListTile
SelectableListItem = component_type("SelectableListItem", "list_item")
SwipeableListItem = component_type("SwipeableListItem", "list_item")
ReorderableList = component_type("ReorderableList", "surface")
ExpandableList = component_type("ExpandableList", "surface")
GroupedList = component_type("GroupedList", "surface")
Carousel = component_type("Carousel", "row")
Gallery = component_type("Gallery", "row")

__all__ = ["Carousel", "ExpandableList", "Gallery", "GroupedList", "LazyColumn", "LazyHorizontalGrid", "LazyRow", "LazyStaggeredGrid", "LazyVerticalGrid", "ListItem", "ListTile", "ReorderableList", "SelectableListItem", "SwipeableListItem", "Table", "TreeItem", "TreeView"]
