"""Browse the complete YUKTARA component inventory and live core examples.

Run after installing the app dependencies:
    python examples/component_gallery.py

The inventory chips make planned and specialized component families visible
in one place. The opening sections use live YUKTARA components and controls.
"""
from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from component import (
    Button,
    Checkbox,
    Switch,
    Text,
    TextField,
)
import component as component_api
from component.catalog import CatalogComponent
from compose.runtime import NativeRuntime
from integrations import SDL3Window, renderer_frame
from layout import Alignment, Insets, LayoutNode
from rendering import RenderSize, SkiaRenderer
WINDOW_WIDTH, WINDOW_HEIGHT = 1440, 960
CANVAS = 0xFFF5F7FA
PANEL = 0xFFFFFFFF
INK = 0xFF17212B
MUTED = 0xFF667085
ACCENT = 0xFF0088FF
OUTLINE = 0xFFD9E0E8


def _text(
    text: str,
    *,
    role: str = "body",
    color: int = INK,
    weight: str = "normal",
) -> LayoutNode:
    return Text(text, role=role, color=color, weight=weight, wrap=False).build()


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


def _panel(title: str, *children: LayoutNode) -> LayoutNode:
    return LayoutNode.column(
        _text(title, role="label", color=MUTED),
        LayoutNode.row(
            *children,
            spacing=10,
            flex_wrap=True,
            wrap_spacing=10,
            cross_align=Alignment.CENTER,
        ),
        spacing=12,
        padding=Insets.all(16),
        background=PANEL,
        border_color=OUTLINE,
        border_width=1,
        radius=16,
    )


def _inventory_panel(title: str, names: tuple[str, ...]) -> LayoutNode:
    previews = []
    tags = []
    for name in names:
        kind = getattr(component_api, name, None)
        if isinstance(kind, type) and issubclass(kind, CatalogComponent):
            demo = kind(
                title=name,
                value=42,
                progress=42,
                data=(24, 48, 35, 76, 58),
                icon="check",
                width=208,
                height=112,
                on_click=lambda _event=None: None,
                key=f"catalog-{name.lower().replace(' ', '-')}"[:80],
            ).build()
            previews.append(
                LayoutNode.column(
                    _text(name, role="label"),
                    demo,
                    spacing=7,
                    padding=Insets.all(10),
                    width=232,
                    background=0xFFFAFBFD,
                    border_color=OUTLINE,
                    border_width=1,
                    radius=12,
                )
            )
        else:
            tags.append(
                LayoutNode.box(
                    _text(name, role="caption"),
                    padding=Insets.symmetric(horizontal=10, vertical=6),
                    background=0xFFF0F4F8,
                    radius=12,
                )
            )
    return LayoutNode.column(
        _text(title, role="title"),
        *(
            ( _text("Rendered component previews", role="caption", color=MUTED),
              LayoutNode.row(*previews, spacing=10, flex_wrap=True,
                             wrap_spacing=10, cross_align=Alignment.STRETCH) )
            if previews else ()
        ),
        *(
            ( _text("Core API examples are shown in the live controls above", role="caption", color=MUTED),
              LayoutNode.row(*tags, spacing=7, flex_wrap=True,
                             wrap_spacing=7, cross_align=Alignment.CENTER) )
            if tags else ()
        ),
        spacing=12,
        padding=Insets.all(16),
        background=PANEL,
        border_color=OUTLINE,
        border_width=1,
        radius=16,
        accessibility_role="group",
        accessibility_label=title,
    )


def build_component_gallery() -> LayoutNode:
    """Build the scrollable gallery with live controls and the full inventory."""
    text_sample = _panel(
        "Text",
        LayoutNode.column(
            _text("Make every interaction feel clear.", role="h3", weight="semibold"),
            _text(
                "Thoughtful typography gives every control a calm, consistent voice.",
                role="body",
                color=MUTED,
            ),
            spacing=6,
        ),
    )

    feedback = _text("Try the controls to see them respond.", role="caption", color=MUTED)

    def update_feedback(message: str) -> None:
        feedback.text = message

    control_row = LayoutNode.row(
        Button(
            "Continue",
            trailing_icon="chevron-right",
            on_click=lambda _event=None: update_feedback("Continue selected."),
            key="gallery-continue",
        ).build(),
        Switch(
            "Product updates",
            checked=False,
            on_change=lambda enabled: update_feedback(
                f"Product updates {'on' if enabled else 'off'}."
            ),
            key="gallery-switch",
        ).build(),
        Checkbox(
            "Remember me",
            checked=True,
            on_change=lambda checked: update_feedback(
                f"Remember me {'selected' if checked else 'cleared'}."
            ),
            key="gallery-checkbox",
        ).build(),
        spacing=18,
        flex_wrap=True,
        wrap_spacing=12,
        cross_align=Alignment.CENTER,
    )
    email_field = LayoutNode.column(
        _text("Email address", role="label", weight="semibold"),
        TextField(
            label="Email address",
            placeholder="name@example.com",
            width=320,
            on_change=lambda _value: update_feedback("Email address updated."),
            key="gallery-email",
        ).build(),
        _text("Used only for account updates.", role="caption", color=MUTED),
        spacing=6,
    )
    controls = _panel(
        "Button, switch, checkbox and input",
        LayoutNode.column(control_row, email_field, feedback, spacing=14),
    )

    category_host = LayoutNode.column(
        LayoutNode.box(
            _text("Browse all 20 component families", role="label", color=INK),
            padding=Insets.symmetric(horizontal=14, vertical=10),
            min_height=48,
            background=0xFFF0F4F8,
            radius=12,
            accessibility_role="button",
            accessibility_label="Browse all 20 component families",
            on_click=lambda _event=None: show_category_list(),
        ),
        accessibility_role="region",
        accessibility_label="Selected component family",
    )
    category_buttons = []

    def show_category(index: int) -> None:
        title, names = CATEGORIES[index]
        category_host.children = [
            LayoutNode.box(
                _text("Back to all families", role="label", color=INK),
                padding=Insets.symmetric(horizontal=12, vertical=8),
                min_height=44,
                accessibility_role="button",
                accessibility_label="Back to all families",
                on_click=lambda _event=None: show_category_list(),
            ),
            _inventory_panel(title, names),
        ]
        for button_index, button in enumerate(category_buttons):
            selected = button_index == index
            button.background = ACCENT if selected else 0xFFF0F4F8
            if button.children:
                button.children[0].text_color = PANEL if selected else INK

    category_nav = None

    def show_category_list() -> None:
        category_host.children = [category_nav]
        for button in category_buttons:
            button.background = 0xFFF0F4F8
            if button.children:
                button.children[0].text_color = INK

    for index, (title, _names) in enumerate(CATEGORIES):
        label = title.split("·", 1)[-1].strip()
        button = LayoutNode.box(
            _text(label, role="caption"),
            padding=Insets.symmetric(horizontal=10, vertical=8),
            min_height=44,
            background=0xFFF0F4F8,
            radius=12,
            accessibility_role="button",
            accessibility_label=label,
            on_click=lambda _event=None, i=index: show_category(i),
        )
        category_buttons.append(button)
    category_nav = LayoutNode.row(
        *category_buttons,
        spacing=8,
        flex_wrap=True,
        wrap_spacing=8,
        cross_align=Alignment.CENTER,
    )
    category_browser = _panel(
        "Component library",
        category_host,
    )
    content = LayoutNode.column(
        _text("YUKTARA component gallery", role="h2"),
        _text(
            "A focused sample of Yuktara text, actions, selection and input controls.",
            role="body",
            color=MUTED,
        ),
        text_sample,
        controls,
        category_browser,
        spacing=14,
        padding=Insets.all(20),
    )
    scroll = LayoutNode.scroll(
        content,
        scroll_axis="vertical",
        accessibility_role="region",
        accessibility_label="YUKTARA component gallery",
    )
    scroll.weight = 1
    header = LayoutNode.column(
        _text("YUKTARA UI", role="title", color=ACCENT),
        _text("Component catalog · 20 categories", role="caption", color=MUTED),
        spacing=3,
        padding=Insets.symmetric(horizontal=20, vertical=12),
        background=PANEL,
        border_color=OUTLINE,
        border_width=1,
    )
    return LayoutNode.column(
        header,
        scroll,
        background=CANVAS,
        accessibility_role="main",
        accessibility_label="YUKTARA component catalog",
    )


def main() -> None:
    renderer = SkiaRenderer(RenderSize(WINDOW_WIDTH, WINDOW_HEIGHT))
    window = SDL3Window(
        "YUKTARA UI — Component Gallery",
        resizable=True,
    )
    root = build_component_gallery()
    runtime = NativeRuntime(lambda: root, renderer, WINDOW_WIDTH, WINDOW_HEIGHT)
    skia = renderer._module()
    window.run_runtime(runtime, lambda _app: renderer_frame(renderer, skia_module=skia))


if __name__ == "__main__":
    main()
