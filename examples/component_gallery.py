"""Interactive native gallery for Yuktara UI's component library."""
from __future__ import annotations

import struct
import zlib

from yuktara_ui import (
    Accordion,
    AccordionItem,
    Alignment,
    AdaptiveLayout,
    AdaptiveVariant,
    AdaptiveWorkspace,
    Alert,
    AppBar,
    Avatar,
    Badge,
    BottomSheet,
    Box,
    BoxWithConstraints,
    Breadcrumbs,
    Button,
    Callout,
    Calendar,
    Card,
    Center,
    Checkbox,
    Chip,
    CircularProgressIndicator,
    Composable,
    Container,
    ContextMenu,
    DatePicker,
    DataTable,
    Dialog,
    DisclosureGroup,
    Divider,
    Dropdown,
    EmptyState,
    FilePicker,
    FlowColumn,
    FlowRow,
    FloatingActionButton,
    Form,
    GoldenSplit,
    Grid,
    GridItem,
    GroupBox,
    Icon,
    IconButton,
    Image,
    KeyValueList,
    Label,
    LazyColumn,
    LazyRow,
    ListDetailItem,
    ListDetailPane,
    ListItem,
    ListTile,
    MenuItem,
    MetricCard,
    NavigationDrawer,
    NavigationItem,
    NavigationScaffold,
    NativeTheme,
    Pagination,
    Positioned,
    Popover,
    ProgressBar,
    ProgressSteps,
    RadioGroup,
    RangeSlider,
    Responsive,
    ResponsiveVariant,
    RichText,
    Scaffold,
    ScrollView,
    SearchBar,
    SecureField,
    Section,
    SegmentedControl,
    Skeleton,
    Slider,
    Snackbar,
    Spacer,
    StatusIndicator,
    Stepper,
    Surface,
    Switch,
    TabItem,
    Table,
    Tabs,
    Text,
    TextArea,
    TextField,
    Toast,
    Tooltip,
    TreeItem,
    TreeView,
    column,
    row,
    run_app,
    stack,
)
from yuktara_ui.native.compose.modifier import Modifier
from yuktara_ui.native.visual_effects import GlassStyle, ShadowStyle

PAGES = ("Surfaces", "Actions", "Inputs", "Selection", "Layout", "Structure", "Data", "Feedback", "Navigation", "Overlays", "More")

PAGE_DESCRIPTIONS = {
    "Surfaces": "Card variants, interaction states and typography.",
    "Actions": "Buttons, icon actions, chips and app-bar actions.",
    "Inputs": "Text entry, search, multiline and secure fields.",
    "Selection": "Toggles, choices, tabs and value controls.",
    "Layout": "Composition primitives, responsive layouts and images.",
    "Structure": "App bars, lists, menus, drawers, empty states and forms.",
    "Data": "Tables, trees, metadata and hierarchical content.",
    "Feedback": "Progress, metrics, statuses, alerts and loading states.",
    "Navigation": "Orientation, breadcrumbs, paging and navigation patterns.",
    "Overlays": "Dialogs, menus, tooltips, toasts and sheets.",
    "More": "Additional component specimens and platform integration.",
}
THEME = NativeTheme()


def _png_preview() -> bytes:
    width, height = 96, 54
    scanlines = b"".join(
        b"\0" + b"".join(
            bytes((24 + x * 90 // width, 105 + y * 75 // height, 170, 255))
            for x in range(width)
        )
        for y in range(height)
    )

    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">2I5B", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(scanlines))
        + chunk(b"IEND", b"")
    )


def _node(widget):
    build = getattr(widget, "build", None)
    return build() if callable(build) else widget


def _sample(name: str, *widgets, description: str | None = None):
    title = Text(name, role="title")
    title.width = "100%"
    children = [title]
    if description:
        detail = Text(description, role="caption")
        detail.width = "100%"
        children.append(detail)
    for widget in widgets:
        node = _node(widget)
        if node.kind == "text" and node.width is None:
            node.width = "100%"
        children.append(node)
    return Card(children, variant="filled", padding=16, spacing=12).build()


def _section(title: str, *samples):
    return column(
        Text(title, role="h3"),
        *samples,
        spacing=12,
        cross_align=Alignment.STRETCH,
    )


class _DialogPreview:
    def show_open_file_dialog(self, callback, **_kwargs):
        callback(())


def _category_scroll(items):
    view = ScrollView(row(*items, spacing=4, wrap=True), height=84).build()
    view.key = "gallery-category-scroll"
    return view


class ComponentGallery(Composable):
    """Browse live examples of Yuktara UI's native components."""

    def _overview(self):
        card_variants = row(
            *(
                self._variant_card(title, description, variant)
                for title, description, variant in (
                    ("Outlined", "A crisp border for clear separation.", "outlined"),
                    ("Glass", "Soft blur with a translucent surface.", "glass"),
                    ("Elevated", "A raised tone for stronger hierarchy.", "elevated"),
                )
            ),
            spacing=12,
        wrap=True, wrap_spacing=8, )
        return column(
            _section(
                "Surfaces and typography",
                _sample(
                    "Card variants",
                    card_variants,
                ),
                _sample(
                    "Card interaction states",
                    row(
                        *(
                            self._state_card(title, subtitle, **kwargs)
                            for title, subtitle, kwargs in (
                                ("Clickable", "Open project details", {
                                    "on_click": lambda _event: None,
                                    "accessibility_label": "Open project details",
                                }),
                                ("Selected", "Current workspace", {"selected": True}),
                                ("Disabled", "Unavailable action", {
                                    "on_click": lambda _event: None,
                                    "accessibility_label": "Unavailable action",
                                    "disabled": True,
                                }),
                            )
                        ),
                        spacing=12,
                    wrap=True, wrap_spacing=8, ),
                ),
                _sample(
                    "Text styles",
                    Label("A clear headline", role="headline"),
                    RichText("Rich text keeps paragraph content native and selectable."),
                    Text("Body, caption, and semantic label roles", role="caption"),
                ),
                _sample(
                    "Icons and identity",
                    row(
                        Icon("activity", label="Activity"),
                        Avatar("Avery Johnson", initials="AJ"),
                        Badge("All systems ready", variant="success"),
                        spacing=16,
                    wrap=True, wrap_spacing=8, ),
                ),
            ),
            _section(
                "Actions",
                _sample(
                    "Buttons",
                    row(
                        Button("Primary"),
                        Button("Secondary", variant="secondary"),
                        Button("Outline", variant="outline"),
                        Button("Disabled", disabled=True),
                        spacing=8,
                        wrap=True,
                        wrap_spacing=8,
                    ),
                    row(
                        IconButton("search", "Search"),
                        FloatingActionButton("Create", icon="plus"),
                        FloatingActionButton("New project", icon="plus", extended=True),
                        spacing=12,
                    wrap=True, wrap_spacing=8, ),
                ),
                _sample(
                    "Chips",
                    row(
                        Chip("All", selected=True, variant="filter"),
                        Chip("Design", variant="assist"),
                        Chip("Remove me", on_delete=lambda: None),
                        spacing=8,
                        wrap=True,
                    ),
                ),
                _sample(
                    "App bar and list item",
                    AppBar(
                        "Workspace",
                        subtitle="Component gallery",
                        actions=(IconButton("settings", "Settings"),),
                    ).build(),
                    ListTile(
                        "Design system",
                        subtitle="Updated just now",
                        leading=Avatar("Design system", initials="Y"),
                        trailing=Badge("Synced", variant="success"),
                    ).build(),
                    ListItem(
                        "Compatibility alias",
                        subtitle="ListItem maps to ListTile",
                    ).build(),
                ),
            ),
            spacing=20,
            cross_align=Alignment.STRETCH,
        )

    @staticmethod
    def _variant_card(title, description, variant):
        card = Card(
            (
                Text(title, role="title"),
                Text(description, role="caption"),
            ),
            variant=variant,
            padding=16,
            spacing=8,
        ).build()
        card.weight = 1.0
        card.min_height = 104
        return card

    @staticmethod
    def _state_card(title, subtitle, **kwargs):
        card = Card(
            (Text(title, role="title"), Text(subtitle, role="caption")),
            variant="outlined",
            padding=14,
            spacing=8,
            **kwargs,
        ).build()
        card.weight = 1.0
        card.min_height = 100
        return card

    def _controls(self):
        return column(
            _section(
                "Text input",
                _sample("Text field", TextField(value="Yuktara UI", placeholder="Name")),
                _sample("Search bar", SearchBar(value="native widgets", placeholder="Search")),
                _sample("Multiline text", TextArea(value="A native multiline editor.")),
                _sample("Secure field", SecureField(value="example-password")),
            ),
            _section(
                "Selection",
                _sample(
                    "Checkbox and switch",
                    Checkbox("Enable notifications", checked=True),
                    Switch("Sync across devices", checked=True),
                ),
                _sample(
                    "Radio group · card style",
                    RadioGroup(
                        ("Daily", "Weekly", "Monthly"),
                        value="Weekly",
                        label="Billing frequency",
                        helper_text="Choose one billing interval",
                        descriptions={
                            "Daily": "Flexible daily billing",
                            "Weekly": "A balanced weekly plan",
                            "Monthly": "One invoice each month",
                        },
                        card_style=True,
                    ),
                ),
                _sample(
                    "Segmented control and dropdown",
                    SegmentedControl(("Day", "Week", "Month"), value="Week"),
                    Dropdown(("Recently updated", "Name", "Owner"), value="Recently updated"),
                ),
                _sample("Tabs", Tabs((TabItem("Overview"), TabItem("Activity"), TabItem("Settings")))),
            ),
            _section(
                "Value and date controls",
                _sample("Slider", Slider(value=42, label="Volume")),
                _sample("Range slider", RangeSlider(start=20, end=72, label="Price range")),
                _sample("Stepper", Stepper(value=3, minimum=0, maximum=10, label="Items")),
                _sample("Date picker", DatePicker(placeholder="Choose a date")),
                _sample("Calendar", Calendar()),
            ),
            spacing=20,
            cross_align=Alignment.STRETCH,
        )

    def _layout(self):
        return column(
            _section(
                "Composition",
                _sample("Rows and columns", row(Text("Left"), Divider(vertical=True), Text("Right"))),
                _sample(
                    "Stack, box, and center",
                    Box(stack(Text("Layered content")), fill_max_size=False),
                    Center(Text("Centered content")),
                ),
                _sample(
                    "Positioned content",
                    stack(
                        Box(Text("Base layer")),
                        Positioned(Text("Top right"), right=0, top=0),
                    ),
                ),
                _sample("Container", Container(child=Text("Constrained content"), padding=12, radius=8)),
                _sample(
                    "Grid and explicit placement",
                    Grid(
                        (
                            GridItem(Text("One"), row=0, column=0),
                            GridItem(Text("Two"), row=0, column=1),
                            GridItem(Text("Spans two"), row=1, column=0, column_span=2),
                        ),
                        columns=2,
                        column_gap=12,
                        row_gap=12,
                    ),
                ),
                _sample(
                    "Flow layouts",
                    FlowRow((Chip("Responsive"), Chip("Wrapping"), Chip("Content"))).build(),
                    FlowColumn((Text("Flow"), Text("column"))).build(),
                ),
                _sample(
                    "Golden split and spacing",
                    GoldenSplit(
                        Card((Text("Primary pane"),), variant="filled").build(),
                        Card((Text("Secondary pane"),), variant="outlined").build(),
                    ).build(),
                    row(Text("Flexible spacer"), Spacer(), Text("Aligned end"), spacing=8),
                ),
            ),
            _section(
                "Adaptive and scrolling",
                _sample(
                    "Adaptive layout",
                    AdaptiveLayout(
                        (
                            AdaptiveVariant(0, 0, Text("Compact layout")),
                            AdaptiveVariant(700, 0, Text("Expanded layout")),
                        )
                    ).build(),
                ),
                _sample(
                    "Responsive layout",
                    Responsive(
                        (
                            ResponsiveVariant(0, Text("Compact")),
                            ResponsiveVariant(600, Text("Wide")),
                        )
                    ).build(),
                ),
                _sample(
                    "Lazy lists",
                    LazyColumn(count=3, item_content=lambda i: Text(f"Lazy item {i + 1}"), height=140).build(),
                    LazyRow(count=3, item_content=lambda i: Chip(f"Lazy {i + 1}"), width=360).build(),
                ),
                _sample(
                    "Adaptive workspace",
                    AdaptiveWorkspace(
                        content=Text("Main content"),
                        sidebar=Text("Sidebar"),
                        inspector=Text("Inspector"),
                    ).build(),
                ),
                _sample(
                    "List-detail pane",
                    ListDetailPane(
                        (
                            ListDetailItem("Overview", Text("Project overview")),
                            ListDetailItem("Activity", Text("Recent activity")),
                        ),
                        selected="Overview",
                    ).build(),
                ),
                _sample(
                    "Box constraints and scroll",
                    BoxWithConstraints(
                        content=lambda constraints: Text(
                            f"Available width: {constraints.max_width:g}"
                        )
                    ).build(),
                    ScrollView(column(Text("Scroll content"), Text("More content")), height=120).build(),
                ),
                _sample(
                    "Responsive navigation scaffold",
                    NavigationScaffold(
                        (NavigationItem("Home", icon="house"), NavigationItem("Projects", icon="folder")),
                        content=Text("Navigation content"),
                        selected="Home",
                    ).build(),
                ),
            ),
            spacing=20,
            cross_align=Alignment.STRETCH,
        )

    def _data(self):
        return column(
            _section(
                "Tables and hierarchy",
                _sample(
                    "Data table",
                    DataTable(
                        columns=("Name", "Role"),
                        rows=(("Ada Lovelace", "Engineer"), ("Linus Torvalds", "Developer")),
                    ).build(),
                ),
                _sample(
                    "Table",
                    Table(
                        headers=("Component", "Status"),
                        rows=(("Native renderer", "Ready"), ("Accessibility", "In progress")),
                    ).build(),
                ),
                _sample(
                    "Tree view",
                    TreeView(
                        (
                            TreeItem(
                                "Project",
                                children=(TreeItem("Components"), TreeItem("Tests")),
                                key="project",
                            ),
                        ),
                        expanded=("project",),
                    ).build(),
                ),
                _sample(
                    "Accordion",
                    Accordion(
                        (
                            AccordionItem("What is Yuktara UI?", Text("A native Python UI framework."), expanded=True),
                            AccordionItem("How does it render?", Text("Through its native rendering runtime.")),
                        )
                    ).build(),
                ),
                _sample(
                    "Disclosure group",
                    DisclosureGroup("Implementation details", Text("Retained layout and native painting."), expanded=True).build(),
                ),
                _sample(
                    "Image",
                    Image(_png_preview(), alt="Generated blue and teal color preview", width=288, height=162, fit="cover").build(),
                ),
            ),
            spacing=20,
            cross_align=Alignment.STRETCH,
        )

    def _patterns(self):
        return column(
            _section(
                "Status and feedback",
                _sample("Progress", ProgressBar(value=68), CircularProgressIndicator(value=0.68)),
                _sample(
                    "Metric cards",
                    row(
                        MetricCard("Components", 72, "Across the native library", icon="layout-grid").build(),
                        MetricCard("Runtime", "Native", "SDL3 and Skia", icon="activity").build(),
                        spacing=12,
                    wrap=True, wrap_spacing=8, ),
                ),
                _sample(
                    "Status and badges",
                    StatusIndicator("All systems operational", status="success").build(),
                    Badge("Stable", variant="success"),
                ),
                _sample(
                    "Callout and alert",
                    Callout("Tip", "Browse categories to see more components.", intent="info").build(),
                    Alert("This is an inline native alert.", title="Heads up", variant="info").build(),
                ),
                _sample(
                    "Empty state and skeleton",
                    EmptyState(
                        "Nothing here yet",
                        description="Create an item to get started.",
                        icon="folder",
                        action=Button("Create item"),
                    ).build(),
                    Skeleton(180, 16).build(),
                ),
                _sample(
                    "Metadata and breadcrumbs",
                    KeyValueList((("Framework", "Yuktara UI"), ("Renderer", "Skia"))).build(),
                    Breadcrumbs(("Home", "Components", "Patterns")).build(),
                ),
                _sample(
                    "Pagination and progress steps",
                    Pagination(page=2, page_count=5).build(),
                    ProgressSteps(("Design", "Build", "Ship"), current=1).build(),
                ),
            ),
            spacing=20,
            cross_align=Alignment.STRETCH,
        )

    def _structure(self):
        items = (
            NavigationItem("Overview", icon="house", badge="1"),
            NavigationItem("Components", icon="layout-grid"),
            NavigationItem("Settings", icon="settings"),
        )
        return column(
            _section(
                "APP BAR AND LISTS",
                _sample(
                    "Workspace",
                    AppBar("Workspace", subtitle="Component gallery"),
                    ListTile(
                        "Design system",
                        subtitle="Updated just now",
                        leading=Avatar("Design system", initials="Y"),
                        trailing=Badge("Synced", variant="success"),
                    ),
                    ListTile(
                        "Compatibility alias",
                        subtitle="Legacy hooks stay available",
                        leading=Avatar("Compatibility", initials="C"),
                    ),
                ),
            ),
            _section(
                "DRAWERS AND EMPTY STATES",
                _sample("Navigation drawer", NavigationDrawer(items, selected="Overview")),
                _sample(
                    "Empty state and skeleton",
                    EmptyState(
                        "Nothing here yet",
                        description="Create an item to get started.",
                        icon="folder",
                        action=Button("Create item"),
                    ),
                    Skeleton(220, 16),
                ),
            ),
            spacing=20,
            cross_align=Alignment.STRETCH,
        )

    def _navigation(self):
        return column(
            _section(
                "BREADCRUMBS AND PAGING",
                _sample(
                    "Breadcrumbs",
                    Breadcrumbs(("Workspace", "Design system", "Components")),
                    Pagination(page=1, page_count=4),
                ),
            ),
            _section(
                "PROGRESS STEPS",
                _sample("Compose · Build · Ship", ProgressSteps(("Compose", "Build", "Ship"), current=1)),
            ),
            spacing=20,
            cross_align=Alignment.STRETCH,
        )

    def _overlays(self):
        return column(
            _section(
                "DIALOGS AND MENUS",
                _sample(
                    "Save changes?",
                    Dialog(
                        "Save changes?",
                        content="Your work is ready to save.",
                        actions=(Button("Cancel", variant="outline"), Button("Save")),
                    ),
                ),
                _sample(
                    "Context menu",
                    ContextMenu((MenuItem("Copy"), MenuItem("Rename"), MenuItem("Settings"))),
                ),
            ),
            _section(
                "TOASTS AND SHEETS",
                _sample(
                    "Notifications",
                    Toast("Settings saved", variant="success"),
                    Snackbar("A new version is available", action_label="Update"),
                ),
                _sample(
                    "Quick view",
                    BottomSheet(Text("A sheet presented over the content."), title="Quick view"),
                    Popover(Text("Quick actions")),
                    Tooltip("A short helpful hint"),
                ),
            ),
            spacing=20,
            cross_align=Alignment.STRETCH,
        )

    @staticmethod
    def _numbered_specimen(number: int, title: str, *widgets):
        return _sample(f"{number:02} · {title.upper()}", *widgets)

    def _more_catalogue(self):
        """The 50 supplemental specimens from the approved component reference.

        These are compositions of production widgets; no gallery-only painter
        or simulated component class is introduced here.
        """
        specimens = [
            self._numbered_specimen(1, "Split button",
                row(Button("Publish"), Dropdown(("Publish now", "Schedule"), value="Publish now"), spacing=4, wrap=True, wrap_spacing=8, )),
            self._numbered_specimen(2, "Toggle button group",
                SegmentedControl(("B", "I", "U"), value="B")),
            self._numbered_specimen(3, "Loading button",
                row(CircularProgressIndicator(), Button("Saving…", disabled=True), spacing=8, wrap=True, wrap_spacing=8, )),
            self._numbered_specimen(4, "Floating action button",
                FloatingActionButton("Create", icon="plus")),
            self._numbered_specimen(5, "Danger button",
                Alert("This action cannot be undone.", title="Delete project", variant="danger")),
            self._numbered_specimen(6, "Text link",
                Text("Learn more  →", role="body")),
            self._numbered_specimen(7, "Number field with unit",
                row(TextField(value="24"), Text("px", role="caption"), spacing=6, wrap=True, wrap_spacing=8, )),
            self._numbered_specimen(8, "Tag input",
                row(Chip("Python"), Chip("SDL3"), Chip("Add tag", variant="assist"), spacing=6, wrap=True)),
            self._numbered_specimen(9, "PIN / OTP input",
                row(*(TextField(value=value) for value in ("4", "2", "", "")), spacing=6, wrap=True, wrap_spacing=8, )),
            self._numbered_specimen(10, "Date field",
                DatePicker(placeholder="05 Dec 2026")),
            self._numbered_specimen(11, "Combobox suggestions",
                SearchBar(value="Sk", placeholder="Search suggestions"),
                row(Chip("Skia"), Chip("Skeleton"), spacing=6, wrap=True, wrap_spacing=8, )),
            self._numbered_specimen(12, "File drop zone",
                FilePicker(_DialogPreview(), label="Drop files here or browse", disabled=True)),
            self._numbered_specimen(13, "Color swatches",
                row(Badge("Navy", variant="primary"), Badge("Mint", variant="success"),
                    Badge("Amber", variant="warning"), Badge("Error", variant="danger"), spacing=6, wrap=True, wrap_spacing=8, )),
            self._numbered_specimen(14, "Rating",
                Text("★★★★★", role="title")),
            self._numbered_specimen(15, "Password strength",
                Text("Strong", role="caption"), ProgressBar(value=78)),
            self._numbered_specimen(16, "Valid field",
                TextField(value="ada@example.com", placeholder="Email"),
                StatusIndicator("Looks good", status="success")),
            self._numbered_specimen(17, "Filter chips",
                row(Chip("All", selected=True, variant="filter"), Chip("Inputs"),
                    Chip("Layout"), spacing=6, wrap=True)),
            self._numbered_specimen(18, "Indeterminate checkbox",
                column(Text("−", role="title"), Checkbox("All", checked=False), spacing=8)),
            self._numbered_specimen(19, "Radio cards",
                RadioGroup(("Compact", "Roomy"), value="Compact",
                           label="Density", card_style=True)),
            self._numbered_specimen(20, "Switch with description",
                column(Switch("Reduce motion", checked=True),
                       Text("Turns off non-essential animations.", role="caption"), spacing=4)),
            self._numbered_specimen(21, "Spinner",
                CircularProgressIndicator()),
            self._numbered_specimen(22, "Progress ring",
                CircularProgressIndicator(value=0.72)),
            self._numbered_specimen(23, "Indeterminate bar",
                ProgressBar(value=62)),
            self._numbered_specimen(24, "Banner",
                Callout("Scheduled maintenance", "Some services may be briefly unavailable.", intent="info")),
            self._numbered_specimen(25, "Error alert",
                Alert("Could not load the theme.", title="Error", variant="danger")),
            self._numbered_specimen(26, "Success alert",
                Alert("Theme applied.", title="Done", variant="success")),
            self._numbered_specimen(27, "Notification badge",
                row(IconButton("bell", "Notifications"), Badge("3", variant="danger"), spacing=6, wrap=True, wrap_spacing=8, )),
            self._numbered_specimen(28, "Status dots",
                column(StatusIndicator("Online", status="success"),
                       StatusIndicator("Away", status="warning"),
                       StatusIndicator("Offline", status="neutral"), spacing=4)),
            self._numbered_specimen(29, "Avatar with status",
                row(Avatar("Ada Lovelace", initials="A"), Badge("Online", variant="success"), spacing=8, wrap=True, wrap_spacing=8, )),
            self._numbered_specimen(30, "Skeleton card",
                Skeleton(240, 76), Skeleton(180, 12), Skeleton(120, 12)),
            self._numbered_specimen(31, "Bottom navigation",
                NavigationDrawer((NavigationItem("Home", icon="house"),
                                  NavigationItem("Search", icon="search"),
                                  NavigationItem("Library", icon="folder"),
                                  NavigationItem("Profile", icon="settings")), selected="Home")),
            self._numbered_specimen(32, "Wizard steps",
                ProgressSteps(("Account", "Review", "Finish"), current=1)),
            self._numbered_specimen(33, "Page dots",
                Text("●  ●  ●", role="title")),
            self._numbered_specimen(34, "Timeline",
                column(Text("Created · Component added", role="body"),
                       Divider(),
                       Text("Reviewed · Design approved", role="body"), spacing=8)),
            self._numbered_specimen(35, "Menu bar",
                Tabs((TabItem("File"), TabItem("Edit"), TabItem("View")))),
            self._numbered_specimen(36, "Context menu",
                ContextMenu((MenuItem("Copy"), MenuItem("Paste"), MenuItem("Rename")))),
            self._numbered_specimen(37, "Command palette",
                SearchBar(value="open", placeholder="Type a command"),
                ContextMenu((MenuItem("Open project"), MenuItem("Open settings")))),
            self._numbered_specimen(38, "Page header",
                AppBar("Components", subtitle="Catalogue")),
            self._numbered_specimen(39, "Calendar",
                Calendar()),
            self._numbered_specimen(40, "Stacked bar",
                row(ProgressBar(value=48), ProgressBar(value=24), ProgressBar(value=28), spacing=3, wrap=True, wrap_spacing=8, )),
            self._numbered_specimen(41, "Key-value list",
                KeyValueList((("Renderer", "Skia"), ("Windowing", "SDL3")))),
            self._numbered_specimen(42, "Code block",
                Card((Text("print('Hello, Yuktara')", role="body"),), variant="filled", padding=12)),
            self._numbered_specimen(43, "Keyboard keys",
                row(Chip("Ctrl"), Text("+"), Chip("K"), spacing=6, wrap=True, wrap_spacing=8, )),
            self._numbered_specimen(44, "Labeled divider",
                row(Divider(), Text("or continue with", role="caption"), Divider(), spacing=8, wrap=True, wrap_spacing=8, )),
            self._numbered_specimen(45, "Sparkline bars",
                Text("▂ ▃ ▂ ▅ ▄ ▆ ▇", role="title")),
            self._numbered_specimen(46, "Media card",
                Card((Image(_png_preview(), alt="Yuktara media preview", width=240, height=96, fit="cover"),
                      Text("Card title", role="title"),
                      Text("Open", role="caption")), variant="outlined", padding=10)),
            self._numbered_specimen(47, "Quote",
                RichText("“Clarity first, decoration second.”")),
            self._numbered_specimen(48, "Destructive dialog",
                Dialog("Delete project?", content="This cannot be undone.",
                       actions=(Button("Cancel", variant="outline"), Button("Delete", variant="danger")))),
            self._numbered_specimen(49, "Profile row",
                row(Avatar("Ada Lovelace", initials="A"),
                    column(Text("Ada", role="title"), Text("Engineer", role="caption"), spacing=2),
                    Spacer(), Button("Follow", variant="outline"), spacing=8, wrap=True, wrap_spacing=8, )),
            self._numbered_specimen(50, "Slider with value bubble",
                Slider(value=60, label="Value · 60")),
        ]
        return column(
            _section(
                "More components",
                _sample("50 supplemental specimens",
                        Text("Fifty additional component patterns, composed from the native widget library.",
                             role="caption")),
                Grid(
                    specimens,
                    columns=3,
                    min_column_width=360,
                    column_gap=12,
                    row_gap=12,
                ),
            ),
            spacing=20,
            cross_align=Alignment.STRETCH,
        )

    def _more(self):
        return column(
            self._more_catalogue(),
            _section(
                "Forms and grouping",
                _sample(
                    "Form",
                    Form(
                        (
                            Section(TextField(value="Avery"), title="Profile"),
                            Section(Switch("Product updates", checked=True), title="Preferences"),
                        )
                    ).build(),
                ),
                _sample(
                    "Sections and group boxes",
                    Section(
                        column(Text("Account details"), Text("Manage your profile.")),
                        title="Account",
                        footer=Text("Changes are saved automatically.", role="caption"),
                    ).build(),
                    GroupBox(Text("Grouped settings"), title="Preferences").build(),
                ),
                _sample(
                    "Scaffold",
                    Scaffold(
                        content=Text("Scaffold content"),
                        top_bar=AppBar("Example"),
                        bottom_bar=Text("Status bar"),
                        floating_action_button=FloatingActionButton("Add"),
                    ).build(),
                ),
            ),
            _section(
                "Platform integration",
                _sample(
                    "File picker",
                    FilePicker(_DialogPreview(), label="Choose a file", disabled=True).build(),
                    description="The live picker uses the SDL window's native dialog service.",
                ),
                _sample(
                    "Text and layout primitives",
                    Text("Text factory"),
                    Label("Label component", role="body"),
                    Divider(),
                    column(Text("Column"), row(Text("Row"), Text("children"))),
                ),
            ),
            spacing=20,
            cross_align=Alignment.STRETCH,
        )

    def _surfaces(self):
        variants = Grid(
            tuple(
                self._variant_card(title, description, variant)
                for title, description, variant in (
                    ("Outlined", "Quiet border for dense layouts.", "outlined"),
                    ("Glass", "Soft blur over a tinted backdrop.", "glass"),
                    ("Elevated", "Depth for focal content.", "elevated"),
                )
            ),
            columns=3,
            min_column_width=160,
            column_gap=12,
            row_gap=12,
        ).build()
        states = Grid(
            tuple(
                self._state_card(title, subtitle, **kwargs)
                for title, subtitle, kwargs in (
                    ("Clickable", "Hover lifts the card", {
                        "on_click": lambda _event: None,
                        "accessibility_label": "Clickable card preview",
                    }),
                    ("Selected", "Mint fill, check mark", {"selected": True}),
                    ("Disabled", "Not available", {
                        "on_click": lambda _event: None,
                        "accessibility_label": "Unavailable component preview",
                        "disabled": True,
                    }),
                )
            ),
            columns=3,
            min_column_width=160,
            column_gap=12,
            row_gap=12,
        ).build()
        return column(
            _section("SURFACES", _sample("Card variants", variants), _sample("Interaction states", states)),
            _section(
                "NEW VISUAL EFFECT API",
                _sample(
                    "Surface · elevation 3",
                    Surface(
                        (
                            Text("Raised surface", role="title"),
                            Text("Elevation is rendered by the shared Skia shadow pipeline.", role="body"),
                        ),
                        variant="high",
                        elevation_level=3,
                    ).build(),
                    description="Shared retained-node elevation with Modifier.shadow().",
                ),
                _sample(
                    "Modifier · shadow style",
                    Modifier().shadow(
                        ShadowStyle(elevation=4, color="#40304768")
                    ).apply(
                        Surface(
                            (
                                Text("Layered shadow", role="title"),
                                Text("Two-layer elevation with continuous rounded corners.", role="body"),
                            ),
                            variant="base",
                            radius=20,
                            padding=20,
                        ).build()
                    ),
                    description="Live Modifier.shadow() chain on a native Surface.",
                ),
                _sample(
                    "Modifier · glass style",
                    Modifier().glass(
                        GlassStyle(
                            blur=14,
                            tint="#D9FFFFFF",
                            border_color="#80FFFFFF",
                            border_width=1,
                            radius=20,
                        )
                    ).shadow(2).apply(
                        Surface(
                            (
                                Text("Natural glass", role="title"),
                                Text("Backdrop blur, translucent tint, border and shadow.", role="body"),
                            ),
                            variant="base",
                            radius=20,
                            padding=20,
                        ).build()
                    ),
                    description="Live GlassStyle and Modifier.glass() API preview.",
                ),
            ),
            _section(
                "TEXT STYLES",
                _sample(
                    "Typography scale",
                    Label("A clear headline", role="headline"),
                    Label("Title for sections and dialogs", role="title"),
                    RichText("Body text keeps a comfortable measure and generous leading so long passages stay easy to read."),
                    Text("Caption and helper text", role="caption"),
                ),
            ),
            spacing=20,
            cross_align=Alignment.STRETCH,
        )

    def _actions(self):
        return column(
            _section(
                "BUTTONS",
                _sample(
                    "Button variants",
                    row(
                        Button("Primary", variant="primary"),
                        Button("Tonal", variant="secondary"),
                        Button("Outline", variant="outline"),
                        Button("Ghost", variant="ghost"),
                        Button("Disabled", disabled=True),
                        spacing=8,
                        wrap=True,
                    ),
                    row(
                        IconButton("search", "Search"),
                        FloatingActionButton("Create", icon="plus"),
                        FloatingActionButton("New project", icon="plus", extended=True),
                        spacing=12,
                    wrap=True, wrap_spacing=8, ),
                ),
            ),
            _section(
                "CHIPS",
                _sample(
                    "Chip variants",
                    row(
                        Chip("Active", selected=True, variant="filter"),
                        Chip("Design", variant="assist"),
                        Chip("Welcome Hub", variant="assist"),
                        spacing=8,
                        wrap=True,
                    ),
                ),
            ),
            spacing=20,
            cross_align=Alignment.STRETCH,
        )

    def _inputs(self):
        return column(
            _section(
                "TEXT ENTRY",
                _sample("Text field", TextField(value="Yuktara UI", placeholder="Name")),
                _sample("Search bar", SearchBar(value="native renderer", placeholder="Search")),
                _sample("Multiline text", TextArea(value="A roomy multiline field.")),
                _sample("Secure field", SecureField(value="example-password")),
            ),
            spacing=20,
            cross_align=Alignment.STRETCH,
        )

    def _selection(self):
        return column(
            _section(
                "CHECKBOX AND SWITCH",
                _sample(
                    "Selection controls",
                    Checkbox("Enable notifications", checked=True),
                    Checkbox("Email digest", checked=True),
                    Switch("Sync automatically", checked=True),
                    Switch("Dark appearance", checked=False),
                ),
            ),
            _section(
                "CHOICES AND VALUE CONTROLS",
                _sample(
                    "Radio group",
                    RadioGroup(("Daily", "Weekly", "Monthly"), value="Monthly"),
                ),
                _sample(
                    "Segmented control and tabs",
                    SegmentedControl(("Day", "Week", "Month"), value="Week"),
                    Tabs((TabItem("Overview"), TabItem("Activity"), TabItem("Settings"))),
                ),
                _sample(
                    "Slider, range and stepper",
                    Slider(value=60, label="Volume"),
                    RangeSlider(start=20, end=72, label="Range"),
                    Stepper(value=4, minimum=0, maximum=10, label="Quantity"),
                ),
            ),
            spacing=20,
            cross_align=Alignment.STRETCH,
        )

    def _page(self, name: str):
        # Match the approved catalogue's information architecture while
        # retaining the existing native specimen builders.
        pages = {
            "Surfaces": self._surfaces,
            "Actions": self._actions,
            "Inputs": self._inputs,
            "Selection": self._selection,
            "Layout": self._layout,
            "Structure": self._structure,
            "Data": self._data,
            "Feedback": self._patterns,
            "Navigation": self._navigation,
            "Overlays": self._overlays,
            "More": self._more,
        }
        return pages[name]()

    def render(self):
        selected = self.state("Surfaces", key="gallery-page")
        page = selected.value

        sidebar_items = [
            Button(
                name,
                variant="primary" if page == name else "ghost",
                size="small",
                on_click=lambda _event, value=name: setattr(selected, "value", value),
            )
            for name in PAGES
        ]
        compact_items = [
            Button(
                name,
                variant="primary" if page == name else "ghost",
                size="small",
                on_click=lambda _event, value=name: setattr(selected, "value", value),
            )
            for name in PAGES
        ]

        sidebar = column(
            row(
                Avatar("Yuktara UI", initials="Y"),
                Text("Yuktara UI", role="title"),
                spacing=8,
                cross_align=Alignment.CENTER,
            ),
            Divider(),
            *sidebar_items,
            Spacer(),
            Text("Native component library", role="caption"),
            width=184,
            spacing=8,
            padding=14,
        )

        def page_scroll():
            view = ScrollView(
                column(
                    self._page(page),
                    spacing=16,
                    padding=4,
                ),
                height=320,
            ).build()
            view.key = "gallery-content-scroll"
            view.height = None
            view.weight = 1.0
            view.flex_basis = 0
            return view

        def page_content(*, compact: bool):
            header = [
                Text("COMPONENT CATALOGUE", role="caption"),
                Text("Yuktara UI", role="headline"),
                Text(
                    "Native components for Python, drawn with SDL3 and Skia. "
                    "One calm visual language across every surface, control and pattern.",
                    role="body",
                ),
                row(
                    Badge("Native renderer", variant="success"),
                    Badge("SDL3 + Skia", variant="neutral"),
                    Badge("Python", variant="neutral"),
                    spacing=8,
                    wrap=True,
                ),
                Divider(),
                Text(page, role="title"),
                Text(PAGE_DESCRIPTIONS[page], role="caption"),
            ]
            content = column(
                *header,
                page_scroll(),
                height="100%",
                padding=16 if compact else 28,
                spacing=12 if compact else 14,
            )
            # LayoutNode's linear-layout contract uses `weight`; `flex` is not
            # a layout field and silently leaves this pane at intrinsic width.
            # A zero basis lets the parent allocate only the remaining space.
            content.weight = 1.0
            content.flex_basis = 0.0
            content.min_width = 0.0
            return content

        compact_layout = column(
            row(
                Avatar("Yuktara UI", initials="Y"),
                Text("Yuktara UI", role="title"),
                Spacer(),
                Badge("SDL3 + Skia", variant="neutral"),
                spacing=8,
                cross_align=Alignment.CENTER,
            ),
            _category_scroll(compact_items),
            Divider(),
            page_content(compact=True),
            width="100%",
            height="100%",
            padding=8,
            spacing=8,
        )

        expanded_layout = row(
            sidebar,
            Divider(vertical=True),
            page_content(compact=False),
            width="100%",
            height="100%",
            spacing=0,
        )
        return AdaptiveLayout(
            variants=(
                AdaptiveVariant(0, 0, compact_layout),
                AdaptiveVariant(905, 0, expanded_layout),
            ),
            theme=THEME,
        ).build()


def main() -> None:
    run_app(ComponentGallery().build, title="Yuktara UI Component Gallery")


if __name__ == "__main__":
    main()
