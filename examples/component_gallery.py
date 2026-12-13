"""Browse the complete YUKTARA component inventory and live core examples.

Run after installing the app dependencies:
    python examples/component_gallery.py

The inventory chips make planned and specialized component families visible
in one place. The opening sections use live YUKTARA components and controls.
"""
from __future__ import annotations

from datetime import date
import inspect
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from component import (
    ActionCard,
    AlertDialog,
    AppBar,
    AudioPlayer,
    Avatar,
    AvatarGroup,
    Badge,
    Banner,
    BarChart,
    BottomSheet,
    Breadcrumbs,
    Button,
    Calendar,
    CandlestickChart,
    Card,
    Carousel,
    ChartCard,
    Checkbox,
    Chip,
    CircularProgressIndicator,
    ColorPicker,
    Component,
    CoverImage,
    DisclosureGroup,
    DonutChart,
    DownloadProgress,
    Dropdown,
    ElevatedCard,
    ExpandableCard,
    FilterChip,
    FloatingActionButton,
    GaugeChart,
    GlassCard,
    GroupBox,
    GroupedList,
    IconButton,
    Image,
    InputChip,
    KeyValueList,
    LineChart,
    ListTile,
    MediaCard,
    MetricCard,
    NavigationBar,
    NavigationItem,
    NumberField,
    OTPField,
    Pagination,
    ProductCard,
    ProfileCard,
    ProgressBar,
    RadioButton,
    RatingBar,
    SearchBar,
    SecureField,
    SegmentedControl,
    Shimmer,
    Sidebar,
    Skeleton,
    Slider,
    Snackbar,
    Sparkline,
    SplitButton,
    SplitPane,
    Spotlight,
    StatusIndicator,
    StepProgress,
    Stepper,
    SuggestionChip,
    Switch,
    TabItem,
    Table,
    Tabs,
    Text,
    TextArea,
    TextField,
    Thumbnail,
    TimePicker,
    Timer,
    Toast,
    ToggleButton,
    Tooltip,
    TriStateCheckbox,
)
import component as component_api
from component.catalog import CatalogComponent
from compose.runtime import NativeRuntime
from core.theme import NativeTheme
from integrations import SDL3Window, renderer_frame
from layout import Alignment, Insets, LayoutNode, MainAxisAlignment
from rendering import RenderSize, SkiaRenderer

WINDOW_WIDTH, WINDOW_HEIGHT = 1440, 960
_DEFAULT_THEME = NativeTheme()
CANVAS = _DEFAULT_THEME.background
PANEL = _DEFAULT_THEME.surface
INK = _DEFAULT_THEME.foreground
MUTED = _DEFAULT_THEME.muted
ACCENT = _DEFAULT_THEME.primary
OUTLINE = _DEFAULT_THEME.outline_variant
LOGO_SVG = (PROJECT_ROOT / "src" / "assets" / "logos" / "company-logo.svg").read_text(encoding="utf-8")


def _text(
    text: str,
    *,
    role: str = "body",
    color: int | None = None,
    weight: str = "normal",
    theme: NativeTheme = _DEFAULT_THEME,
) -> LayoutNode:
    return Text(
        text,
        role=role,
        color=theme.foreground if color is None else color,
        weight=weight,
        wrap=False,
        theme=theme,
    ).build()


def _company_logo(width: float = 42, height: float = 38) -> LayoutNode:
    node = LayoutNode.box(
        width=width,
        height=height,
        accessibility_role="image",
        accessibility_label="Yuktara Technologies",
        accessibility_hidden=False,
    )
    node.paint_callback = lambda renderer, target: renderer.draw_svg(
        LOGO_SVG,
        target.bounds.x,
        target.bounds.y,
        target.bounds.width,
        target.bounds.height,
        color=0xFF635BFF,
    )
    return node


def _company_brand(theme: NativeTheme) -> LayoutNode:
    wordmark = LayoutNode.column(
        Text(
            "YUKTARA",
            role="label",
            color=theme.foreground,
            weight="bold",
            wrap=False,
            theme=theme,
        ).build(),
        Text(
            "TECHNOLOGIES",
            role="caption",
            color=theme.muted,
            weight="semibold",
            wrap=False,
            theme=theme,
        ).build(),
        spacing=0,
    )
    return LayoutNode.row(
        _company_logo(),
        wordmark,
        spacing=8,
        cross_align=Alignment.CENTER,
        accessibility_role="toolbar",
        accessibility_label="Yuktara Technologies",
    )


# This inventory follows the 20-category Compose-inspired roadmap. Specialized
# platform services are listed here as discoverable API targets; they do not
# imply that the host operating system has supplied a native service.
CATEGORIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("01 · Basic components", ("Text", "Icon", "Image", "AsyncImage", "Spacer", "Divider", "VerticalDivider", "Surface", "Box", "Row", "Column", "Stack", "FlowRow", "FlowColumn", "AspectRatio", "ConstraintLayout")),
    ("02 · Buttons and actions", ("Button", "IconButton", "ToggleButton", "FloatingActionButton", "SegmentedButton", "SplitButton", "LoadingButton", "LinkButton", "CloseButton", "BackButton", "OverflowButton", "MediaButton", "ButtonGroup", "ExpandButton")),
    ("03 · Selection controls", ("Checkbox", "TriStateCheckbox", "RadioButton", "RadioGroup", "Switch", "Toggle", "Chip", "ChoiceChip", "FilterChip", "InputChip", "SuggestionChip", "SelectableCard", "SegmentedControl", "SelectionGroup", "MultiSelect")),
    ("04 · Text input and forms", ("TextField", "OutlinedTextField", "BasicTextField", "PasswordField", "SearchField", "NumberField", "EmailField", "PhoneField", "MultilineField", "OTPField", "CodeField", "URLField", "DateInput", "TimeInput", "FormField", "FormGroup", "InputAccessory", "CharacterCounter", "ValidationMessage", "HelperText")),
    ("05 · Navigation", ("TopAppBar", "BottomAppBar", "NavigationBar", "NavigationRail", "NavigationDrawer", "NavigationItem", "Tabs", "TabItem", "Breadcrumbs", "NavigationMenu", "DropdownMenu", "DropdownMenuItem", "ContextMenu", "Pagination", "Stepper", "BackNavigation", "NavigationHost")),
    ("06 · Cards and containers", ("Card", "GlassCard", "ElevatedCard", "InteractiveCard", "ExpandableCard", "ProfileCard", "MediaCard", "ProductCard", "StatisticsCard", "ChartCard", "ListCard", "ActionCard", "Container", "Panel", "Well", "GroupBox", "Banner")),
    ("07 · Dialogs and overlays", ("Dialog", "AlertDialog", "ConfirmationDialog", "BottomSheet", "SideSheet", "Modal", "Popup", "Popover", "Tooltip", "Snackbar", "Toast", "DropdownPopup", "ContextPopup", "Scrim", "Spotlight", "CoachMark")),
    ("08 · Progress and loading", ("CircularProgressIndicator", "LinearProgressIndicator", "ProgressBar", "ProgressRing", "StepProgress", "Skeleton", "Shimmer", "LoadingIndicator", "Spinner", "PullToRefresh", "DownloadProgress", "UploadProgress")),
    ("09 · Lists and grids", ("LazyColumn", "LazyRow", "LazyVerticalGrid", "LazyHorizontalGrid", "LazyStaggeredGrid", "ListItem", "ListTile", "SelectableListItem", "SwipeableListItem", "ReorderableList", "ExpandableList", "GroupedList", "GridItem", "MasonryGrid", "Carousel", "Gallery", "EmptyState", "ErrorState")),
    ("10 · Date and time", ("DatePicker", "DateRangePicker", "DatePickerDialog", "TimePicker", "TimeInput", "Calendar", "CalendarDay", "CalendarHeader", "WeekPicker", "MonthPicker", "YearPicker", "DateRangeField", "Countdown", "Timer")),
    ("11 · Sliders and value controls", ("Slider", "RangeSlider", "VerticalSlider", "VolumeSlider", "BrightnessSlider", "Stepper", "NumberPicker", "WheelPicker", "ColorPicker", "RatingBar", "RatingIndicator", "Dial")),
    ("12 · Badges, indicators and status", ("Badge", "DotBadge", "CountBadge", "StatusBadge", "StatusIndicator", "AvatarBadge", "NotificationIndicator", "Tag", "Label", "Pill", "Ribbon", "TimelineIndicator")),
    ("13 · Images, avatars and media", ("Avatar", "AvatarGroup", "Image", "ImageViewer", "ImageGallery", "ImageCarousel", "VideoPlayer", "AudioPlayer", "MediaControls", "Thumbnail", "CoverImage", "QRCode", "Barcode", "MapView")),
    ("14 · Charts and visualization", ("LineChart", "AreaChart", "BarChart", "StackedBarChart", "PieChart", "DonutChart", "RadarChart", "ScatterChart", "BubbleChart", "CandlestickChart", "Sparkline", "GaugeChart", "ProgressChart", "ChartLegend", "ChartTooltip", "Axis", "GridLines", "Crosshair")),
    ("15 · Tables and data display", ("Table", "DataTable", "TableRow", "TableCell", "TableHeader", "TableFooter", "TreeTable", "KeyValueList", "DescriptionList", "Stat", "StatGroup", "DataGrid", "SortControl", "FilterControl")),
    ("16 · Gestures and interaction", ("SwipeToDismiss", "SwipeToReveal", "Draggable", "DragHandle", "Reorderable", "PullToRefresh", "Zoomable", "ScrollContainer", "HorizontalPager", "VerticalPager", "SwipeablePager", "Dismissible", "TouchTarget", "Hoverable", "Focusable")),
    ("17 · Layout and adaptive", ("Scaffold", "BoxWithConstraints", "ConstraintLayout", "FlowRow", "FlowColumn", "SplitPane", "SupportingPane", "ListDetailPane", "AdaptiveNavigation", "WindowInsets", "SafeArea", "ResponsiveGrid", "ResponsiveContainer", "StickyHeader", "StickyFooter")),
    ("18 · Animation and motion", ("AnimatedVisibility", "AnimatedContent", "AnimatedContainer", "Crossfade", "ExpandTransition", "FadeTransition", "SlideTransition", "ScaleTransition", "RotationTransition", "SharedElement", "MotionLayout", "Lottie", "AnimatedIcon", "Ripple", "Shimmer", "SpringAnimation", "SwipeAnimation")),
    ("19 · System and device", ("PermissionDialog", "BiometricPrompt", "ShareSheet", "FilePicker", "DocumentPicker", "CameraPreview", "CameraCapture", "LocationPicker", "SystemBars", "KeyboardController", "HapticFeedback", "ClipboardAction", "WebViewContainer", "SystemBackHandler")),
    ("20 · Accessibility and utilities", ("Semantics", "ContentDescription", "FocusManager", "FocusRequester", "KeyboardActions", "TouchTarget", "AccessibilityHeading", "LiveRegion", "HighContrastMode", "ReducedMotion", "TextScale", "RTLContainer", "HapticFeedback", "InteractionSource", "TooltipProvider", "ErrorBoundary")),
)

_API_COMPONENT_NAMES = frozenset(
    name
    for name in sorted(vars(component_api))
    if isinstance(vars(component_api)[name], type)
    and vars(component_api)[name] is not Component
    and issubclass(vars(component_api)[name], Component)
)
_listed_names: set[str] = set()
_available_categories = []
for _title, _listed in CATEGORIES:
    _names = []
    for name in _listed:
        if name in _API_COMPONENT_NAMES and name not in _listed_names:
            _names.append(name)
            _listed_names.add(name)
    if _names:
        _available_categories.append((_title, tuple(_names)))
CATEGORIES = tuple(_available_categories)
_DISCOVERED_COMPONENT_NAMES = tuple(sorted(_API_COMPONENT_NAMES - _listed_names))
if _DISCOVERED_COMPONENT_NAMES:
    CATEGORIES = (
        *CATEGORIES,
        (f"{len(CATEGORIES) + 1:02d} · Additional components", _DISCOVERED_COMPONENT_NAMES),
    )

PAGES = tuple(title for title, _names in CATEGORIES)


def _preview_argument(name: str):
    if name in {"options", "items", "children", "rows", "columns", "data",
                "values", "actions", "tabs", "segments", "choices", "entries"}:
        return ("First", "Second")
    if name == "service":
        return object()
    if name in {"on_click", "on_change", "on_submit", "on_select",
                "on_value_change", "callback", "on_dismiss", "on_action",
                "on_toggle", "on_confirm", "on_cancel", "on_open", "on_close"}:
        return lambda *_args, **_kwargs: None
    if name == "icon":
        return "check"
    if name == "name":
        return "check"
    if name in {"label", "title", "text", "placeholder", "description", "alt",
                "message", "hint", "helper_text", "caption", "headline",
                "subtitle", "role", "source"}:
        return name.replace("_", " ").title()
    if name in {"width", "height", "size", "count", "maximum", "max_value",
                "min_value", "progress", "step"}:
        return 42
    if name in {"checked", "selected", "disabled", "expanded", "loading",
                "visible", "enabled", "read_only", "required", "multiple"}:
        return False
    if name == "value":
        return 42
    return None


def _component_preview(name: str, theme: NativeTheme = _DEFAULT_THEME) -> LayoutNode:
    kind = getattr(component_api, name)
    if issubclass(kind, CatalogComponent):
        return kind(
            title=name,
            value=42,
            progress=42,
            data=(24, 48, 35, 76, 58),
            icon="check",
            width=208,
            height=112,
            on_click=lambda _event=None: None,
            theme=theme,
            key=f"catalog-{name.lower().replace(' ', '-')}"[:80],
        ).build()

    args = []
    kwargs = {"theme": theme}
    if name == "LoadingButton":
        kwargs["width"] = 72
    if name in {"SegmentedControl", "SegmentedButton"}:
        kwargs["options"] = ("First", "Second")
        kwargs["value"] = "Second"
    sig = inspect.signature(kind)
    for parameter in sig.parameters.values():
        if parameter.name == "theme":
            continue
        if parameter.default is not inspect.Parameter.empty and parameter.name != "icon":
            continue
        value = _preview_argument(parameter.name)
        if parameter.kind is inspect.Parameter.POSITIONAL_ONLY:
            args.append(value)
        else:
            kwargs[parameter.name] = value
    return kind(*args, **kwargs).build()


def _panel(title: str, *children: LayoutNode, theme: NativeTheme = _DEFAULT_THEME) -> LayoutNode:
    node = LayoutNode.column(
        _text(title, role="label", color=theme.muted, weight="semibold", theme=theme),
        LayoutNode.row(
            *children,
            spacing=12,
            flex_wrap=True,
            wrap_spacing=12,
            cross_align=Alignment.CENTER,
        ),
        spacing=12,
        padding=Insets.all(18),
        background=theme.surface,
        border_color=theme.outline_variant,
        border_width=1,
        radius=theme.radius_large,
    )
    node.shadow_elevation = 1
    return node


def _inventory_panel(title: str, names: tuple[str, ...], theme: NativeTheme = _DEFAULT_THEME) -> LayoutNode:
    previews = []
    for name in names:
        previews.append(
            LayoutNode.column(
                _text(name, role="label", theme=theme),
                LayoutNode.row(
                    _component_preview(name, theme=theme),
                    width=212,
                    height=112,
                    main_align=MainAxisAlignment.CENTER,
                    cross_align=Alignment.CENTER,
                ),
                spacing=7,
                padding=Insets.all(10),
                width=232,
                background=theme.surface_container_low,
                border_color=theme.outline_variant,
                border_width=1,
                radius=12,
            )
        )
    return LayoutNode.column(
        _text(title, role="title", theme=theme),
        _text("Live component previews", role="caption", color=theme.muted, theme=theme),
        LayoutNode.row(*previews, spacing=10, flex_wrap=True,
                       wrap_spacing=10, cross_align=Alignment.STRETCH),
        spacing=12,
        padding=Insets.all(16),
        background=theme.surface,
        border_color=theme.outline_variant,
        border_width=1,
        radius=16,
        accessibility_role="group",
        accessibility_label=title,
    )


def build_component_gallery(
    theme: NativeTheme | None = None,
    *,
    initial_page: str = "Overview",
    window=None,
) -> LayoutNode:
    """Build the interactive multi-page YUKTARA UI Component Studio app."""
    t = theme or NativeTheme()
    from compose.composition_local import LocalOverlayManager

    app_container = LayoutNode.column(
        background=t.background,
        accessibility_role="main",
        accessibility_label="YUKTARA component studio",
    )

    def _build_with_theme(active_theme: NativeTheme, active_page: str) -> None:
        cur_t = active_theme
        feedback = _text(
            "Ready — interact with any control, search components, or switch pages.",
            role="caption",
            color=cur_t.muted,
            theme=cur_t,
        )

        def update_feedback(message: str) -> None:
            feedback.text = message

        def _open_alert() -> None:
            overlays = LocalOverlayManager.current
            if overlays is None:
                update_feedback("Alert triggered (no active overlay host).")
                return
            handle_box: list[Any] = [None]

            def _close(reason: str) -> None:
                if handle_box[0] is not None:
                    overlays.dismiss(handle_box[0], reason=reason)
                    handle_box[0] = None

            dialog = AlertDialog(
                title="Delete Workspace?",
                subtitle="This removes cached previews. Component source files remain untouched.",
                destructive=True,
                confirm_label="Delete",
                cancel_label="Cancel",
                on_confirm=lambda _e=None: (_close("confirm"), update_feedback("Dialog confirmed.")),
                on_cancel=lambda _e=None: (_close("cancel"), update_feedback("Dialog cancelled.")),
                theme=cur_t,
            ).build()
            handle_box[0] = overlays.show_dialog(dialog)
            update_feedback("Opened AlertDialog overlay.")

        def _open_sheet() -> None:
            overlays = LocalOverlayManager.current
            if overlays is None:
                update_feedback("Sheet triggered (no active overlay host).")
                return
            handle_box: list[Any] = [None]

            def _close() -> None:
                if handle_box[0] is not None:
                    overlays.dismiss(handle_box[0], reason="dismiss")
                    handle_box[0] = None

            sheet = BottomSheet(
                title="Quick Share",
                content=LayoutNode.column(
                    Text("Share Yuktara UI presets or export theme tokens.", role="body-small", color=cur_t.muted, theme=cur_t).build(),
                    LayoutNode.row(
                        Button("Copy Tokens", variant="filled", icon="check", on_click=lambda _e=None: (_close(), update_feedback("Tokens copied.")), theme=cur_t).build(),
                        Button("Close", variant="plain", on_click=lambda _e=None: (_close(), update_feedback("Sheet closed.")), theme=cur_t).build(),
                        spacing=10,
                    ),
                    spacing=12,
                ),
                theme=cur_t,
            ).build()
            handle_box[0] = overlays.show(sheet, kind="custom", placement="bottom", modal=True)
            update_feedback("Opened BottomSheet overlay.")

        def _show_toast(message: str = "Copied to clipboard") -> None:
            overlays = LocalOverlayManager.current
            if overlays is None:
                update_feedback(f"Toast: {message}")
                return
            overlays.show_toast(
                Toast(message, icon="circle-check", theme=cur_t).build(),
                duration_ms=2200,
            )
            update_feedback(f"Toast shown: {message}")

        def _open_spotlight() -> None:
            overlays = LocalOverlayManager.current
            if overlays is None:
                update_feedback("Spotlight triggered (no active overlay host).")
                return
            handle_box: list[Any] = [None]

            def _close_spotlight() -> None:
                if handle_box[0] is not None:
                    overlays.dismiss(handle_box[0], reason="selected")
                    handle_box[0] = None

            palette = Spotlight(
                commands=(
                    ("Overview", "Jump to page", "house", lambda: (_close_spotlight(), _navigate("Overview"))),
                    ("Buttons & Actions", "Jump to page", "check", lambda: (_close_spotlight(), _navigate("Buttons & Actions"))),
                    ("Selection & Sliders", "Jump to page", "activity", lambda: (_close_spotlight(), _navigate("Selection & Sliders"))),
                    ("Inputs & Forms", "Jump to page", "file-text", lambda: (_close_spotlight(), _navigate("Inputs & Forms"))),
                    ("Navigation & Cards", "Jump to page", "layout-grid", lambda: (_close_spotlight(), _navigate("Navigation & Cards"))),
                    ("Data, Charts & Media", "Jump to page", "folder", lambda: (_close_spotlight(), _navigate("Data, Charts & Media"))),
                    ("Switch Theme", "Appearance", "settings", lambda: (_close_spotlight(), _switch_theme("light" if cur_t.is_dark else "dark"))),
                    ("Show Toast", "Action", "bell", lambda: (_close_spotlight(), _show_toast("Spotlight action triggered!"))),
                ),
                theme=cur_t,
            ).build()
            handle_box[0] = overlays.show_dialog(palette)
            update_feedback("Opened Spotlight command palette.")

        # --- Page Builders ---
        def _page_overview() -> list[LayoutNode]:
            hero = _panel(
                "01 · Welcome to YUKTARA UI Studio",
                LayoutNode.column(
                    Text("APPLE HIG + LIQUID GLASS", role="overline", color=cur_t.primary, weight="semibold", theme=cur_t).build(),
                    Text("Make every interaction feel crisp and unmistakable.", role="h3", weight="bold", theme=cur_t).build(),
                    Text("Optical tracking, concentric corner radii, keyboard-only gradient focus rings, and spring physics.", role="body", color=cur_t.muted, theme=cur_t).build(),
                    LayoutNode.row(
                        Avatar(name="Ada Lovelace", status="online", size=44, theme=cur_t).build(),
                        Avatar(name="Alan Turing", status="busy", size=44, theme=cur_t).build(),
                        AvatarGroup(("Ada Lovelace", "Alan Turing", "Grace Hopper", "Linus Torvalds", "Tim Berners-Lee"), theme=cur_t).build(),
                        Badge("v3.3", variant="primary", theme=cur_t).build(),
                        StatusIndicator("Synced", variant="success", theme=cur_t).build(),
                        Badge("Beta", variant="warning", dot=True, theme=cur_t).build(),
                        spacing=12, flex_wrap=True, wrap_spacing=10, cross_align=Alignment.CENTER,
                    ),
                    spacing=8,
                ),
                theme=cur_t,
            )
            m1 = MetricCard("Components", str(len(_API_COMPONENT_NAMES)), delta="20 families", subtitle="Ready to use", theme=cur_t).build()
            m2 = MetricCard("Frame Budget", "< 100 ms", delta="Skia CPU", subtitle="Doherty threshold", theme=cur_t).build()
            m1.weight = 1
            m2.weight = 1
            quick_stats = _panel(
                "Quick Metrics & Playground",
                LayoutNode.column(
                    LayoutNode.row(
                        m1,
                        m2,
                        spacing=14,
                        cross_align=Alignment.STRETCH,
                    ),
                    LayoutNode.row(
                        Button("Show Toast", variant="filled", icon="check", on_click=lambda _e=None: _show_toast("Workspace synced!"), theme=cur_t).build(),
                        Button("Open Dialog", variant="tinted", on_click=lambda _e=None: _open_alert(), theme=cur_t).build(),
                        Button("Open Sheet", variant="glass", on_click=lambda _e=None: _open_sheet(), theme=cur_t).build(),
                        Switch("Liquid Glass", checked=True, show_icon=True, on_change=lambda v: update_feedback(f"Liquid Glass {'on' if v else 'off'}."), theme=cur_t).build(),
                        Slider(value=68, width=180, on_change=lambda v: update_feedback(f"Slider: {round(v)}%"), theme=cur_t).build(),
                        Dropdown(("Apple HIG", "Material 3", "Yuktara Clarity"), value="Yuktara Clarity", on_change=lambda v: update_feedback(f"Design: {v}"), theme=cur_t).build(),
                        spacing=12, flex_wrap=True, wrap_spacing=10, cross_align=Alignment.CENTER,
                    ),
                    spacing=14,
                ),
                theme=cur_t,
            )
            glass_backdrop = LayoutNode.box(
                width=580,
                height=128,
                radius=cur_t.radius_large,
            )
            glass_backdrop.paint_callback = lambda r, target, colors=(cur_t.primary, 0xFF5856D6, 0xFFAF52DE): (
                r.draw_linear_gradient_rect(
                    target.bounds.x, target.bounds.y, target.bounds.width, target.bounds.height,
                    colors, radius=target.radius,
                )
            )
            glass_overlay = LayoutNode.row(
                GlassCard(
                    title="Liquid Glass",
                    subtitle="Two-pass blur + specular rim",
                    theme=cur_t,
                ).build(),
                Button("Glass Action", variant="glass", icon="check", on_click=lambda _e=None: _show_toast("Liquid Glass active!"), theme=cur_t).build(),
                IconButton("bell", "Alerts", variant="glass", on_click=lambda _e=None: update_feedback("Glass IconButton clicked."), theme=cur_t).build(),
                spacing=12,
                padding=Insets.all(14),
                cross_align=Alignment.CENTER,
            )
            glass_stage = LayoutNode.stack(
                glass_backdrop,
                glass_overlay,
                align=Alignment.CENTER,
                radius=cur_t.radius_large,
            )
            glass_showcase = _panel(
                "02 · Live Liquid Glass Refraction",
                glass_stage,
                theme=cur_t,
            )
            return [hero, glass_showcase, quick_stats]

        def _page_buttons() -> list[LayoutNode]:
            return [
                _panel(
                    "Button Variants & Roles (Apple HIG + M3 Expressive)",
                    LayoutNode.row(
                        Button("Filled", variant="filled", icon="check", on_click=lambda _e=None: update_feedback("Filled clicked."), theme=cur_t).build(),
                        Button("Elevated", variant="elevated", on_click=lambda _e=None: update_feedback("Elevated clicked."), theme=cur_t).build(),
                        Button("Tinted", variant="tinted", on_click=lambda _e=None: update_feedback("Tinted clicked."), theme=cur_t).build(),
                        Button("Outlined", variant="outlined", on_click=lambda _e=None: update_feedback("Outlined clicked."), theme=cur_t).build(),
                        Button("Plain", variant="plain", on_click=lambda _e=None: update_feedback("Plain clicked."), theme=cur_t).build(),
                        Button("Glass", variant="glass", on_click=lambda _e=None: update_feedback("Glass clicked."), theme=cur_t).build(),
                        Button("Gradient", variant="gradient", icon="check", on_click=lambda _e=None: update_feedback("Gradient clicked."), theme=cur_t).build(),
                        Button("Delete", variant="filled", role="destructive", icon="trash", on_click=lambda _e=None: _open_alert(), theme=cur_t).build(),
                        Button("Cancel", variant="plain", role="cancel", on_click=lambda _e=None: update_feedback("Cancel role triggered."), theme=cur_t).build(),
                        spacing=10, flex_wrap=True, wrap_spacing=10, cross_align=Alignment.CENTER,
                    ),
                    theme=cur_t,
                ),
                _panel(
                    "Sizes, IconButtons & Grouped Actions",
                    LayoutNode.row(
                        Button("XS", size="xs", theme=cur_t).build(),
                        Button("Small", size="small", theme=cur_t).build(),
                        Button("Medium", size="medium", theme=cur_t).build(),
                        Button("Large", size="large", theme=cur_t).build(),
                        IconButton("settings", "Settings", variant="tonal", on_click=lambda _e=None: update_feedback("Tonal IconButton clicked."), theme=cur_t).build(),
                        IconButton("bell", "Alerts", variant="glass", on_click=lambda _e=None: update_feedback("Glass IconButton clicked."), theme=cur_t).build(),
                        IconButton("check", "Pin", variant="outlined", on_selected_change=lambda v: update_feedback(f"IconButton pinned: {v}"), theme=cur_t).build(),
                        FloatingActionButton("Add", icon="plus", size="regular", on_click=lambda _e=None: _show_toast("Created new item"), theme=cur_t).build(),
                        SplitButton(
                            "Save",
                            icon="save",
                            variant="primary",
                            on_click=lambda _e=None: _show_toast("Saved."),
                            on_menu_click=lambda _e=None: update_feedback("Save options opened."),
                            menu_items=(
                                ("Save a Copy", lambda _e=None: update_feedback("Saved a copy.")),
                                ("Export as PDF", lambda _e=None: update_feedback("Exported as PDF.")),
                                ("Export as PNG", lambda _e=None: update_feedback("Exported as PNG.")),
                            ),
                            theme=cur_t,
                        ).build(),
                        ToggleButton("Pin", selected=True, on_change=lambda v: update_feedback(f"Pinned: {v}"), theme=cur_t).build(),
                        SegmentedControl(("Day", "Week"), value="Week", on_change=lambda value: update_feedback(f"Range: {value}"), theme=cur_t).build(),
                        spacing=10, flex_wrap=True, wrap_spacing=10, cross_align=Alignment.CENTER,
                    ),
                    theme=cur_t,
                ),
            ]

        def _page_selection() -> list[LayoutNode]:
            return [
                _panel(
                    "Toggles, Checkboxes & Segmented Controls",
                    LayoutNode.row(
                        Switch("Liquid Glass", checked=True, show_icon=True, on_change=lambda v: update_feedback(f"Liquid Glass {'on' if v else 'off'}."), theme=cur_t).build(),
                        Checkbox("Remember me", checked=True, on_change=lambda v: update_feedback(f"Remember me {'checked' if v else 'unchecked'}."), theme=cur_t).build(),
                        TriStateCheckbox("Select all", checked=None, description="3 of 5 selected", theme=cur_t).build(),
                        RadioButton("Primary", selected=True, theme=cur_t).build(),
                        SegmentedControl(("Overview", "Specs", "Tokens"), value="Overview", on_change=lambda v: update_feedback(f"Segment: {v}"), theme=cur_t).build(),
                        spacing=14, flex_wrap=True, wrap_spacing=10, cross_align=Alignment.CENTER,
                    ),
                    theme=cur_t,
                ),
                _panel(
                    "Chips, Sliders, Steppers & Dropdowns",
                    LayoutNode.row(
                        Chip("Assist", leading_icon="settings", elevated=True, theme=cur_t).build(),
                        FilterChip("Active", selected=True, theme=cur_t).build(),
                        InputChip("Yuktara UI", on_remove=lambda: update_feedback("Chip removed."), theme=cur_t).build(),
                        SuggestionChip("Try Light Mode" if cur_t.is_dark else "Try Dark Mode", on_click=lambda _e=None: _switch_theme("light" if cur_t.is_dark else "dark"), theme=cur_t).build(),
                        Stepper(value=4, minimum=0, maximum=10, on_change=lambda v: update_feedback(f"Stepper: {v:g}"), theme=cur_t).build(),
                        Slider(value=68, width=200, on_change=lambda v: update_feedback(f"Slider: {round(v)}%"), theme=cur_t).build(),
                        RatingBar(value=4, on_change=lambda v: update_feedback(f"Rated {int(v)}/5"), theme=cur_t).build(),
                        Dropdown(("Apple HIG", "Material 3", "Yuktara Clarity"), value="Yuktara Clarity", label="Design System", helper_text="Opens Liquid Glass menu", on_change=lambda v: update_feedback(f"Design: {v}"), theme=cur_t).build(),
                        spacing=12, flex_wrap=True, wrap_spacing=10, cross_align=Alignment.CENTER,
                    ),
                    theme=cur_t,
                ),
            ]

        def _page_inputs() -> list[LayoutNode]:
            return [
                _panel(
                    "Apple Input Field Anatomy",
                    LayoutNode.row(
                        TextField(label="Full name", required=True, placeholder="Ada Lovelace", helper_text="As shown on your ID", max_length=40, show_counter=True, on_change=lambda _v: update_feedback("Name updated."), theme=cur_t).build(),
                        TextField(label="Billing amount", prefix="$", suffix="USD", value="1250.00", optional_text="Optional", theme=cur_t).build(),
                        TextField(label="Username", value="yuktara", success="Available", variant="filled", theme=cur_t).build(),
                        TextField(label="Email", value="invalid@", error="Enter a valid domain", leading_icon="info", theme=cur_t).build(),
                        SecureField(label="Password", value="hunter2", theme=cur_t).build(),
                        OTPField(value="482910", theme=cur_t).build(),
                        NumberField(prefix="$", value="99.50", theme=cur_t).build(),
                        TextArea(label="Notes", placeholder="Apple macOS Sequoia multiline field...", rows=3, theme=cur_t).build(),
                        spacing=14, flex_wrap=True, wrap_spacing=12,
                    ),
                    theme=cur_t,
                ),
            ]

        def _page_navigation_cards() -> list[LayoutNode]:
            return [
                _panel(
                    "Navigation Bars, Tabs & Breadcrumbs",
                    LayoutNode.column(
                        NavigationBar((NavigationItem("Home", icon="house"), NavigationItem("Explore", icon="search"), NavigationItem("Settings", icon="settings")), selected=0, glass=True, theme=cur_t).build(),
                        LayoutNode.row(
                            Tabs((TabItem("Design", icon="layout-grid", badge=3), TabItem("Motion"), TabItem("Tokens")), selected=0, theme=cur_t).build(),
                            Tabs(("All", "Active", "Archived"), selected=1, variant="pill", theme=cur_t).build(),
                            Breadcrumbs(("Workspace", "Yuktara UI", "Studio"), theme=cur_t).build(),
                            Pagination(current=2, total=4, theme=cur_t).build(),
                            spacing=16, flex_wrap=True, wrap_spacing=10, cross_align=Alignment.CENTER,
                        ),
                        spacing=12,
                    ),
                    theme=cur_t,
                ),
                _panel(
                    "Cards, Lists & Liquid Glass Surfaces",
                    LayoutNode.column(
                        LayoutNode.row(
                            ProfileCard(name="Ada Lovelace", role="Principal Architect", bio="Designing fluid Apple-grade native interfaces.", on_action=lambda _e=None: update_feedback("Followed Ada."), theme=cur_t).build(),
                            MediaCard(title="Spatial Audio", subtitle="Dolby Atmos · 3:42", on_play=lambda _e=None: update_feedback("Playing Spatial Audio."), theme=cur_t).build(),
                            ProductCard(title="Studio Display", price="$1,599", on_action=lambda _e=None: update_feedback("Added Studio Display."), theme=cur_t).build(),
                            ActionCard(title="Cloud Sync", subtitle="iCloud Drive active", on_action=lambda _e=None: update_feedback("Sync opened."), theme=cur_t).build(),
                            ExpandableCard(title="Release Notes", subtitle="Tap to expand", expanded=False, theme=cur_t).build(),
                            ChartCard(title="Frame Budget", value="12.4 ms", theme=cur_t).build(),
                            spacing=12, flex_wrap=True, wrap_spacing=12,
                        ),
                        LayoutNode.row(
                            ElevatedCard(title="Elevated Card", subtitle="Ambient + key shadow elevation", theme=cur_t).build(),
                            GlassCard(title="Liquid Glass Card", subtitle="Backdrop blur + specular border", theme=cur_t).build(),
                            Card(title="Selected Card", subtitle="Active ring + primary tint", selected=True, on_click=lambda _e=None: update_feedback("Card selected."), theme=cur_t).build(),
                            ListTile("Notifications", subtitle="Daily digest at 9:00 AM", trailing=Badge("12", variant="primary", theme=cur_t), on_click=lambda _e=None: update_feedback("ListTile clicked."), theme=cur_t).build(),
                            GroupBox("Preferences", children=(ListTile("Haptics", subtitle="System feedback", theme=cur_t),), theme=cur_t).build(),
                            GroupedList((ListTile("Wi-Fi", subtitle="Yuktara-5G", theme=cur_t), ListTile("AirDrop", subtitle="Contacts Only", theme=cur_t)), title="Connectivity", theme=cur_t).build(),
                            DisclosureGroup("Advanced Tokens", subtitle="60% corner smoothing active", badge="New", expanded=False, on_toggle=lambda ex: update_feedback(f"Disclosure {'opened' if ex else 'closed'}"), theme=cur_t).build(),
                            spacing=12, flex_wrap=True, wrap_spacing=12,
                        ),
                        Banner("Tokens Synced", subtitle="Light & dark palettes meet WCAG AA contrast.", variant="info", action_label="Inspect", theme=cur_t).build(),
                        spacing=12,
                    ),
                    theme=cur_t,
                ),
            ]

        def _page_data_charts() -> list[LayoutNode]:
            return [
                _panel(
                    "Charts & Data Visualization",
                    LayoutNode.row(
                        MetricCard("Active Users", "24,810", delta="+18.2%", subtitle="vs last 30 days", theme=cur_t).build(),
                        BarChart("Weekly Activity", theme=cur_t).build(),
                        LineChart("Latency (ms)", theme=cur_t).build(),
                        CandlestickChart("NVDA", theme=cur_t).build(),
                        DonutChart("Storage", theme=cur_t).build(),
                        GaugeChart("Health", value=84, theme=cur_t).build(),
                        Sparkline(theme=cur_t).build(),
                        spacing=12, flex_wrap=True, wrap_spacing=12, cross_align=Alignment.CENTER,
                    ),
                    theme=cur_t,
                ),
                _panel(
                    "Pickers, Progress, Tables & Media",
                    LayoutNode.row(
                        Calendar(value=date(2026, 12, 12), today=date(2026, 12, 12), theme=cur_t).build(),
                        LayoutNode.column(
                            StepProgress(("Design", "Build", "Ship"), current=1, theme=cur_t).build(),
                            ProgressBar(value=72, label="Sync progress", theme=cur_t).build(),
                            LayoutNode.row(
                                CircularProgressIndicator(value=72, theme=cur_t).build(),
                                Shimmer(width=140, height=18, theme=cur_t).build(),
                                DownloadProgress(title="yuktara-ui.whl", value=68, theme=cur_t).build(),
                                Timer(seconds=125, theme=cur_t).build(),
                                ColorPicker(theme=cur_t).build(),
                                TimePicker(hour=9, minute=30, theme=cur_t).build(),
                                Thumbnail(alt="Thumb", theme=cur_t).build(),
                                CoverImage(width=180, height=96, alt="Cover", theme=cur_t).build(),
                                AudioPlayer(on_toggle=lambda p: update_feedback("Playing audio." if p else "Paused audio."), theme=cur_t).build(),
                                Carousel(on_change=lambda idx: update_feedback(f"Carousel slide {idx + 1}"), theme=cur_t).build(),
                                spacing=12, flex_wrap=True, cross_align=Alignment.CENTER,
                            ),
                            Table(headers=("Component", "Guideline", "Status"), rows=(("Button", "Apple + M3", "Ready"), ("TextField", "UX Anatomy", "Ready"), ("GlassCard", "Liquid Glass", "Ready")), striped=True, theme=cur_t).build(),
                            KeyValueList((("Renderer", "Skia CPU/GPU"), ("Host", "SDL3")), theme=cur_t).build(),
                            spacing=10, weight=1,
                        ),
                        spacing=14, flex_wrap=True,
                    ),
                    theme=cur_t,
                ),
            ]

        def _page_overlays() -> list[LayoutNode]:
            return [
                _panel(
                    "Interactive Overlay Launcher",
                    LayoutNode.row(
                        Button("Open Spotlight", variant="filled", icon="search", on_click=lambda _e=None: _open_spotlight(), theme=cur_t).build(),
                        Button("Open Alert Dialog", variant="filled", role="destructive", icon="triangle-alert", on_click=lambda _e=None: _open_alert(), theme=cur_t).build(),
                        Button("Open Bottom Sheet", variant="tinted", icon="layout-grid", on_click=lambda _e=None: _open_sheet(), theme=cur_t).build(),
                        Button("Show Toast", variant="glass", icon="circle-check", on_click=lambda _e=None: _show_toast("Saved to workspace"), theme=cur_t).build(),
                        spacing=12, flex_wrap=True,
                    ),
                    theme=cur_t,
                ),
                _panel(
                    "Overlay Component Previews",
                    LayoutNode.row(
                        AlertDialog("Delete Project?", subtitle="This action cannot be undone.", destructive=True, confirm_label="Delete", theme=cur_t).build(),
                        BottomSheet(title="Quick Share", content=Text("Invite collaborators to Yuktara UI.", theme=cur_t), theme=cur_t).build(),
                        LayoutNode.column(
                            Snackbar("Changes saved", action_label="Undo", icon="check", theme=cur_t).build(),
                            Toast("Copied to clipboard", theme=cur_t).build(),
                            Tooltip("Press Ctrl+K to search", theme=cur_t).build(),
                            spacing=8,
                        ),
                        spacing=12, flex_wrap=True,
                    ),
                    theme=cur_t,
                ),
            ]

        def _page_catalog(query: str = "") -> list[LayoutNode]:
            q = query.strip().lower()
            if q:
                matches = tuple(name for name in sorted(_API_COMPONENT_NAMES) if q in name.lower())
                if not matches:
                    return [
                        _panel(
                            f"Search Results for '{query}'",
                            Text("No matching components found. Try 'Button', 'Card', 'Slider', or 'Chart'.", role="body", color=cur_t.muted, theme=cur_t).build(),
                            theme=cur_t,
                        )
                    ]
                return [_inventory_panel(f"Search Results ({len(matches)} matches)", matches[:24], theme=cur_t)]

            category_host = LayoutNode.column(
                accessibility_role="region",
                accessibility_label="Selected component family",
            )
            category_buttons: list[LayoutNode] = []

            def show_category(index: int) -> None:
                title, names = CATEGORIES[index]
                category_host.children = [_inventory_panel(title, names, theme=cur_t)]
                for btn_idx, btn in enumerate(category_buttons):
                    selected = btn_idx == index
                    btn.background = cur_t.primary if selected else cur_t.surface_container_low
                    if btn.children:
                        btn.children[0].text_color = cur_t.on_primary if selected else cur_t.foreground

            for index, (title, _names) in enumerate(CATEGORIES):
                label = title.split("·", 1)[-1].strip()
                btn = LayoutNode.box(
                    _text(label, role="caption", theme=cur_t),
                    padding=Insets.symmetric(horizontal=10, vertical=8),
                    min_height=40,
                    background=cur_t.surface_container_low,
                    radius=12,
                    accessibility_role="button",
                    accessibility_label=label,
                    on_click=lambda _e=None, i=index: show_category(i),
                )
                category_buttons.append(btn)

            show_category(0)
            category_nav = LayoutNode.row(
                *category_buttons,
                spacing=8,
                flex_wrap=True,
                wrap_spacing=8,
                cross_align=Alignment.CENTER,
            )
            return [
                _panel("20-Category Component Explorer", category_nav, theme=cur_t),
                category_host,
            ]

        page_builders = {
            "Overview": _page_overview,
            "Buttons & Actions": _page_buttons,
            "Selection & Sliders": _page_selection,
            "Inputs & Forms": _page_inputs,
            "Navigation & Cards": _page_navigation_cards,
            "Data, Charts & Media": _page_data_charts,
            "Overlays & Dialogs": _page_overlays,
            "All Components": lambda: _page_catalog(""),
        }

        content = LayoutNode.column(spacing=16, padding=Insets.all(20))
        scroll = LayoutNode.scroll(
            content,
            scroll_axis="vertical",
            accessibility_role="region",
            accessibility_label="YUKTARA component studio content",
        )
        scroll.weight = 1

        current_page = [active_page if active_page in page_builders else "Overview"]

        def _navigate(page_name: str, query: str = "") -> None:
            current_page[0] = page_name
            scroll.scroll_y = 0.0
            content.children = _page_catalog(query) if query else page_builders[page_name]()
            update_feedback(f"Search: '{query}'" if query else f"Viewing {page_name}")

        def _switch_theme(mode: str) -> None:
            next_theme = NativeTheme.dark() if mode == "dark" else NativeTheme.light()
            if window is not None:
                window.configure_native_title_bar(dark=mode == "dark")
            _build_with_theme(next_theme, current_page[0])

        search_bar = SearchBar(
            label=None,
            placeholder=f"Search {len(_API_COMPONENT_NAMES)} components...",
            width=224,
            on_change=lambda q: _navigate("All Components" if q.strip() else current_page[0], q) if q.strip() else _navigate(current_page[0]),
            theme=cur_t,
        ).build()

        sidebar = Sidebar(
            items=(
                NavigationItem("Overview", icon="house"),
                NavigationItem("Buttons & Actions", icon="check"),
                NavigationItem("Selection & Sliders", icon="activity"),
                NavigationItem("Inputs & Forms", icon="file-text"),
                NavigationItem("Navigation & Cards", icon="layout-grid"),
                NavigationItem("Data, Charts & Media", icon="folder"),
                NavigationItem("Overlays & Dialogs", icon="bell"),
                NavigationItem("All Components", icon="search", badge=len(CATEGORIES)),
            ),
            selected=current_page[0],
            title="YUKTARA",
            width=248,
            header=search_bar,
            on_select=lambda item: _navigate(item.label),
            theme=cur_t,
        ).build()

        theme_switch = SegmentedControl(
            ("Light", "Dark"),
            value="Dark" if cur_t.is_dark else "Light",
            on_change=lambda v: _switch_theme("dark" if v == "Dark" else "light"),
            theme=cur_t,
        ).build()

        header = AppBar(
            "Component Studio",
            leading=_company_brand(cur_t),
            actions=(
                Button("Command Palette", variant="glass", size="small", icon="search", on_click=lambda _e=None: _open_spotlight(), theme=cur_t).build(),
                theme_switch,
                Badge(f"{len(_API_COMPONENT_NAMES)} exports", variant="primary", theme=cur_t),
            ),
            prominent=True,
            glass=False,
            theme=cur_t,
        ).build()

        body = LayoutNode.row(
            sidebar,
            scroll,
            spacing=0,
            weight=1,
            cross_align=Alignment.STRETCH,
        )

        status_bar = LayoutNode.row(
            feedback,
            LayoutNode.box(width=0, height=1, weight=1),
            Text(f"{'Dark' if cur_t.is_dark else 'Light'} · {len(CATEGORIES)} categories", role="caption", color=cur_t.muted, theme=cur_t).build(),
            padding=Insets.symmetric(horizontal=16, vertical=6),
            min_height=30,
            background=cur_t.surface,
            cross_align=Alignment.CENTER,
        )
        status_bar.paint_callback = lambda r, target: r.draw_line(
            target.bounds.x, target.bounds.y,
            target.bounds.right, target.bounds.y,
            cur_t.outline_variant, stroke_width=1,
        )

        _navigate(current_page[0])
        app_container.background = cur_t.background
        app_container.children = [
            header,
            body,
            status_bar,
        ]

    _build_with_theme(t, initial_page)
    return app_container


class ComponentGallery:
    """Reusable gallery entry point for interactive and raster renderers."""

    def _page(self, page: str) -> LayoutNode:
        for title, names in CATEGORIES:
            if title == page:
                return _inventory_panel(title, names)
        raise KeyError(f"Unknown component gallery page: {page}")

    def build(self) -> LayoutNode:
        return build_component_gallery()


def main() -> None:
    renderer = SkiaRenderer(RenderSize(WINDOW_WIDTH, WINDOW_HEIGHT))
    icon_path = PROJECT_ROOT / "src" / "assets" / "logos" / "company-logo.ico"
    window = SDL3Window(
        "YUKTARA Technologies",
        resizable=True,
        icon_path=str(icon_path),
        title_bar_mode="mica",
        title_bar_dark=True,
    )
    root = build_component_gallery(window=window)
    runtime = NativeRuntime(lambda: root, renderer, WINDOW_WIDTH, WINDOW_HEIGHT)
    skia = renderer._module()
    window.run_runtime(runtime, lambda _app: renderer_frame(renderer, skia_module=skia))


if __name__ == "__main__":
    main()
