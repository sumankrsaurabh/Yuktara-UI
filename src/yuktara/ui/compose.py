"""Canonical composables for all application-facing widget imports."""
from components._lucide import IconName, Icons
from compose.modifier import Modifier
from ._alignment import Alignment, Arrangement
from core.shapes import (
    Shapes, RectangleShape, CircleShape, PillShape, OvalShape, SquircleShape,
    RoundedCornerShape, AbsoluteRoundedCornerShape, CutCornerShape, AbsoluteCutCornerShape,
    GenericShape, PolygonShape, StarShape,
)
from components.button import (  # noqa: F401
    BorderStroke, Button, ButtonColors, ButtonDefaults, ElevatedButton,
    ExtendedFloatingActionButton, FilledTonalButton, FloatingActionButton, IconButton,
    IconButtonColors, IconToggleButton, IconToggleButtonColors, InteractionSource,
    OutlinedButton, PaddingValues, Shape, TextButton,
)
from ._widgets import (  # noqa: F401
    AlertDialog, AssistChip, Badge, BadgedBox, BottomAppBar, BottomSheetScaffold, Box, Canvas,
    Card, Carousel, Checkbox, Chip, CircularProgressIndicator, Column, DatePicker,
    DateRangePicker, Dialog, DismissibleNavigationDrawer, DockedSearchBar, Dropdown,
    DropdownMenu, ElevatedCard, ExposedDropdownMenuBox, FieldDecoration, FilterChip,
    HorizontalDivider, Icon, Image, InputChip, LazyColumn, LazyHorizontalGrid, LazyRow,
    LazyVerticalGrid, LinearProgressIndicator, ListItem, ModalBottomSheet, ModalNavigationDrawer,
    NavigationBar, NavigationDrawer, NavigationItem, NavigationRail, OutlinedCard,
    OutlinedTextField, PermanentNavigationDrawer, PlainTooltip, PrimaryTabRow, RadioButton,
    RangeSlider, RichTooltip, Row, Scaffold, ScrollField, SearchBar, SecondaryTabRow,
    SegmentedButton, Slider, Snackbar, SnackbarHost, Spacer, SuggestionChip,
    Surface, Switch, TabItem, TabRow, Text, TextArea, TextField, TextFieldOptions, TimePicker, Tooltip,
    TopAppBar, TriStateCheckbox, VerticalDivider,
)

WIDGETS = (
    "AlertDialog", "AssistChip", "Badge", "BadgedBox", "BottomAppBar", "BottomSheetScaffold",
    "Box", "Button", "Canvas", "Card", "Carousel", "Checkbox", "Chip",
    "CircularProgressIndicator", "Column", "DatePicker", "DateRangePicker", "Dialog",
    "DismissibleNavigationDrawer", "DockedSearchBar", "Dropdown", "DropdownMenu",
    "ElevatedButton", "ElevatedCard", "ExposedDropdownMenuBox", "ExtendedFloatingActionButton",
    "FilledTonalButton", "FilterChip", "FloatingActionButton", "HorizontalDivider", "Icon",
    "IconButton", "IconToggleButton", "Image", "InputChip", "LazyColumn", "LazyHorizontalGrid",
    "LazyRow", "LazyVerticalGrid", "LinearProgressIndicator", "ListItem", "ModalBottomSheet",
    "ModalNavigationDrawer", "NavigationBar", "NavigationDrawer", "NavigationRail",
    "OutlinedButton", "OutlinedCard", "OutlinedTextField", "PermanentNavigationDrawer",
    "PlainTooltip", "PrimaryTabRow", "RadioButton", "RangeSlider", "RichTooltip", "Row",
    "Scaffold", "ScrollField", "SearchBar", "SecondaryTabRow", "SegmentedButton",
    "Slider", "Snackbar", "SnackbarHost", "Spacer", "SuggestionChip",
    "Surface", "Switch", "TabRow", "Text", "TextArea", "TextButton", "TextField", "TimePicker", "Tooltip",
    "TopAppBar", "TriStateCheckbox", "VerticalDivider",
)
__all__ = [
    *WIDGETS,
    "Alignment", "Arrangement",
    "BorderStroke", "ButtonColors", "ButtonDefaults", "FieldDecoration", "IconButtonColors",
    "IconName", "IconToggleButtonColors", "Icons", "InteractionSource", "Modifier",
    "RectangleShape", "CircleShape", "PillShape", "OvalShape", "SquircleShape",
    "RoundedCornerShape", "AbsoluteRoundedCornerShape", "CutCornerShape", "AbsoluteCutCornerShape",
    "GenericShape", "PolygonShape", "StarShape",
    "NavigationItem", "PaddingValues", "Shape", "Shapes", "TabItem", "TextFieldOptions",
]
