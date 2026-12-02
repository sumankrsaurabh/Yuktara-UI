"""Standards-guided native component gallery."""
from __future__ import annotations

from datetime import date
from functools import lru_cache
from pathlib import Path
import struct
import sys
import zlib

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from yuktara_ui import (
    Accordion,
    AccordionItem,
    AdaptiveLayout,
    AdaptiveVariant,
    AdaptiveWorkspace,
    Alignment,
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
    Checkbox,
    Chip,
    Center,
    ColorTheme,
    Container,
    ContextMenu,
    CircularProgressIndicator,
    DataTable,
    DatePicker,
    Dialog,
    DisclosureGroup,
    Divider,
    Dropdown,
    EmptyState,
    FilePicker,
    FlowColumn,
    FlowRow,
    Form,
    FloatingActionButton,
    GroupBox,
    GoldenSplit,
    Grid,
    GridItem,
    Icon,
    IconButton,
    Image,
    KeyValueList,
    Label,
    LocalTheme,
    ListItem,
    ListTile,
    ListDetailItem,
    ListDetailPane,
    LazyColumn,
    LazyRow,
    MenuItem,
    MetricCard,
    Pagination,
    NativeTheme,
    NavigationDrawer,
    NavigationItem,
    NavigationScaffold,
    Popover,
    Positioned,
    ProgressBar,
    ProgressSteps,
    RangeSlider,
    RadioGroup,
    RichText,
    Responsive,
    ResponsiveVariant,
    ScrollView,
    Scaffold,
    Skeleton,
    Section,
    SearchBar,
    SecureField,
    SegmentedControl,
    Snackbar,
    Slider,
    Stepper,
    StatusIndicator,
    Spacer,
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
    audit_contrast,
    column,
    composable,
    contrast_failures,
    mutable_state_of,
    remember,
    row,
    run_app,
    stack,
)


def _showcase_section(title, *samples):
    section = column(
        Text(title, role="title"),
        Card(
            children=(column(*samples, spacing=12),),
            padding=16,
            spacing=0,
            variant="outlined",
        ),
        spacing=8,
        cross_align=Alignment.STRETCH,
    )
    section.key = f"showcase:{title}"
    return section


_SECTION_CATEGORIES = {
    "Layout primitives": "Layout",
    "Adaptive and virtualized layouts": "Layout",
    "Application shells and pane layouts": "Layout",
    "Actions": "Actions",
    "Text and forms": "Inputs",
    "Selection": "Inputs",
    "Forms and groups": "Inputs",
    "Navigation and loading patterns": "Navigation",
    "Navigation": "Navigation",
    "Data and disclosure": "Data",
    "Date and time": "Data",
    "Status and empty states": "Feedback",
    "Progress and details": "Feedback",
    "Feedback and progress": "Feedback",
    "Menus and overlays": "Feedback",
    "Sheet surface": "Feedback",
    "Content and surfaces": "Design system",
    "Color system and accessibility": "Design system",
}


def _section_matches(section, query):
    if not query:
        return True
    pending = [section]
    while pending:
        node = pending.pop()
        for value in (node.text, node.accessibility_label, node.accessibility_hint):
            if value and query in value.casefold():
                return True
        pending.extend(node.children)
    return False


class _PreviewFileDialog:
    def show_open_file_dialog(self, callback, **_kwargs):
        callback(("example.pdf",))


@lru_cache(maxsize=1)
def _preview_landscape():
    width, height = 160, 100
    pixels = bytearray()
    for y in range(height):
        row = bytearray((0,))
        for x in range(width):
            color = (207, 231, 247)
            if (x - 122) ** 2 + (y - 25) ** 2 < 13 ** 2:
                color = (255, 202, 112)
            if y >= 40 + abs(x - 80) // 5:
                color = (112, 160, 171)
            if y >= 60 + abs(x - 42) // 6:
                color = (91, 145, 117)
            if y >= 77:
                color = (67, 117, 91)
            row.extend(color)
        pixels.extend(row)

    def chunk(kind, data):
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data))
        )

    header = struct.pack(">2I5B", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(pixels))
        + chunk(b"IEND", b"")
    )


@composable
def App():
    appearance = remember(lambda: mutable_state_of("light"))
    high_contrast = remember(lambda: mutable_state_of(False))
    selected_category = remember(lambda: mutable_state_of("All"))
    search_query = remember(lambda: mutable_state_of(""))
    scheme = (
        f"{appearance.value}-high-contrast"
        if high_contrast.value and appearance.value != "system"
        else "light-high-contrast"
        if high_contrast.value
        else "light"
        if appearance.value == "system"
        else appearance.value
    )
    color_theme = ColorTheme.for_scheme(scheme)
    theme = color_theme.to_native_theme()

    with LocalTheme.provides(theme):
        return _build_gallery(
            theme,
            color_theme,
            appearance,
            high_contrast,
            selected_category,
            search_query,
        )


def _build_gallery(theme, color_theme, appearance, high_contrast, selected_category, search_query):
    sections = (
        _showcase_section(
            "Layout primitives",
            row(
                Container(
                    Text("Container"),
                    padding=12,
                    background=theme.surface_container_low,
                    radius=theme.radius_small,
                    accessibility_label="Styled container",
                ),
                Spacer(width=12),
                Divider(),
                spacing=8,
                cross_align=Alignment.CENTER,
                wrap=True,
                wrap_spacing=8,
            ),
            FlowRow(
                (Chip("Flow row", theme=theme), Chip("Wraps", theme=theme)),
                width=420,
                theme=theme,
            ),
            FlowColumn(
                (Text("Flow column"), Text("Wraps in narrow layouts")),
                width=240,
                theme=theme,
            ),
            Grid(
                (
                    GridItem(Card((Text("Grid item one"),), padding=8, theme=theme), row=0, column=0),
                    GridItem(Card((Text("Grid item two"),), padding=8, theme=theme), row=0, column=1),
                ),
                columns=2,
                min_column_width=120,
                width=360,
                theme=theme,
            ),
            GoldenSplit(
                Card((Text("Primary pane"),), padding=12, theme=theme),
                Card((Text("Secondary pane"),), padding=12, theme=theme),
                theme=theme,
            ),
            stack(
                Card((Text("Positioned overlay example"),), padding=12, theme=theme),
                Positioned(
                    Badge("Pinned", variant="primary", theme=theme),
                    right=8,
                    top=8,
                ),
                width=360,
                height=64,
            ),
        ),
        _showcase_section(
            "Adaptive and virtualized layouts",
            AdaptiveLayout.from_rules(
                compact=Text("Compact layout"),
                medium=Text("Medium layout"),
                expanded=Text("Expanded layout"),
                theme=theme,
            ),
            AdaptiveLayout(
                (
                    AdaptiveVariant(0, 0, Text("Explicit compact variant")),
                    AdaptiveVariant(900, 600, Text("Explicit expanded variant")),
                ),
                theme=theme,
            ),
            Responsive(
                (
                    ResponsiveVariant(0, Text("Responsive layout: compact")),
                    ResponsiveVariant(720, Text("Responsive layout: wide")),
                )
            ),
            BoxWithConstraints(
                lambda constraints: Text(
                    f"Available width: {constraints.max_width:g}"
                ),
                width=360,
                height=48,
                theme=theme,
            ),
            row(
                LazyColumn(
                    100,
                    lambda index: ListTile(f"Virtual row {index + 1}", theme=theme),
                    height=180,
                    item_height=48,
                    theme=theme,
                ),
                LazyRow(
                    40,
                    lambda index: Container(
                        Card((Text(f"Card {index + 1}"),), padding=8, theme=theme),
                        width=120,
                        height=72,
                    ),
                    width=360,
                    height=100,
                    item_width=120,
                    theme=theme,
                ),
                spacing=12,
                cross_align=Alignment.START,
                wrap=True,
                wrap_spacing=12,
            ),
        ),
        _showcase_section(
            "Application shells and pane layouts",
            Scaffold(
                content=Center(Text("Scaffold content")),
                top_bar=AppBar("Scaffold example", theme=theme),
                bottom_bar=Text("Status bar"),
                floating_action_button=FloatingActionButton(
                    "Add", size="small", theme=theme
                ),
                theme=theme,
            ),
            AdaptiveWorkspace(
                content=Card((Text("Workspace content"),), padding=12, theme=theme),
                sidebar=NavigationDrawer(
                    (NavigationItem("Files", icon="folder"),),
                    selected="Files",
                    theme=theme,
                ),
                inspector=Card((Text("Inspector"),), padding=12, theme=theme),
                theme=theme,
            ),
            ListDetailPane(
                (
                    ListDetailItem("Design", Text("Design details"), key="design"),
                    ListDetailItem("Engineering", Text("Engineering details"), key="engineering"),
                ),
                selected="design",
                theme=theme,
            ),
            NavigationScaffold(
                (
                    NavigationItem("Overview", icon="house"),
                    NavigationItem("Files", icon="folder"),
                ),
                content=Text("Adaptive navigation content"),
                selected="Overview",
                theme=theme,
            ),
        ),
        _showcase_section(
            "Actions",
            row(
                Button("Create", variant="primary", icon="plus", theme=theme),
                Button("Cancel", variant="secondary", theme=theme),
                Button("More options", variant="outline", theme=theme),
                Button("Learn more", variant="ghost", theme=theme),
                Button("Delete", variant="danger", theme=theme),
                spacing=8,
                wrap=True,
                wrap_spacing=8,
            ),
            row(
                Icon("activity", size=22, label="Activity", theme=theme),
                IconButton("search", "Search", theme=theme),
                IconButton("settings", "Settings", variant="tonal", theme=theme),
                FloatingActionButton("Create item", icon="plus", size="small", theme=theme),
                FloatingActionButton("New document", icon="plus", extended=True, theme=theme),
                Button("Saving", loading=True, theme=theme),
                spacing=8,
                cross_align=Alignment.CENTER,
                wrap=True,
                wrap_spacing=8,
            ),
        ),
        _showcase_section(
            "Text and forms",
            Label("Semantic label example", role="label", theme=theme),
            row(
                TextField(placeholder="Email address", width=260, theme=theme),
                SecureField(placeholder="Password", width=220, theme=theme),
                spacing=12,
                wrap=True,
                wrap_spacing=12,
            ),
            row(
                SearchBar(placeholder="Search components", width=260, theme=theme),
                Dropdown(
                    ("Design", "Engineering", "Product"),
                    value="Design",
                    width=220,
                    theme=theme,
                ),
                DataTable(
                    columns=("Project", "Owner"),
                    rows=(("Atlas", "Avery"), ("Orbit", "Morgan")),
                    selected_row=0,
                    theme=theme,
                ),
                spacing=12,
                wrap=True,
                wrap_spacing=12,
            ),
            TextArea(
                value="A short note about this project.",
                placeholder="Add a note",
                width=520,
                height=72,
                theme=theme,
            ),
        ),
        _showcase_section(
            "Selection",
            row(
                Checkbox("Include archived", checked=True, theme=theme),
                Switch("Notifications", checked=True, theme=theme),
                spacing=20,
                wrap=True,
                wrap_spacing=8,
            ),
            SegmentedControl(
                ("Day", "Week", "Month"),
                value="Week",
                theme=theme,
            ),
            RadioGroup(
                ("Personal", "Team"),
                value="Team",
                direction="row",
                theme=theme,
            ),
            Slider(value=68, width=260, label="Volume", theme=theme),
            RangeSlider(start=24, end=72, width=260, label="Price range", theme=theme),
            Stepper(value=2, minimum=1, maximum=8, label="Copies", theme=theme),
        ),
        _showcase_section(
            "Navigation and loading patterns",
            Breadcrumbs(
                ("Workspace", "Projects", "Atlas"),
                on_navigate=lambda _index: None,
                theme=theme,
            ),
            Pagination(page=3, page_count=12, on_change=lambda _page: None, theme=theme),
            row(
                Skeleton(140, 16, theme=theme),
                Skeleton(88, 16, radius=theme.radius_pill, theme=theme),
                spacing=12,
                cross_align=Alignment.CENTER,
            ),
        ),
        _showcase_section(
            "Status and empty states",
            row(
                StatusIndicator("All systems operational", "success", theme=theme),
                StatusIndicator("Review required", "warning", theme=theme),
                spacing=16,
                wrap=True,
                wrap_spacing=8,
            ),
            row(
                MetricCard("Active users", 1284, "+8.2% this week", "activity", theme),
                MetricCard("Open tasks", 36, "4 due today", "check", theme),
                spacing=12,
                wrap=True,
                wrap_spacing=12,
            ),
            EmptyState(
                "No reports yet",
                "Create a report to see project insights here.",
                icon="file-text",
                action=Button("Create report", theme=theme),
                theme=theme,
            ),
        ),
        _showcase_section(
            "Progress and details",
            ProgressSteps(
                ("Details", "Review", "Complete"),
                current=1,
                on_change=lambda _step: None,
                theme=theme,
            ),
            Callout(
                "Invite sent",
                "Avery will receive an email with access instructions.",
                intent="success",
                theme=theme,
            ),
            KeyValueList(
                (("Owner", "Avery Morgan"), ("Updated", "Today"), ("Visibility", "Team")),
                theme=theme,
            ),
        ),
        _showcase_section(
            "Content and surfaces",
            row(
                Chip("All", selected=True, variant="filter", theme=theme),
                Chip("Design", variant="outlined", theme=theme),
                Chip("Updated today", variant="assist", theme=theme),
                Badge("3 new", variant="primary", theme=theme),
                Badge("Synced", variant="success", theme=theme),
                spacing=8,
                wrap=True,
                wrap_spacing=8,
            ),
            row(
                Image(
                    _preview_landscape(),
                    alt="Illustrated landscape at sunset",
                    width=192,
                    height=120,
                    fit="cover",
                    radius=14,
                    theme=theme,
                ),
                column(
                    Text("Project cover", role="title"),
                    Text("Image with a cropped cover fit."),
                    spacing=6,
                ),
                spacing=12,
                cross_align=Alignment.CENTER,
                wrap=True,
                wrap_spacing=12,
            ),
            row(
                Avatar("Avery Johnson", initials="AJ", theme=theme),
                Avatar("Morgan Lee", initials="ML", size="large", theme=theme),
                spacing=12,
                cross_align=Alignment.CENTER,
            ),
            Card(
                children=(
                    ListTile(
                        "Avery Johnson",
                        subtitle="Product designer",
                        leading=Avatar("Avery Johnson", initials="AJ", theme=theme),
                        trailing=Badge("Available", variant="success", theme=theme),
                        show_divider=True,
                        theme=theme,
                    ),
                    ListTile(
                        "Morgan Lee",
                        subtitle="Frontend engineer",
                        leading=Avatar("Morgan Lee", initials="ML", theme=theme),
                        trailing=Badge("In a meeting", variant="warning", theme=theme),
                        theme=theme,
                    ),
                    ListItem(
                        "ListItem alias",
                        subtitle="Compatible with ListTile",
                        theme=theme,
                    ),
                ),
                padding=0,
                spacing=0,
                variant="outlined",
                theme=theme,
            ),
            row(
                Card(
                    children=(Text("Outlined card", role="title"), Text("A quiet content surface.")),
                    padding=16,
                    variant="outlined",
                    theme=theme,
                ),
                Card(
                    children=(Text("Filled card", role="title"), Text("Grouped related content.")),
                    padding=16,
                    variant="filled",
                    theme=theme,
                ),
                Surface(
                    children=(Text("Surface", role="title"), Text("A neutral container role.")),
                    variant="low",
                    padding=16,
                    theme=theme,
                ),
                spacing=12,
                wrap=True,
                wrap_spacing=12,
            ),
            RichText("Clear hierarchy, readable content, and restrained color.", theme=theme),
        ),
        _showcase_section(
            "Navigation",
            row(
                NavigationDrawer(
                    (
                        NavigationItem("Home", icon="house"),
                        NavigationItem("Projects", icon="folder"),
                        NavigationItem("Settings", icon="settings"),
                    ),
                    selected="Projects",
                    width=240,
                    theme=theme,
                ),
                cross_align=Alignment.START,
            ),
            AppBar(
                "Projects",
                subtitle="Your workspace",
                leading=IconButton("arrow-left", "Back", theme=theme),
                actions=(IconButton("plus", "Create project", theme=theme),),
                theme=theme,
            ),
            Tabs(
                (
                    TabItem("Overview", content="Project summary and recent activity."),
                    TabItem("Files", content="Project files and documents."),
                    TabItem("Activity", content="Recent project changes."),
                ),
                value="Overview",
                theme=theme,
            ),
        ),
        _showcase_section(
            "Feedback and progress",
            Alert(
                "Your changes are saved and synced.",
                title="All set",
                variant="success",
                theme=theme,
            ),
            row(
                ProgressBar(value=72, width=300, label="Upload progress", theme=theme),
                CircularProgressIndicator(value=0.72, label="Upload progress", theme=theme),
                CircularProgressIndicator(label="Loading", theme=theme),
                spacing=20,
                cross_align=Alignment.CENTER,
            ),
            Snackbar("Draft saved", action_label="Undo", theme=theme),
        ),
        _showcase_section(
            "Data and disclosure",
            Table(
                headers=("Name", "Role", "Status"),
                rows=(
                    ("Avery Johnson", "Designer", "Available"),
                    ("Morgan Lee", "Engineer", "In a meeting"),
                ),
                theme=theme,
            ),
            TreeView(
                (
                    TreeItem(
                        "Design system",
                        children=(
                            TreeItem("Components", key="components"),
                            TreeItem("Guidelines", key="guidelines"),
                        ),
                        key="design",
                    ),
                    TreeItem("Projects", key="projects"),
                ),
                expanded=("design",),
                selected="components",
                theme=theme,
            ),
            Accordion(
                (AccordionItem("Keyboard shortcuts", Text("Use arrow keys to navigate tabs."), expanded=True),),
                theme=theme,
            ),
            DisclosureGroup(
                "About this gallery",
                Text("Shared tokens keep components visually consistent."),
                expanded=True,
                theme=theme,
            ),
        ),
        _showcase_section(
            "Date and time",
            row(
                DatePicker(value=date(2026, 11, 29), width=260, theme=theme),
                Calendar(month=date(2026, 11, 1), value=date(2026, 11, 29), width=280, theme=theme),
                spacing=12,
                cross_align=Alignment.START,
                wrap=True,
                wrap_spacing=12,
            ),
        ),
        _showcase_section(
            "Forms and groups",
            Form(
                (
                    Section(
                        column(
                            TextField(value="Avery Johnson", placeholder="Name", width=300, theme=theme),
                            TextField(value="avery@example.com", placeholder="Email", width=300, theme=theme),
                            spacing=8,
                        ),
                        title="Profile",
                        theme=theme,
                    ),
                ),
                theme=theme,
            ),
            GroupBox(
                column(
                    Checkbox("Email updates", checked=True, theme=theme),
                    Switch("Private project", theme=theme),
                    spacing=8,
                ),
                title="Preferences",
                theme=theme,
            ),
        ),
        _showcase_section(
            "Menus and overlays",
            row(
                Dialog(
                    "Delete this project?",
                    content=Text("This action cannot be undone."),
                    actions=(
                        Button("Cancel", variant="ghost", theme=theme),
                        Button("Delete", variant="danger", theme=theme),
                    ),
                    width=420,
                    theme=theme,
                ),
                cross_align=Alignment.START,
            ),
            row(
                Popover(
                    column(
                        Text("Quick actions", role="title"),
                        Button("Rename", variant="ghost", theme=theme),
                        Button("Duplicate", variant="ghost", theme=theme),
                        spacing=4,
                    ),
                    width=240,
                    theme=theme,
                ),
                ContextMenu(
                    (
                        MenuItem("Open"),
                        MenuItem("Rename"),
                        MenuItem("Delete", disabled=True),
                    ),
                    width=220,
                    theme=theme,
                ),
                spacing=12,
                cross_align=Alignment.START,
            ),
            row(
                Tooltip("A short helpful hint", theme=theme),
                Toast("Link copied", variant="success", theme=theme),
                FilePicker(
                    _PreviewFileDialog(),
                    label="Choose a file",
                    filters=(("Documents", "*.pdf"),),
                    theme=theme,
                ),
                spacing=12,
                cross_align=Alignment.CENTER,
                wrap=True,
                wrap_spacing=12,
            ),
        ),
        _showcase_section(
            "Sheet surface",
            row(
                BottomSheet(
                    column(
                        Text("Share project", role="title"),
                        Text("Invite teammates or copy a link."),
                        row(
                            Button("Invite", variant="primary", theme=theme),
                            Button("Copy link", variant="outline", theme=theme),
                            spacing=8,
                        ),
                        spacing=12,
                    ),
                    title="Project actions",
                    width=520,
                    theme=theme,
                ),
                cross_align=Alignment.START,
            ),
        ),
    )

    colors = color_theme.colors
    contrast_results = audit_contrast(colors)
    failing_pairs = contrast_failures(colors)
    sections += (
        _showcase_section(
            "Color system and accessibility",
            Text(
                f"{color_theme.scheme.replace('-', ' ').title()} · "
                f"{len(contrast_results) - len(failing_pairs)}/{len(contrast_results)} "
                "contrast checks pass",
                role="body",
            ),
            row(
                *(
                    Container(
                        column(
                            Text(
                                name.replace("_", " ").title(),
                                role="label",
                                color=foreground.to_argb(),
                            ),
                            Text(
                                value.to_hex(),
                                role="caption",
                                color=foreground.to_argb(),
                            ),
                            spacing=4,
                        ),
                        width=144,
                        padding=12,
                        background=value.to_argb(),
                        radius=theme.radius_small,
                    )
                    for name, value, foreground in (
                        ("background", colors.background, colors.foreground),
                        ("surface", colors.surface, colors.foreground),
                        ("primary", colors.primary, colors.on_primary),
                        ("success", colors.success, colors.on_success),
                        ("warning", colors.warning, colors.on_warning),
                        ("danger", colors.danger, colors.on_danger),
                    )
                ),
                spacing=8,
                wrap=True,
                wrap_spacing=8,
            ),
            Text(
                "No contrast failures in the selected scheme."
                if not failing_pairs
                else "Contrast checks below the WCAG target: "
                + ", ".join(
                    f"{result.foreground} on {result.background} ({result.ratio:.1f}:1)"
                    for result in failing_pairs[:5]
                ),
                role="caption",
            ),
        ),
    )

    query = search_query.value.strip().casefold()
    visible_sections = tuple(
        section
        for section in sections
        if (
            selected_category.value == "All"
            or _SECTION_CATEGORIES.get(section.key.removeprefix("showcase:"), "")
            == selected_category.value
        )
        and _section_matches(section, query)
    )
    if not visible_sections:
        visible_sections = (
            _showcase_section(
                "No matching components",
                EmptyState(
                    "Nothing found",
                    "Try another search term or choose a different category.",
                    icon="search",
                    theme=theme,
                ),
            ),
        )

    category_controls = row(
        *(
            Button(
                category,
                variant="secondary" if category == selected_category.value else "ghost",
                on_click=lambda _event=None, value=category: setattr(
                    selected_category, "value", value
                ),
                theme=theme,
            )
            for category in (
                "All", "Layout", "Actions", "Inputs", "Navigation", "Data",
                "Feedback", "Design system",
            )
        ),
        spacing=4,
        wrap=True,
        wrap_spacing=4,
    )
    search = TextField(
        value=search_query.value,
        placeholder="Search components and examples",
        width=360,
        on_change=lambda value: setattr(search_query, "value", value),
        theme=theme,
    )
    appearance_controls = row(
        Button(
            "Light",
            variant="secondary" if appearance.value == "light" else "ghost",
            on_click=lambda _event=None: setattr(appearance, "value", "light"),
            theme=theme,
        ),
        Button(
            "Dark",
            variant="secondary" if appearance.value == "dark" else "ghost",
            on_click=lambda _event=None: setattr(appearance, "value", "dark"),
            theme=theme,
        ),
        Button(
            "System",
            variant="secondary" if appearance.value == "system" else "ghost",
            on_click=lambda _event=None: setattr(appearance, "value", "system"),
            theme=theme,
        ),
        Checkbox(
            "High contrast",
            checked=high_contrast.value,
            on_change=lambda value: setattr(high_contrast, "value", value),
            theme=theme,
        ),
        spacing=4,
        cross_align=Alignment.CENTER,
        wrap=True,
        wrap_spacing=4,
    )
    scroll_content = column(
        *visible_sections,
        spacing=24,
        padding=8,
        cross_align=Alignment.STRETCH,
    )
    viewport = ScrollView(
        scroll_content,
        width="100%",
        height="100%",
        theme=theme,
    ).build()
    viewport.weight = 1.0
    return Box(
        column(
            row(
                column(
                    Text("Yuktara UI", role="headline"),
                    Text("Component library · interactive reference", role="body"),
                    spacing=2,
                ),
                Spacer(width=24),
                search,
                spacing=16,
                cross_align=Alignment.CENTER,
                wrap=True,
                wrap_spacing=8,
            ),
            appearance_controls,
            category_controls,
            Divider(),
            viewport,
            width="100%",
            height="100%",
            padding=24,
            spacing=12,
            cross_align=Alignment.STRETCH,
        ),
        content_alignment=Alignment.STRETCH,
        background=theme.background,
    )


if __name__ == "__main__":
    run_app(App, title="Yuktara UI · Component Library", theme=NativeTheme())
