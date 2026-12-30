"""Typed public composables backed by retained widgets."""
from __future__ import annotations

from dataclasses import dataclass, fields
from datetime import date
from typing import Any, Callable, Sequence

import components.material3 as _widgets
from components._lucide import IconName
from components.navigation import NavigationItem
from components.tabs import TabItem
from compose.modifier import Modifier, PaddingValues
from core.shapes import Shape
from core.theme import NativeTheme
from core.units import DpValue, SpValue, dp, require_dp, require_sp
from layout import Alignment as Axis, LayoutNode, MainAxisAlignment
from ._alignment import Alignment, Arrangement, SpacedArrangement
from reactivity._composition import _ACTIVE_LAYOUT_NODES, _ACTIVE_LAYOUT_NODE_IDS, emit_layout_node
from components._slots import Content, content_nodes, single_content


@dataclass(frozen=True)
class TextFieldOptions:
    password: bool = False
    password_visible: bool = False
    max_length: int | None = None
    multiline: bool = False
    letter_spacing: SpValue | None = None
    cursor: int | None = None

    def __post_init__(self) -> None:
        if self.letter_spacing is not None:
            require_sp(self.letter_spacing, "letter_spacing")


@dataclass(frozen=True)
class FieldDecoration:
    leading_icon: str | None = None
    trailing_icon: str | None = None
    prefix: str | None = None
    suffix: str | None = None
    helper_text: str | None = None
    required: bool = False
    optional_text: str | None = None
    show_counter: bool = False
    success: bool | str | None = None


_SLOTS = {
    "AlertDialog": ("content",), "Dialog": ("content",), "ModalBottomSheet": ("content",),
    "Scaffold": ("content", "top_bar", "bottom_bar", "drawer"),
    "BottomSheetScaffold": ("content", "top_bar", "bottom_bar", "drawer", "bottom_sheet"),
    "BadgedBox": ("content", "badge"), "SnackbarHost": ("content", "snackbar"),
    "NavigationRail": ("header",),
    "ListItem": ("leading", "trailing"), "TopAppBar": ("leading", "actions"),
    "BottomAppBar": ("content", "actions", "floating_action_button"),
    "Box": ("content",), "Surface": ("content",), "Card": ("content",),
    "ElevatedCard": ("content",), "OutlinedCard": ("content",),
    "Row": ("content",), "Column": ("content",),
    "LazyColumn": ("items",), "LazyRow": ("items",),
    "LazyVerticalGrid": ("items",), "LazyHorizontalGrid": ("items",),
}


def _event_callback(callback):
    if not callable(callback):
        raise TypeError("Expected a zero-argument action")
    return lambda _event=None: callback()


_DIMENSIONS = frozenset(("spacing", "wrap_spacing", "radius", "stroke_width", "thickness",
                         "inset", "item_extent", "gap", "min_column_width"))


def _resolve_units(name, options):
    for key in _DIMENSIONS.intersection(options):
        if options[key] is not None:
            options[key] = require_dp(options[key], f"{name}.{key}")
    if options.get("size") is not None and name not in ("Text", "Icon"):
        options["size"] = require_dp(options["size"], f"{name}.size")
    if "content_padding" in options:
        padding = options["content_padding"]
        if not isinstance(padding, PaddingValues):
            raise TypeError(f"{name}.content_padding requires PaddingValues with dp() dimensions")
        options["content_padding"] = padding.to_insets()
    for key in ("letter_spacing", "line_height"):
        if options.get(key) is not None:
            options[key] = require_sp(options[key], f"{name}.{key}")


def _emit(name, arguments):
    options = dict(arguments)
    _resolve_units(name, options)
    adopted = []
    for slot in _SLOTS.get(name, ()):
        children = content_nodes(options.pop(slot, None))
        adopted.extend(children)
        if slot in ("actions", "items") or name in ("Column", "Row"):
            options["children" if slot == "content" else slot] = children
        elif name in ("Surface", "Card", "Box", "OutlinedCard", "ElevatedCard"):
            options["child"] = single_content(children)
        else:
            options[slot] = single_content(children)
    if "enabled" in options:
        enabled = options.pop("enabled")
        if not isinstance(enabled, bool):
            raise TypeError("enabled must be a bool")
        options["disabled"] = not enabled
    for change in ("on_checked_change", "on_value_change", "on_selected_change", "on_index_change"):
        if change in options:
            options["on_change"] = options.pop(change)
    for action in ("on_click", "on_confirm", "on_cancel", "on_action"):
        if options.get(action) is not None:
            options[action] = _event_callback(options[action])
    if "field_options" in options:
        for field_name, expected in (("field_options", TextFieldOptions), ("decoration", FieldDecoration)):
            config = options.pop(field_name)
            if config is not None:
                if not isinstance(config, expected):
                    raise TypeError(f"{field_name} must be {expected.__name__}")
                options.update((f.name, getattr(config, f.name)) for f in fields(config))
                if field_name == "field_options":
                    options["letter_spacing"] = 0 if config.letter_spacing is None else require_sp(config.letter_spacing, "letter_spacing")
    if name == "TextArea":
        options["multiline"] = True
    if name == "Text":
        options["weight"] = options.pop("font_weight")
    if name == "Icon":
        options["name"] = options.pop("image_vector")
        options["color"] = options.pop("tint")
        options["label"] = options.pop("content_description")
    if name == "VerticalDivider":
        options["orientation"] = "vertical"
    if name.endswith("Chip"):
        options["title"] = options.pop("label")
    if name == "Badge":
        options["title"] = options.pop("label")
    widget = getattr(_widgets, name)(**options)
    if options.get("on_change") is not None or (name == "RadioButton" and options["on_click"] is not None):
        widget._controlled = True
    node = widget.build()
    if name in ("Icon", "Text") and options.get("color") is None:
        node._inherit_content_color = True
    return emit_layout_node(node, consumed=adopted)


class _ContainerScope:
    """Delay an empty container until its with block or parent consumes it."""

    def __init__(self, name, options):
        self.name = name
        self.options = options
        self.children = []
        self.node = None

    def __enter__(self):
        self._nodes = _ACTIVE_LAYOUT_NODES.set(self.children)
        self._ids = _ACTIVE_LAYOUT_NODE_IDS.set(set())
        return self

    def __exit__(self, exc_type, exc, tb):
        _ACTIVE_LAYOUT_NODE_IDS.reset(self._ids)
        _ACTIVE_LAYOUT_NODES.reset(self._nodes)
        if exc_type is None:
            self.build()

    def build(self):
        if self.node is None:
            self.node = _emit(self.name, {**self.options, "content": self.children})
        return self.node


def _container(name, arguments):
    options = dict(arguments)
    if name == "Box":
        options["align"] = Axis(options.pop("contentAlignment"))
    if name in ("Row", "Column"):
        row = name == "Row"
        cross = "verticalAlignment" if row else "horizontalAlignment"
        alignment = Axis(options.pop(cross))
        if alignment.axes() != (alignment, alignment) or (not row and alignment == Axis.BASELINE):
            raise ValueError(f"invalid {cross} for {name}")
        options["vertical_alignment" if row else "horizontal_alignment"] = alignment
        arrangement = options.pop("horizontalArrangement" if row else "verticalArrangement")
        if isinstance(arrangement, SpacedArrangement):
            options["spacing"] = dp(arrangement.spacing)
            arrangement = arrangement.alignment
        else:
            options["spacing"] = dp(0)
        options["horizontal_arrangement" if row else "vertical_arrangement"] = MainAxisAlignment(arrangement)
        if row:
            options["flex_wrap"] = options.pop("flexWrap")
            options["wrap_spacing"] = options.pop("wrapSpacing")
    children = options.pop("children", ())
    if children:
        if options["content"] is not None:
            raise TypeError(f"{name} accepts positional children or content")
        options["content"] = children
    if options["content"] is None:
        _resolve_units(name, options.copy())
        return _ContainerScope(name, options)
    return _emit(name, options)


def AlertDialog(
    title: str = 'Dialog',
    *,
    modifier: Modifier | None = None,
    subtitle: str | None = None,
    content: Content | None = None,
    icon: str | None = 'triangle-alert',
    confirm_label: str = 'Confirm',
    cancel_label: str | None = 'Cancel',
    on_confirm: Callable[[], None] | None = None,
    on_cancel: Callable[[], None] | None = None,
    destructive: bool = False,
    glass: bool = True,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("AlertDialog", locals())


def AssistChip(
    on_click: Callable[[], None] | None = None,
    label: str = '',
    *,
    modifier: Modifier | None = None,
    enabled: bool = True,
    selected: bool = False,
    leading_icon: str | None = None,
    trailing_icon: str | None = None,
    on_remove: Callable[[], None] | None = None,
    elevated: bool = False,
    shape: str = 'pill',
    show_checkmark: bool = False,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("AssistChip", locals())


def Badge(
    label: str = '',
    *,
    modifier: Modifier | None = None,
    dot: bool = False,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("Badge", locals())


def BadgedBox(
    content: Content | None = None,
    *,
    modifier: Modifier | None = None,
    badge: Content | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("BadgedBox", locals())


def BottomAppBar(
    actions: Sequence[Content] | Callable[[], object] = (),
    *,
    modifier: Modifier | None = None,
    content: Content | None = None,
    floating_action_button: Content | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("BottomAppBar", locals())


def BottomSheetScaffold(
    content: Content | None = None,
    *,
    modifier: Modifier | None = None,
    top_bar: Content | None = None,
    bottom_bar: Content | None = None,
    drawer: Content | None = None,
    bottom_sheet: Content | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("BottomSheetScaffold", locals())


def Box(
    content: Content | None = None,
    *,
    modifier: Modifier | None = None,
    contentAlignment: Axis = Alignment.Center,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode | _ContainerScope:
    return _container("Box", locals())


def Canvas(
    on_draw: Callable[[Any, Any], None] | None = None,
    *,
    modifier: Modifier | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("Canvas", locals())


def Card(
    content: Content | None = None,
    *,
    modifier: Modifier | None = None,
    shape: Shape | None = None,
    enabled: bool = True,
    content_padding: PaddingValues = PaddingValues.all(dp(16)),
    color: int | None = None,
    radius: DpValue | None = None,
    elevation: int = 1,
    glass: bool = False,
    title: str | None = None,
    subtitle: str | None = None,
    on_click: Callable[[], None] | None = None,
    selected: bool = False,
    accessibility_label: str | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode | _ContainerScope:
    return _container("Card", locals())


def Carousel(
    items: Sequence[tuple[str, str]] = (('Liquid Glass', 'Two-pass blur + Fresnel rim'), ('60% Squircle', 'Continuous corner geometry'), ('Spring Motion', 'Critically damped physics')),
    active_index: int = 0,
    on_index_change: Callable[[int], None] | None = None,
    *,
    modifier: Modifier | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("Carousel", locals())


def Checkbox(
    checked: bool | None = False,
    on_checked_change: Callable[[bool], None] | None = None,
    *,
    modifier: Modifier | None = None,
    enabled: bool = True,
    label: str,
    indeterminate: bool = False,
    description: str | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("Checkbox", locals())


def Chip(
    on_click: Callable[[], None] | None = None,
    label: str = '',
    *,
    modifier: Modifier | None = None,
    enabled: bool = True,
    selected: bool = False,
    leading_icon: str | None = None,
    trailing_icon: str | None = None,
    on_remove: Callable[[], None] | None = None,
    elevated: bool = False,
    shape: str = 'pill',
    show_checkmark: bool = True,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("Chip", locals())


def CircularProgressIndicator(
    value: float | None = None,
    *,
    modifier: Modifier | None = None,
    maximum: float = 100.0,
    size: DpValue = dp(36.0),
    stroke_width: DpValue = dp(3.5),
    color: int | None = None,
    label: str | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("CircularProgressIndicator", locals())


def Column(
    *children: Content,
    modifier: Modifier | None = None,
    verticalArrangement: MainAxisAlignment | SpacedArrangement = Arrangement.spacedBy("8dp"),
    horizontalAlignment: Axis = Alignment.Stretch,
    content: Content | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode | _ContainerScope:
    return _container("Column", locals())


def DatePicker(
    value: date | str | None = None,
    on_value_change: Callable[[date | None], None] | None = None,
    *,
    modifier: Modifier | None = None,
    enabled: bool = True,
    date_format: str = '%Y-%m-%d',
    label: str | None = None,
    helper_text: str | None = None,
    error_text: str | None = None,
    expanded: bool = False,
    min_date: date | None = None,
    max_date: date | None = None,
    overlay_manager: object | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("DatePicker", locals())


def DateRangePicker(
    value: tuple[date | None, date | None] = (None, None),
    on_value_change: Callable[[tuple[date | None, date | None]], None] | None = None,
    *,
    modifier: Modifier | None = None,
    min_date: date | None = None,
    max_date: date | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("DateRangePicker", locals())


def Dialog(
    title: str = 'Dialog',
    *,
    modifier: Modifier | None = None,
    subtitle: str | None = None,
    content: Content | None = None,
    icon: str | None = None,
    confirm_label: str = 'Confirm',
    cancel_label: str | None = 'Cancel',
    on_confirm: Callable[[], None] | None = None,
    on_cancel: Callable[[], None] | None = None,
    destructive: bool = False,
    glass: bool = True,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("Dialog", locals())


def DismissibleNavigationDrawer(
    items: Sequence[NavigationItem | str] = (),
    selected: str | int | None = None,
    on_select: Callable[[NavigationItem], None] | None = None,
    *,
    modifier: Modifier | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("DismissibleNavigationDrawer", locals())


def DockedSearchBar(
    value: str = '',
    on_value_change: Callable[[str], None] | None = None,
    *,
    modifier: Modifier | None = None,
    shape: Shape | None = None,
    enabled: bool = True,
    label: str | None = 'Search',
    placeholder: str = 'Search',
    error: str | None = None,
    read_only: bool = False,
    on_submit: Callable[[str], None] | None = None,
    field_options: TextFieldOptions | None = None,
    decoration: FieldDecoration | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("DockedSearchBar", locals())


def Dropdown(
    value: str | None = None,
    on_value_change: Callable[[str], None] | None = None,
    *,
    modifier: Modifier | None = None,
    shape: Shape | None = None,
    item_shape: Shape | None = None,
    enabled: bool = True,
    options: Sequence[str] = (),
    placeholder: str = 'Choose an option',
    label: str | None = None,
    leading_icon: str | None = None,
    helper_text: str | None = None,
    error: str | None = None,
    required: bool = False,
    optional_text: str | None = None,
    searchable: bool = False,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("Dropdown", locals())


def DropdownMenu(
    value: str | None = None,
    on_value_change: Callable[[str], None] | None = None,
    *,
    modifier: Modifier | None = None,
    shape: Shape | None = None,
    item_shape: Shape | None = None,
    enabled: bool = True,
    options: Sequence[str] = (),
    placeholder: str = 'Choose an option',
    label: str | None = None,
    leading_icon: str | None = None,
    helper_text: str | None = None,
    error: str | None = None,
    required: bool = False,
    optional_text: str | None = None,
    searchable: bool = False,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("DropdownMenu", locals())


def ElevatedCard(
    content: Content | None = None,
    *,
    modifier: Modifier | None = None,
    shape: Shape | None = None,
    enabled: bool = True,
    content_padding: PaddingValues = PaddingValues.all(dp(16)),
    color: int | None = None,
    radius: DpValue | None = None,
    elevation: int = 2,
    glass: bool = False,
    title: str | None = None,
    subtitle: str | None = None,
    on_click: Callable[[], None] | None = None,
    selected: bool = False,
    accessibility_label: str | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode | _ContainerScope:
    return _container("ElevatedCard", locals())


def ExposedDropdownMenuBox(
    value: str | None = None,
    on_value_change: Callable[[str], None] | None = None,
    *,
    modifier: Modifier | None = None,
    shape: Shape | None = None,
    item_shape: Shape | None = None,
    enabled: bool = True,
    options: Sequence[str] = (),
    placeholder: str = 'Choose an option',
    label: str | None = None,
    leading_icon: str | None = None,
    helper_text: str | None = None,
    error: str | None = None,
    required: bool = False,
    optional_text: str | None = None,
    searchable: bool = False,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("ExposedDropdownMenuBox", locals())


def FilterChip(
    on_click: Callable[[], None] | None = None,
    label: str = '',
    *,
    modifier: Modifier | None = None,
    enabled: bool = True,
    selected: bool = False,
    leading_icon: str | None = None,
    trailing_icon: str | None = None,
    on_remove: Callable[[], None] | None = None,
    elevated: bool = False,
    shape: str = 'pill',
    show_checkmark: bool = True,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("FilterChip", locals())


def HorizontalDivider(
    *,
    modifier: Modifier | None = None,
    inset: DpValue = dp(0),
    color: int | None = None,
    thickness: DpValue | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("HorizontalDivider", locals())


def Icon(
    image_vector: IconName | str,
    *,
    modifier: Modifier | None = None,
    size: DpValue = dp(22),
    tint: int | None = None,
    content_description: str | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("Icon", locals())


def Image(
    source: Any = None,
    *,
    modifier: Modifier | None = None,
    alt: str = '',
    radius: DpValue | None = None,
    fit: str = 'contain',
    border: bool = False,
    elevation: int = 0,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("Image", locals())


def InputChip(
    on_click: Callable[[], None] | None = None,
    label: str = '',
    *,
    modifier: Modifier | None = None,
    enabled: bool = True,
    selected: bool = False,
    leading_icon: str | None = None,
    trailing_icon: str | None = None,
    on_remove: Callable[[], None] | None = None,
    elevated: bool = False,
    shape: str = 'pill',
    show_checkmark: bool = True,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("InputChip", locals())


def LazyColumn(
    items: Sequence[Any] = (),
    *,
    modifier: Modifier | None = None,
    spacing: DpValue | None = None,
    item_count: int | None = None,
    item_builder: Callable[[int], Any] | None = None,
    item_extent: DpValue = dp(48),
    overscan: int = 2,
    native_colors: Sequence[int] | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("LazyColumn", locals())


def LazyHorizontalGrid(
    items: Sequence[Any] = (),
    *,
    modifier: Modifier | None = None,
    rows: int = 2,
    item_count: int | None = None,
    item_builder: Callable[[int], Any] | None = None,
    item_extent: DpValue = dp(160),
    overscan: int = 1,
    gap: DpValue | None = None,
    title: str | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("LazyHorizontalGrid", locals())


def LazyRow(
    items: Sequence[Any] = (),
    *,
    modifier: Modifier | None = None,
    spacing: DpValue | None = None,
    item_count: int | None = None,
    item_builder: Callable[[int], Any] | None = None,
    item_extent: DpValue = dp(120),
    overscan: int = 2,
    native_colors: Sequence[int] | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("LazyRow", locals())


def LazyVerticalGrid(
    items: Sequence[Any] = (),
    *,
    modifier: Modifier | None = None,
    columns: int = 2,
    item_count: int | None = None,
    item_builder: Callable[[int], Any] | None = None,
    item_extent: DpValue = dp(160),
    overscan: int = 1,
    gap: DpValue | None = None,
    title: str | None = None,
    min_column_width: DpValue | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("LazyVerticalGrid", locals())


def LinearProgressIndicator(
    value: float = 0,
    *,
    modifier: Modifier | None = None,
    maximum: float = 100,
    label: str | None = None,
    color: int | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("LinearProgressIndicator", locals())


def ListItem(
    on_click: Callable[[], None] | None = None,
    title: str = '',
    *,
    modifier: Modifier | None = None,
    enabled: bool = True,
    subtitle: str | None = None,
    leading: Content | None = None,
    trailing: Content | None = None,
    selected: bool = False,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("ListItem", locals())


def ModalBottomSheet(
    title: str | None = None,
    *,
    modifier: Modifier | None = None,
    content: Content | None = None,
    show_handle: bool = True,
    glass: bool = True,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("ModalBottomSheet", locals())


def ModalNavigationDrawer(
    items: Sequence[NavigationItem | str] = (),
    selected: str | int | None = None,
    on_select: Callable[[NavigationItem], None] | None = None,
    *,
    modifier: Modifier | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("ModalNavigationDrawer", locals())


def NavigationBar(
    items: Sequence[NavigationItem | str] = (),
    selected: str | int = 0,
    on_select: Callable[[NavigationItem], None] | None = None,
    *,
    modifier: Modifier | None = None,
    glass: bool = True,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("NavigationBar", locals())


def NavigationDrawer(
    items: Sequence[NavigationItem | str] = (),
    selected: str | int | None = None,
    on_select: Callable[[NavigationItem], None] | None = None,
    *,
    modifier: Modifier | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("NavigationDrawer", locals())


def NavigationRail(
    items: Sequence[NavigationItem | str] = (),
    selected: str | int = 0,
    on_select: Callable[[NavigationItem], None] | None = None,
    *,
    modifier: Modifier | None = None,
    header: Content | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("NavigationRail", locals())


def OutlinedCard(
    content: Content | None = None,
    *,
    modifier: Modifier | None = None,
    shape: Shape | None = None,
    enabled: bool = True,
    content_padding: PaddingValues = PaddingValues.all(dp(16)),
    color: int | None = None,
    radius: DpValue | None = None,
    elevation: int = 0,
    glass: bool = False,
    title: str | None = None,
    subtitle: str | None = None,
    on_click: Callable[[], None] | None = None,
    selected: bool = False,
    accessibility_label: str | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode | _ContainerScope:
    return _container("OutlinedCard", locals())


def OutlinedTextField(
    value: str = '',
    on_value_change: Callable[[str], None] | None = None,
    *,
    modifier: Modifier | None = None,
    shape: Shape | None = None,
    enabled: bool = True,
    label: str | None = None,
    placeholder: str = '',
    error: str | None = None,
    read_only: bool = False,
    on_submit: Callable[[str], None] | None = None,
    field_options: TextFieldOptions | None = None,
    decoration: FieldDecoration | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("OutlinedTextField", locals())


def PermanentNavigationDrawer(
    items: Sequence[NavigationItem | str] = (),
    selected: str | int | None = None,
    on_select: Callable[[NavigationItem], None] | None = None,
    *,
    modifier: Modifier | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("PermanentNavigationDrawer", locals())


def PlainTooltip(
    text: str = '',
    *,
    modifier: Modifier | None = None,
    title: str | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("PlainTooltip", locals())


def PrimaryTabRow(
    items: Sequence[str | TabItem] = (),
    selected: int = 0,
    on_selected_change: Callable[[int], None] | None = None,
    *,
    modifier: Modifier | None = None,
    scrollable: bool = False,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("PrimaryTabRow", locals())


def RadioButton(
    selected: bool = False,
    on_click: Callable[[], None] | None = None,
    *,
    modifier: Modifier | None = None,
    enabled: bool = True,
    label: str = '',
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("RadioButton", locals())


def RangeSlider(
    start: float = 0,
    end: float = 100,
    on_value_change: Callable[[float, float], None] | None = None,
    *,
    modifier: Modifier | None = None,
    enabled: bool = True,
    minimum: float = 0,
    maximum: float = 100,
    step: float | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("RangeSlider", locals())


def RichTooltip(
    title: str = '',
    *,
    modifier: Modifier | None = None,
    text: str = '',
    action_label: str | None = None,
    on_action: Callable[[], None] | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("RichTooltip", locals())


def Row(
    *children: Content,
    modifier: Modifier | None = None,
    horizontalArrangement: MainAxisAlignment | SpacedArrangement = Arrangement.spacedBy("8dp"),
    verticalAlignment: Axis = Alignment.CenterVertically,
    flexWrap: bool = False,
    wrapSpacing: DpValue = dp(0),
    content: Content | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode | _ContainerScope:
    return _container("Row", locals())


def Scaffold(
    content: Content | None = None,
    *,
    modifier: Modifier | None = None,
    top_bar: Content | None = None,
    bottom_bar: Content | None = None,
    drawer: Content | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("Scaffold", locals())


def ScrollField(
    value: str | int | float = 0,
    on_value_change: Callable[[str | int | float], None] | None = None,
    *,
    modifier: Modifier | None = None,
    options: Sequence[str | int | float] = (),
    mode: str = 'scroll',
    label: str | None = None,
    minimum: float | None = None,
    maximum: float | None = None,
    step: float = 1,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("ScrollField", locals())


def SearchBar(
    value: str = '',
    on_value_change: Callable[[str], None] | None = None,
    *,
    modifier: Modifier | None = None,
    shape: Shape | None = None,
    enabled: bool = True,
    label: str | None = 'Search',
    placeholder: str = 'Search',
    error: str | None = None,
    read_only: bool = False,
    on_submit: Callable[[str], None] | None = None,
    field_options: TextFieldOptions | None = None,
    decoration: FieldDecoration | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("SearchBar", locals())


def SecondaryTabRow(
    items: Sequence[str | TabItem] = (),
    selected: int = 0,
    on_selected_change: Callable[[int], None] | None = None,
    *,
    modifier: Modifier | None = None,
    scrollable: bool = False,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("SecondaryTabRow", locals())


def SegmentedButton(
    value: str | tuple[str, ...] | None = None,
    on_value_change: Callable[[str | tuple[str, ...]], None] | None = None,
    *,
    modifier: Modifier | None = None,
    enabled: bool = True,
    options: Sequence[str] = (),
    multiple: bool = False,
    expand: bool = False,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("SegmentedButton", locals())


def Slider(
    value: float = 0,
    on_value_change: Callable[[float], None] | None = None,
    *,
    modifier: Modifier | None = None,
    enabled: bool = True,
    minimum: float = 0,
    maximum: float = 100,
    step: float | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("Slider", locals())


def Snackbar(
    message: str = '',
    *,
    modifier: Modifier | None = None,
    action_label: str | None = None,
    on_action: Callable[[], None] | None = None,
    icon: str | None = None,
    title: str | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("Snackbar", locals())


def SnackbarHost(
    snackbar: Content | None = None,
    *,
    modifier: Modifier | None = None,
    content: Content | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("SnackbarHost", locals())


def Spacer(
    *,
    modifier: Modifier | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("Spacer", locals())


def Surface(
    content: Content | None = None,
    *,
    modifier: Modifier | None = None,
    shape: Shape | None = None,
    content_padding: PaddingValues = PaddingValues.all(dp(16)),
    color: int | None = None,
    radius: DpValue | None = None,
    outlined: bool = False,
    elevation: int = 0,
    glass: bool = False,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode | _ContainerScope:
    return _container("Surface", locals())


def SuggestionChip(
    on_click: Callable[[], None] | None = None,
    label: str = '',
    *,
    modifier: Modifier | None = None,
    enabled: bool = True,
    selected: bool = False,
    leading_icon: str | None = None,
    trailing_icon: str | None = None,
    on_remove: Callable[[], None] | None = None,
    elevated: bool = False,
    shape: str = 'pill',
    show_checkmark: bool = False,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("SuggestionChip", locals())


def Switch(
    checked: bool = False,
    on_checked_change: Callable[[bool], None] | None = None,
    *,
    modifier: Modifier | None = None,
    enabled: bool = True,
    label: str,
    show_icon: bool = False,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("Switch", locals())


def TabRow(
    items: Sequence[str | TabItem] = (),
    selected: int = 0,
    on_selected_change: Callable[[int], None] | None = None,
    *,
    modifier: Modifier | None = None,
    scrollable: bool = False,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("TabRow", locals())


def Text(
    text: str,
    *,
    modifier: Modifier | None = None,
    role: str | None = None,
    color: int | None = None,
    size: SpValue | None = None,
    font_weight: str | None = None,
    align: str = 'start',
    wrap: bool = True,
    letter_spacing: SpValue | None = None,
    line_height: SpValue | None = None,
    max_lines: int | None = None,
    font_family: str | None = None,
    truncate: bool = False,
    selectable: bool = False,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("Text", locals())


def TextArea(
    value: str = "",
    on_value_change: Callable[[str], None] | None = None,
    *,
    modifier: Modifier | None = None,
    shape: Shape | None = None,
    rows: int = 4,
    enabled: bool = True,
    label: str | None = None,
    placeholder: str = "",
    error: str | None = None,
    read_only: bool = False,
    on_submit: Callable[[str], None] | None = None,
    field_options: TextFieldOptions | None = None,
    decoration: FieldDecoration | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    """Multiline input. Rows set intrinsic height and Modifier controls layout."""
    return _emit("TextArea", locals())


def TextField(
    value: str = '',
    on_value_change: Callable[[str], None] | None = None,
    *,
    modifier: Modifier | None = None,
    shape: Shape | None = None,
    enabled: bool = True,
    label: str | None = None,
    placeholder: str = '',
    error: str | None = None,
    read_only: bool = False,
    on_submit: Callable[[str], None] | None = None,
    field_options: TextFieldOptions | None = None,
    decoration: FieldDecoration | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("TextField", locals())


def TimePicker(
    hour: int = 9,
    minute: int = 30,
    on_value_change: Callable[[int, int], None] | None = None,
    *,
    modifier: Modifier | None = None,
    title: str = 'Time',
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("TimePicker", locals())


def Tooltip(
    text: str = '',
    *,
    modifier: Modifier | None = None,
    title: str | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("Tooltip", locals())


def TopAppBar(
    title: str,
    *,
    modifier: Modifier | None = None,
    leading: Content | None = None,
    actions: Sequence[Content] | Callable[[], object] = (),
    prominent: bool = False,
    glass: bool = False,
    elevation: int = 0,
    draggable: bool = False,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("TopAppBar", locals())


def TriStateCheckbox(
    checked: bool | None = False,
    on_checked_change: Callable[[bool | None], None] | None = None,
    *,
    modifier: Modifier | None = None,
    enabled: bool = True,
    label: str,
    indeterminate: bool = False,
    description: str | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("TriStateCheckbox", locals())


def VerticalDivider(
    *,
    modifier: Modifier | None = None,
    inset: DpValue = dp(0),
    color: int | None = None,
    thickness: DpValue | None = None,
    key: str | None = None,
    theme: NativeTheme | None = None,
) -> LayoutNode:
    return _emit("VerticalDivider", locals())
