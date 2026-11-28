"""
Yuktara-UI Complete Showcase (`examples/04_full_showcase.py`)

Demonstrates:
  - Top-level declarative imports (`from yuktara_ui import ...`)
  - Compose runtime: `@composable`, `mutable_state_of`, `remember`,
    `LocalTheme`, `LocalRules`, `Modifier`, `animate_float_as_state`
  - Layout & Adaptive: `row`, `column`, `Grid`, `GoldenSplit`,
    `AdaptiveLayout.from_rules`, `AdaptiveWorkspace`, `ListDetailPane`
  - Navigation & Chrome: `NavigationScaffold`, `NavigationDrawer`, `AppBar`, `Tabs`
  - Inputs & Selection: `Button`, `TextField`, `TextArea`, `Checkbox`, `Switch`,
    `Slider`, `SegmentedControl`, `RadioGroup`
  - Data, Media & Pickers: `DataTable`, `Accordion`, `LazyColumn`, `Badge`,
    `Chip`, `ProgressBar`, `Calendar`, `DatePicker`, `FilePicker`, `Image`
  - Overlays: `Dialog`, `Popover`, `Tooltip`, `ContextMenu`, `Alert`, `Toast`
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Callable

from yuktara_ui import (
    Accordion,
    AccordionItem,
    AdaptiveLayout,
    AdaptiveWorkspace,
    Alert,
    AppBar,
    Badge,
    Button,
    Calendar,
    Card,
    Checkbox,
    Chip,
    ContextMenu,
    DEFAULT_CLOCK,
    DataTable,
    DatePicker,
    Dialog,
    Divider,
    FilePicker,
    GoldenSplit,
    Grid,
    Image,
    Label,
    LayoutNode,
    LayoutRules,
    LazyColumn,
    ListDetailItem,
    ListDetailPane,
    ListTile,
    LocalRules,
    LocalTheme,
    MenuItem,
    Modifier,
    NativeTheme,
    NavigationDrawer,
    NavigationItem,
    NavigationScaffold,
    Popover,
    ProgressBar,
    RadioGroup,
    ScrollView,
    SegmentedControl,
    Slider,
    Surface,
    Switch,
    TabItem,
    Tabs,
    TextArea,
    TextField,
    Toast,
    Tooltip,
    animate_float_as_state,
    column,
    composable,
    flush_recompositions,
    mutable_state_of,
    remember,
    row,
)


class DemoFileDialogService:
    """Stub SDL3 file dialog service for standalone desktop previews."""

    def show_open_file_dialog(self, callback: Callable, **_kwargs) -> None:
        callback((r"C:\code\Yuktara-UI\design_tokens.json",), 0)

    def show_save_file_dialog(self, callback: Callable, **_kwargs) -> None:
        callback((r"C:\code\Yuktara-UI\exported_theme.json",), 0)

    def show_open_folder_dialog(self, callback: Callable, **_kwargs) -> None:
        callback((r"C:\code\Yuktara-UI",), -1)


# ---------------------------------------------------------------------------
# 1. Reactive Controls & Spring Animations (@composable + State + remember)
# ---------------------------------------------------------------------------
@composable
def ReactiveControlsSection() -> LayoutNode:
    theme = LocalTheme.current
    rules = LocalRules.current

    name = remember(lambda: mutable_state_of("Suman"))
    bio = remember(lambda: mutable_state_of("Building declarative native UIs in Python."))
    notifications = remember(lambda: mutable_state_of(True))
    high_contrast = remember(lambda: mutable_state_of(False))
    gain = remember(lambda: mutable_state_of(65.0))
    plan = remember(lambda: mutable_state_of("Pro"))
    role = remember(lambda: mutable_state_of("Maintainer"))
    selected_date = remember(lambda: mutable_state_of(date.today()))

    smooth_gain = animate_float_as_state(gain.value, spring=True)

    return Card(
        variant="outlined",
        theme=theme,
        children=[
            Label("1. Reactive Inputs, Selection & Spring Animation", role="title", theme=theme),
            Label(
                "Scoped recomposition via @composable, State[T], remember(), and animate_float_as_state().",
                role="caption",
                theme=theme,
            ),
            Divider(theme=theme),
            Grid(
                columns=2,
                width=640,
                theme=theme,
                children=[
                    TextField(
                        value=name.value,
                        placeholder="Display Name",
                        width=290,
                        on_change=lambda v: setattr(name, "value", v),
                        theme=theme,
                    ),
                    DatePicker(
                        value=selected_date.value,
                        min_date=date.today() - timedelta(days=30),
                        max_date=date.today() + timedelta(days=90),
                        width=290,
                        on_change=lambda d: setattr(selected_date, "value", d),
                        theme=theme,
                    ),
                ],
            ),
            TextArea(
                value=bio.value,
                placeholder="Write a short bio...",
                width=600,
                height=96,
                on_change=lambda v: setattr(bio, "value", v),
                theme=theme,
            ),
            row(
                Checkbox(
                    label="Enable desktop alerts",
                    checked=notifications.value,
                    on_change=lambda v: setattr(notifications, "value", v),
                    theme=theme,
                ),
                Switch(
                    label="High-contrast accent",
                    checked=high_contrast.value,
                    on_change=lambda v: setattr(high_contrast, "value", v),
                    theme=theme,
                ),
                spacing=rules.space(5),
                theme=theme,
            ),
            row(
                Label(f"Output Gain: {gain.value:.0f}%", role="label", theme=theme),
                Slider(
                    value=gain.value,
                    minimum=0,
                    maximum=100,
                    step=5,
                    width=260,
                    on_change=lambda v: setattr(gain, "value", v),
                    theme=theme,
                ),
                ProgressBar(value=smooth_gain.value, width=180, theme=theme),
                spacing=rules.space(3),
                theme=theme,
            ),
            row(
                SegmentedControl(
                    options=("Starter", "Pro", "Enterprise"),
                    value=plan.value,
                    on_change=lambda v: setattr(plan, "value", v),
                    theme=theme,
                ),
                RadioGroup(
                    options=("Contributor", "Maintainer", "Admin"),
                    value=role.value,
                    direction="row",
                    on_change=lambda v: setattr(role, "value", v),
                    theme=theme,
                ),
                spacing=rules.space(4),
                theme=theme,
            ),
            row(
                Button("Save Profile", variant="primary", icon="✓", theme=theme),
                Button("Preview", variant="secondary", theme=theme),
                Button("Export JSON", variant="outline", theme=theme),
                Button("Reset", variant="ghost", theme=theme),
                Button("Delete", variant="danger", theme=theme),
                Button("Syncing", variant="primary", loading=True, theme=theme),
                spacing=rules.space(2),
                theme=theme,
            ),
        ],
    ).build()


# ---------------------------------------------------------------------------
# 2. Data Display, Virtualized LazyColumn & Pickers (GoldenSplit 61.8 / 38.2)
# ---------------------------------------------------------------------------
def build_data_and_pickers_section(theme: NativeTheme) -> LayoutNode:
    dialog_service = DemoFileDialogService()

    table = DataTable(
        columns=("Package", "Responsibility", "Grid Rule", "Status"),
        rows=(
            ("native/core", "Tokens, Rules & Typography", "4pt / 8pt Grid", "Active"),
            ("native/compose", "State, Modifier & Animation", "Scoped Recompose", "Active"),
            ("native/widgets", "Controls, Pickers & Overlays", "32 / 40 / 48 px", "Active"),
            ("widgets/lazy.py", "Viewport Virtualization", "Windowed Overscan", "Active"),
        ),
        theme=theme,
    )

    accordion = Accordion(
        items=(
            AccordionItem(
                title="4pt Grid & Golden Ratio Proportions",
                content=Label(
                    "LayoutRules derives every padding, height, and split ratio from a single grid.",
                    theme=theme,
                ),
                expanded=True,
            ),
            AccordionItem(
                title="Keyboard & Accessibility Semantics",
                content=Label(
                    "Every widget exposes ARIA-equivalent roles, labels, and arrow/Enter/Space bindings.",
                    theme=theme,
                ),
            ),
        ),
        theme=theme,
    )

    lazy_events = LazyColumn(
        count=10_000,
        item_height=36.0,
        height=180.0,
        item_content=lambda idx: ListTile(
            title=f"Event #{idx + 1:05d}",
            subtitle="Composed only when visible inside the viewport window",
            trailing=Badge(text="OK", variant="success", theme=theme),
            dense=True,
            theme=theme,
        ),
        theme=theme,
    )

    major_pane = column(
        Label("2. Data Display, Badges, Chips & Virtualized LazyColumn", role="title", theme=theme),
        row(
            Badge(text="v3.3 Compose", variant="primary", theme=theme),
            Badge(text="Stable", variant="success", theme=theme),
            Badge(text="Beta", variant="warning", theme=theme),
            Badge(text="Critical", variant="danger", theme=theme),
            Chip(label="Python 3.15", selected=True, theme=theme),
            Chip(label="Skia / SDL3", theme=theme),
            Chip(label="Material 3 Tokens", theme=theme),
            theme=theme,
        ),
        table,
        accordion,
        Label("10,000-Row Virtualized LazyColumn:", role="label", theme=theme),
        lazy_events,
        theme=theme,
    )

    minor_pane = Surface(
        variant="low",
        theme=theme,
        children=[
            Label("Calendar, FilePicker & Media", role="title", theme=theme),
            Calendar(value=date.today(), theme=theme),
            FilePicker(
                dialog_service=dialog_service,
                mode="open",
                label="Open Theme JSON",
                filters=(("JSON Files", "*.json"),),
                theme=theme,
            ),
            FilePicker(
                dialog_service=dialog_service,
                mode="save",
                label="Save Snapshot",
                theme=theme,
            ),
            Image(
                source="yuktara_ui/native/assets/banner_preview.png",
                alt="Golden ratio preview artwork",
                width=240,
                golden_aspect=True,
                theme=theme,
            ),
        ],
    )

    return GoldenSplit(major=major_pane, minor=minor_pane, theme=theme).build()


# ---------------------------------------------------------------------------
# 3. Overlays, Modifier Pipeline & Master-Detail Adaptive Layout
# ---------------------------------------------------------------------------
def build_overlays_and_adaptive_section(theme: NativeTheme) -> LayoutNode:
    styled_banner = (
        Modifier()
        .padding(16)
        .background(theme.primary_soft, radius=theme.radius_large)
        .border(1, theme.primary, radius=theme.radius_large)
        .apply(
            Label(
                "Styled via Modifier().padding(16).background().border()",
                role="label",
                theme=theme,
            ).build(),
            theme,
        )
    )

    master_detail = ListDetailPane(
        items=(
            ListDetailItem(
                label="Design Tokens",
                subtitle="Color, typography & radius scales",
                content=Card(
                    variant="filled",
                    theme=theme,
                    children=[
                        Label("Design Tokens Inspector", role="title", theme=theme),
                        Label(
                            "Semantic roles map surface containers, primary accents, and outline hairlines.",
                            constrain_measure=True,
                            theme=theme,
                        ),
                    ],
                ),
            ),
            ListDetailItem(
                label="Modifier Chains",
                subtitle="Order-dependent layout & draw pipeline",
                content=styled_banner,
            ),
        ),
        theme=theme,
    )

    overlays_preview = column(
        Label("3. Overlays, Alerts, Toasts, Menus & Master-Detail", role="title", theme=theme),
        Alert(
            title="All Modules Synchronized",
            message="Every widget module adheres to LayoutRules and NativeTheme.",
            variant="success",
            theme=theme,
        ),
        row(
            Toast(message="Saved changes to workspace", variant="info", theme=theme),
            Tooltip(text="Keyboard shortcut: Ctrl+S", theme=theme),
            Popover(
                content=Label("Anchored popover content surface", theme=theme),
                theme=theme,
            ),
            theme=theme,
        ),
        row(
            ContextMenu(
                items=(
                    MenuItem(label="Duplicate Component", shortcut="Ctrl+D"),
                    MenuItem(label="Inspect Layout Bounds", shortcut="Ctrl+I"),
                    MenuItem(label="Remove", disabled=True),
                ),
                theme=theme,
            ),
            Dialog(
                title="Confirm Deployment",
                content=Label("Publish component package v3.3 to registry?", theme=theme),
                actions=(
                    Button("Cancel", variant="ghost", theme=theme),
                    Button("Publish", variant="primary", theme=theme),
                ),
                theme=theme,
            ),
            theme=theme,
        ),
        master_detail,
        theme=theme,
    )

    return AdaptiveLayout.from_rules(
        compact=overlays_preview,
        expanded=AdaptiveWorkspace(
            content=overlays_preview,
            inspector=Surface(
                variant="outlined",
                theme=theme,
                children=[
                    Label("Auxiliary Inspector", role="title", theme=theme),
                    Label("Shown automatically on expanded viewports.", role="caption", theme=theme),
                ],
            ),
            theme=theme,
        ),
        theme=theme,
    ).build()


# ---------------------------------------------------------------------------
# Root Application Assembly
# ---------------------------------------------------------------------------
def build_showcase_app(theme: NativeTheme | None = None) -> LayoutNode:
    resolved_theme = theme or NativeTheme()
    rules = getattr(resolved_theme, "rules", LayoutRules())

    with LocalTheme.provides(resolved_theme):
        with LocalRules.provides(rules):
            tabs = Tabs(
                tabs=(
                    TabItem(
                        label="Controls & State",
                        content=ScrollView(
                            child=column(
                                ReactiveControlsSection(),
                                build_data_and_pickers_section(resolved_theme),
                                spacing=rules.space(4),
                                theme=resolved_theme,
                            ),
                            height=760,
                            theme=resolved_theme,
                        ),
                    ),
                    TabItem(
                        label="Overlays & Adaptive",
                        content=build_overlays_and_adaptive_section(resolved_theme),
                    ),
                ),
                theme=resolved_theme,
            )

            app_bar = AppBar(
                title="Yuktara-UI Component Showcase",
                subtitle="Declarative Python UI Framework • LayoutRules + Reactive State",
                actions=(
                    Badge(text="60 FPS", variant="primary", theme=resolved_theme),
                    Button("Run Demo", size="small", theme=resolved_theme),
                ),
                theme=resolved_theme,
            )

            workspace = column(
                app_bar,
                tabs,
                spacing=rules.space(3),
                theme=resolved_theme,
            )

            return NavigationScaffold(
                items=(
                    NavigationItem(label="All Components", icon="◈"),
                    NavigationItem(label="Design Rules", icon="⊞"),
                    NavigationItem(label="Compose Runtime", icon="⚡"),
                ),
                selected="All Components",
                content=workspace,
                theme=resolved_theme,
            ).build()


if __name__ == "__main__":
    root = build_showcase_app()

    # Step one animation & recomposition frame tick
    DEFAULT_CLOCK.tick(0.016)
    recomposed = flush_recompositions()

    print(f"Built root LayoutNode: kind={root.kind!r}, role={root.accessibility_role!r}")
    print(f"Top-level children: {len(root.children)}, recomposed scopes: {recomposed}")