"""Runnable gallery for the native widgets and Compose-style runtime."""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
import sys
from typing import Callable

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if (PROJECT_ROOT / "yuktara_ui").is_dir():
    sys.path.insert(0, str(PROJECT_ROOT))

from yuktara_ui.design_rules import LayoutRules
from yuktara_ui.native.compose.animations import DEFAULT_CLOCK, animate_float_as_state
from yuktara_ui.native.compose.composition_local import LocalRules, LocalTheme
from yuktara_ui.native.compose.modifier import Modifier
from yuktara_ui.native.compose.state import (
    composable,
    flush_recompositions,
    mutable_state_of,
    remember,
)
from yuktara_ui.native.core.theme import NativeTheme
from yuktara_ui.native.layout import LayoutNode
from yuktara_ui.native.widgets import (
    Accordion,
    AccordionItem,
    AdaptiveLayout,
    AdaptiveVariant,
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
    DataTable,
    DatePicker,
    Dialog,
    Divider,
    FilePicker,
    Grid,
    Image,
    Label,
    ListDetailItem,
    ListDetailPane,
    ListTile,
    MenuItem,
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
    column,
    row,
)
from yuktara_ui.native.widgets.containers import GoldenSplit
from yuktara_ui.native.widgets.lazy import LazyColumn


class DemoFileDialogService:
    """Return predictable selections without opening a native file dialog."""

    def show_open_file_dialog(self, callback: Callable, **_kwargs) -> None:
        callback((str(Path(__file__).with_name("design_tokens.json")),), 0)

    def show_save_file_dialog(self, callback: Callable, **_kwargs) -> None:
        callback((str(Path(__file__).with_name("exported_theme.json")),), 0)

    def show_open_folder_dialog(self, callback: Callable, **_kwargs) -> None:
        callback((str(Path(__file__).parent),), 0)


@composable
def ReactiveControlsSection() -> LayoutNode:
    theme = LocalTheme.current
    rules = LocalRules.current

    name = remember(lambda: mutable_state_of("Suman"))
    bio = remember(lambda: mutable_state_of("Building declarative native UIs in Python."))
    notifications = remember(lambda: mutable_state_of(True))
    high_contrast = remember(lambda: mutable_state_of(False))
    volume = remember(lambda: mutable_state_of(65.0))
    plan = remember(lambda: mutable_state_of("Pro"))
    role = remember(lambda: mutable_state_of("Maintainer"))
    selected_date = remember(lambda: mutable_state_of(date.today()))
    animated_volume = animate_float_as_state(volume.value, spring=True)

    return Card(
        variant="outlined",
        theme=theme,
        children=[
            Label("1. Reactive Inputs, Selection & Spring Animation", role="title", theme=theme),
            Label(
                "Powered by @composable, State[T], remember(), and animate_float_as_state().",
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
                        on_change=lambda value: setattr(name, "value", value),
                        theme=theme,
                    ),
                    DatePicker(
                        value=selected_date.value,
                        min_date=date.today() - timedelta(days=30),
                        max_date=date.today() + timedelta(days=90),
                        width=290,
                        on_change=lambda value: setattr(selected_date, "value", value),
                        theme=theme,
                    ),
                ],
            ),
            TextArea(
                value=bio.value,
                placeholder="Write a short bio...",
                width=600,
                height=96,
                on_change=lambda value: setattr(bio, "value", value),
                theme=theme,
            ),
            row(
                Checkbox(
                    label="Enable desktop alerts",
                    checked=notifications.value,
                    on_change=lambda value: setattr(notifications, "value", value),
                    theme=theme,
                ),
                Switch(
                    label="High-contrast accent",
                    checked=high_contrast.value,
                    on_change=lambda value: setattr(high_contrast, "value", value),
                    theme=theme,
                ),
                spacing=rules.space(5),
                theme=theme,
            ),
            row(
                Label(f"Output Gain: {volume.value:.0f}%", role="label", theme=theme),
                Slider(
                    value=volume.value,
                    minimum=0,
                    maximum=100,
                    step=5,
                    width=260,
                    on_change=lambda value: setattr(volume, "value", value),
                    theme=theme,
                ),
                ProgressBar(value=animated_volume.value, width=180, theme=theme),
                spacing=rules.space(3),
                theme=theme,
            ),
            row(
                SegmentedControl(
                    options=("Starter", "Pro", "Enterprise"),
                    value=plan.value,
                    on_change=lambda value: setattr(plan, "value", value),
                    theme=theme,
                ),
                RadioGroup(
                    options=("Contributor", "Maintainer", "Admin"),
                    value=role.value,
                    direction="row",
                    on_change=lambda value: setattr(role, "value", value),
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


def build_data_and_pickers_section(theme: NativeTheme) -> LayoutNode:
    dialog_service = DemoFileDialogService()
    table = DataTable(
        columns=("Module", "Role", "Grid Rule", "Status"),
        rows=(
            ("buttons.py", "Interactive Controls", "32 / 40 / 48 px", "Ready"),
            ("surfaces.py", "Containers & AppBar", "48 / 64 / 96 px", "Ready"),
            ("pickers.py", "Calendar & FilePicker", "280 px canonical", "Ready"),
            ("lazy.py", "Virtualized List", "Windowed overscan", "Ready"),
        ),
        theme=theme,
    )
    accordion = Accordion(
        items=(
            AccordionItem(
                title="Spatial Grid & Golden Ratio Rules",
                content=Label("Spacing uses the 4pt/8pt grid and phi proportions.", theme=theme),
                expanded=True,
            ),
            AccordionItem(
                title="Accessibility & Keyboard Navigation",
                content=Label(
                    "Interactive widgets expose semantic roles and keyboard behavior.",
                    theme=theme,
                ),
            ),
        ),
        theme=theme,
    )
    lazy_logs = LazyColumn(
        count=10_000,
        item_height=36.0,
        height=180.0,
        item_content=lambda index: ListTile(
            title=f"Event #{index + 1:05d}",
            subtitle="Virtualized row composed inside the viewport window",
            trailing=Badge(text="OK", variant="success", theme=theme),
            dense=True,
            theme=theme,
        ),
        theme=theme,
    )
    major_pane = column(
        Label("2. Data Display, Badges, Chips & Virtualized LazyColumn", role="title", theme=theme),
        row(
            Badge(text="v2.0 Compose", variant="primary", theme=theme),
            Badge(text="Stable", variant="success", theme=theme),
            Badge(text="Beta", variant="warning", theme=theme),
            Badge(text="Critical", variant="danger", theme=theme),
            Chip(label="Python 3.12+", selected=True, theme=theme),
            Chip(label="Skia / SDL3", theme=theme),
            Chip(label="Material 3 Tokens", theme=theme),
            theme=theme,
        ),
        table,
        accordion,
        Label("10,000-Row Virtualized LazyColumn:", role="label", theme=theme),
        lazy_logs,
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
                source="assets/banner_preview.png",
                alt="Golden ratio preview artwork",
                width=240,
                golden_aspect=True,
                theme=theme,
            ),
        ],
    )
    return GoldenSplit(major=major_pane, minor=minor_pane, theme=theme).build()


def build_overlays_and_adaptive_section(theme: NativeTheme) -> LayoutNode:
    master_detail = ListDetailPane(
        items=(
            ListDetailItem(
                key="tokens",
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
                key="modifiers",
                label="Modifier Chains",
                subtitle="Order-dependent layout & draw pipeline",
                content=Modifier()
                .padding(16)
                .background(theme.primary_soft, radius=theme.radius_large)
                .border(1, theme.primary, radius=theme.radius_large)
                .apply(
                    Label("Styled via Modifier().padding().background().border()", theme=theme).build(),
                    theme,
                ),
            ),
        ),
        theme=theme,
    )
    overlays_preview = column(
        Label("3. Overlays, Alerts, Toasts, Menus & Master-Detail", role="title", theme=theme),
        Alert(
            title="All Modules Synchronized",
            message="Widgets follow LayoutRules and NativeTheme.",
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
                content=Label("Publish component package v2.0 to registry?", theme=theme),
                actions=(
                    Button("Cancel", variant="ghost", theme=theme),
                    Button("Publish", variant="primary", theme=theme),
                ),
                theme=theme,
            ),
            theme=theme,
        ),
        NavigationDrawer(
            header=Label("Yuktara UI", role="headline", theme=theme),
            items=(
                NavigationItem(label="All Components", icon="◈"),
                NavigationItem(label="Design Rules", icon="⊞"),
                NavigationItem(label="Compose Runtime", icon="⚡"),
            ),
            selected="All Components",
            theme=theme,
        ),
        master_detail,
        theme=theme,
    )
    expanded_workspace = AdaptiveWorkspace(
        content=overlays_preview,
        sidebar=Surface(
            variant="outlined",
            theme=theme,
            children=[Label("Workspace Navigation", role="title", theme=theme)],
        ),
        inspector=Surface(
            variant="outlined",
            theme=theme,
            children=[
                Label("Auxiliary Inspector", role="title", theme=theme),
                Label("Shown automatically on expanded viewports.", role="caption", theme=theme),
            ],
        ),
        theme=theme,
    )
    rules = getattr(theme, "rules", LayoutRules())
    return AdaptiveLayout(
        variants=(
            AdaptiveVariant(0, 0, overlays_preview),
            AdaptiveVariant(rules.expanded_min_width, rules.expanded_min_height, expanded_workspace),
        ),
        theme=theme,
    ).build()


def build_showcase_app(theme: NativeTheme | None = None) -> LayoutNode:
    resolved_theme = theme or NativeTheme()
    rules = getattr(resolved_theme, "rules", LayoutRules())

    with LocalTheme.provides(resolved_theme), LocalRules.provides(rules):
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
        return NavigationScaffold(
            items=(
                NavigationItem(label="All Components", icon="◈"),
                NavigationItem(label="Design Rules", icon="⊞"),
                NavigationItem(label="Compose Runtime", icon="⚡"),
            ),
            selected="All Components",
            content=column(app_bar, tabs, spacing=rules.space(2), theme=resolved_theme),
            theme=resolved_theme,
        ).build()


if __name__ == "__main__":
    root = build_showcase_app()
    DEFAULT_CLOCK.tick(0.016)
    recomposed = flush_recompositions()
    print(f"Built root LayoutNode: kind={root.kind!r}, role={root.accessibility_role!r}")
    print(f"Top-level children: {len(root.children)}, recomposed scopes: {recomposed}")