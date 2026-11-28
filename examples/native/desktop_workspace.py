"""Runnable native desktop workspace built with Yuktara-UI."""
from __future__ import annotations

from datetime import date

from yuktara_ui import (
    AppBar,
    Badge,
    Button,
    Card,
    Checkbox,
    DataTable,
    DatePicker,
    Dialog,
    Divider,
    GoldenSplit,
    Label,
    LayoutNode,
    LazyColumn,
    ListTile,
    LocalRules,
    LocalTheme,
    NativeTheme,
    NavigationItem,
    NavigationScaffold,
    ProgressBar,
    SegmentedControl,
    Slider,
    Surface,
    Switch,
    TextField,
    Toast,
    animate_float_as_state,
    column,
    composable,
    mutable_state_of,
    remember,
    row,
)
from yuktara_ui.native.compose.runtime import DesktopApp
from yuktara_ui.native.overlays import OverlayManager


@composable
def WorkspaceScreen(overlays: OverlayManager) -> LayoutNode:
    theme = LocalTheme.current
    rules = LocalRules.current

    active_tab = remember(lambda: mutable_state_of("Overview"))
    project_name = remember(lambda: mutable_state_of("Yuktara Studio"))
    build_target = remember(lambda: mutable_state_of("Release"))
    auto_save = remember(lambda: mutable_state_of(True))
    strict_lint = remember(lambda: mutable_state_of(True))
    cpu_budget = remember(lambda: mutable_state_of(70.0))
    release_date = remember(lambda: mutable_state_of(date.today()))

    smooth_cpu = animate_float_as_state(cpu_budget.value, spring=True)

    def trigger_save(_event=None) -> None:
        overlays.show_toast(
            Toast(
                message=f"Saved '{project_name.value}' ({build_target.value})",
                variant="success",
                theme=theme,
            )
        )

    def trigger_deploy(_event=None) -> None:
        modal_id_box: list[object] = []

        def close_modal(_event=None) -> None:
            if modal_id_box:
                overlays.dismiss(modal_id_box[0])

        dialog = Dialog(
            title="Deploy Production Build",
            content=Label(
                f"Package '{project_name.value}' for {build_target.value} release?",
                theme=theme,
            ),
            actions=(
                Button("Cancel", variant="ghost", on_click=close_modal, theme=theme),
                Button(
                    "Confirm Deploy",
                    variant="primary",
                    on_click=lambda _event=None: (close_modal(), trigger_save()),
                    theme=theme,
                ),
            ),
            theme=theme,
        )
        modal_id_box.append(overlays.show_dialog(dialog))

    app_bar = AppBar(
        title=project_name.value or "Untitled Workspace",
        subtitle="Native Desktop Application • Skia + SDL3",
        actions=(
            Badge(text=build_target.value, variant="primary", theme=theme),
            Button("Save", variant="outline", size="small", on_click=trigger_save, theme=theme),
            Button("Deploy", variant="primary", size="small", on_click=trigger_deploy, theme=theme),
        ),
        theme=theme,
    )

    editor_card = Card(
        variant="outlined",
        theme=theme,
        children=[
            Label("Project Configuration", role="title", theme=theme),
            Divider(theme=theme),
            row(
                TextField(
                    value=project_name.value,
                    placeholder="Project Name",
                    width=280,
                    on_change=lambda value: setattr(project_name, "value", value),
                    theme=theme,
                ),
                DatePicker(
                    value=release_date.value,
                    width=240,
                    on_change=lambda value: setattr(release_date, "value", value),
                    theme=theme,
                ),
                spacing=rules.space(3),
                theme=theme,
            ),
            row(
                SegmentedControl(
                    options=("Debug", "Staging", "Release"),
                    value=build_target.value,
                    on_change=lambda value: setattr(build_target, "value", value),
                    theme=theme,
                ),
                Checkbox(
                    label="Auto-save workspace",
                    checked=auto_save.value,
                    on_change=lambda value: setattr(auto_save, "value", value),
                    theme=theme,
                ),
                Switch(
                    label="Strict layout audit",
                    checked=strict_lint.value,
                    on_change=lambda value: setattr(strict_lint, "value", value),
                    theme=theme,
                ),
                spacing=rules.space(4),
                theme=theme,
            ),
            row(
                Label(f"Render Budget: {cpu_budget.value:.0f}%", role="label", theme=theme),
                Slider(
                    value=cpu_budget.value,
                    minimum=10,
                    maximum=100,
                    step=5,
                    width=260,
                    on_change=lambda value: setattr(cpu_budget, "value", value),
                    theme=theme,
                ),
                ProgressBar(value=smooth_cpu.value, width=180, theme=theme),
                spacing=rules.space(3),
                theme=theme,
            ),
        ],
    )

    activity_stream = Card(
        variant="filled",
        theme=theme,
        children=[
            Label("Live Build Stream (5,000 Virtualized Entries)", role="title", theme=theme),
            LazyColumn(
                count=5_000,
                item_height=36.0,
                height=240.0,
                item_content=lambda index: ListTile(
                    title=f"Step #{index + 1:04d} — Compiled target",
                    subtitle="Layout & Skia paint verified",
                    trailing=Badge(text="PASS", variant="success", theme=theme),
                    dense=True,
                    theme=theme,
                ),
                theme=theme,
            ),
        ],
    )

    inspector_pane = Surface(
        variant="low",
        theme=theme,
        children=[
            Label("System Metrics", role="title", theme=theme),
            DataTable(
                columns=("Metric", "Value"),
                rows=(
                    ("Target", build_target.value),
                    ("Release Date", release_date.value.isoformat()),
                    ("Auto-Save", "Enabled" if auto_save.value else "Off"),
                    ("Strict Audit", "Active" if strict_lint.value else "Off"),
                ),
                theme=theme,
            ),
        ],
    )

    main_body = GoldenSplit(
        major=column(editor_card, activity_stream, spacing=rules.space(4), theme=theme),
        minor=inspector_pane,
        theme=theme,
    )

    shell_content = column(
        app_bar,
        main_body,
        spacing=rules.space(3),
        theme=theme,
    )

    return NavigationScaffold(
        items=(
            NavigationItem(label="Overview", icon="◈"),
            NavigationItem(label="Builds", icon="⚡"),
            NavigationItem(label="Settings", icon="⚙"),
        ),
        selected=active_tab.value,
        on_select=lambda item: setattr(active_tab, "value", item.label),
        content=shell_content,
        theme=theme,
    ).build()


def main() -> None:
    app = DesktopApp(
        title="Yuktara Studio — Native Desktop App",
        width=1280,
        height=800,
        theme=NativeTheme(),
    )
    app.run(lambda: WorkspaceScreen(app.overlays))


if __name__ == "__main__":
    main()