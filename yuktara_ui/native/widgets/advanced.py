"""General-purpose native layout and application widgets (compatibility module).

The widgets now live in focused modules next to this file (``adaptive``,
``navigation``, ``panes``, ``data_views``, ``pickers``, ``containers`` and
``display``). This module re-exports them so existing
``yuktara_ui.native.widgets.advanced`` imports keep working.
"""
from __future__ import annotations

from ._base import _insets  # noqa: F401
from .adaptive import AdaptiveLayout, AdaptiveVariant, Responsive, ResponsiveVariant
from .containers import Container, Grid, GridItem, Positioned
from .data_display import ScrollView
from .data_views import Table, TreeItem, TreeView
from .display import Image
from .navigation import NavigationDrawer, NavigationItem, NavigationScaffold
from .panes import AdaptiveWorkspace, ListDetailItem, ListDetailPane
from .pickers import Calendar, DatePicker, FilePicker

__all__ = [
    "AdaptiveLayout",
    "AdaptiveVariant",
    "AdaptiveWorkspace",
    "Calendar",
    "Container",
    "DatePicker",
    "FilePicker",
    "Grid",
    "GridItem",
    "Image",
    "ListDetailItem",
    "ListDetailPane",
    "NavigationDrawer",
    "NavigationItem",
    "NavigationScaffold",
    "Positioned",
    "Responsive",
    "ResponsiveVariant",
    "ScrollView",
    "Table",
    "TreeItem",
    "TreeView",
]
