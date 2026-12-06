"""Core native widgets for Yuktara UI (compatibility module).

The widgets now live in focused modules next to this file (``buttons``,
``display``, ``surfaces``, ``selection``, ``tabs``, ``text_input``,
``dropdown`` and ``containers``). This module re-exports them so existing
``yuktara_ui.native.widgets.core`` imports keep working.
"""
from __future__ import annotations

from ._base import _node, _text_node  # noqa: F401
from ._keycodes import (
    _KEY_BACKSPACE,
    _KEY_DELETE,
    _KEY_DOWN,
    _KEY_END,
    _KEY_ESCAPE,
    _KEY_HOME,
    _KEY_LEFT,
    _KEY_PAGE_DOWN,
    _KEY_PAGE_UP,
    _KEY_RETURN,
    _KEY_RIGHT,
    _KEY_TAB,
    _KEY_UP,
    _MOD_CTRL,
    _MOD_SHIFT,
)  # noqa: F401
from .buttons import (
    Button,
    FloatingActionButton,
    IconButton,
    _blend_argb,  # noqa: F401
    _paint_icon,  # noqa: F401
)
from .containers import (
    Align, Container, FlowColumn, FlowRow, GoldenSplit, Grid, GridItem,
    GridOverlay, Positioned, SizedBox, Spacer, column, row, stack,
)
from .data_display import Badge, Chip, ProgressBar
from .display import Avatar, Divider, Icon, Label, RichText
from .dropdown import Dropdown
from .selection import Checkbox, RadioGroup, SegmentedControl, Slider, Switch
from .surfaces import AppBar, Card, ListTile, Surface
from .tabs import TabItem, Tabs
from .text_input import SecureField, TextArea, TextField

__all__ = [
    "Align",
    "AppBar",
    "Avatar",
    "Badge",
    "Button",
    "Card",
    "Checkbox",
    "Chip",
    "Container",
    "Divider",
    "FlowColumn",
    "FlowRow",
    "GoldenSplit",
    "Grid",
    "GridItem",
    "GridOverlay",
    "Dropdown",
    "FloatingActionButton",
    "IconButton",
    "Icon",
    "Label",
    "ListTile",
    "ProgressBar",
    "RadioGroup",
    "RichText",
    "SegmentedControl",
    "Slider",
    "Positioned",
    "SizedBox",
    "Spacer",
    "SecureField",
    "Surface",
    "Switch",
    "TabItem",
    "Tabs",
    "TextArea",
    "TextField",
    "column",
    "row",
    "stack",
]