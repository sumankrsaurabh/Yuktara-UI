"""Open a complete interactive button gallery.

Run after installing the app dependencies:
    python examples/button_ruler_gallery.py
"""
from __future__ import annotations

from yuktara.theme import dp
import importlib.util
from pathlib import Path
import sys
from threading import Event, Thread

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from components import SplitButton, Switch, Text
from yuktara import ui
from components.extended import Stepper
from compose.runtime import NativeRuntime
from integrations import SDL3Window, renderer_frame
from layout import Alignment, Insets, LayoutNode
from rendering import RenderSize, SkiaRenderer
from yuktara.ui import Modifier
from yuktara.ui.lifecycle import composable, remember_state

WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 900
CANVAS = 0xFFF7F8FA
PANEL = 0xFFFFFFFF
INK = 0xFF17212B
MUTED = 0xFF667085


def _card(title: str, *children: LayoutNode, key: str | None = None) -> LayoutNode:
    return LayoutNode.column(
        Text(title, role="label", color=MUTED).build(),
        LayoutNode.row(
            *children,
            spacing=12,
            flex_wrap=True,
            wrap_spacing=12,
            cross_align=Alignment.CENTER,
        ),
        spacing=8,
        padding=Insets.all(12),
        background=PANEL,
        border_color=0xFFD8DEE6,
        border_width=1,
        radius=12,
        key=key,
    )


@composable
def build_button_gallery() -> LayoutNode:
    last_action = remember_state("Click any enabled button to see its action here.")
    notifications = remember_state(False)
    period = remember_state("Day")
    quantity = remember_state(1)
    alerts = remember_state(True)
    status = Text(
        last_action.value,
        role="body",
        color=MUTED,
    ).build()

    def action(label: str):
        def update(_event=None) -> None:
            last_action.value = f"Last activated: {label}"

        return update

    variants = tuple(
        factory(action(label), label, key=f"button-style-{factory.__name__}")
        for label, factory in (
            ("Primary", ui.Button),
            ("Tonal", ui.FilledTonalButton),
            ("Outlined", ui.OutlinedButton),
            ("Text", ui.TextButton),
            ("Elevated", ui.ElevatedButton),
        )
    )
    shapes = tuple(
        ui.FilledTonalButton(action(label), label, shape=shape)
        for label, shape in (
            ("Square", ui.Shapes.rectangle),
            ("Soft", ui.Shapes.medium),
            ("Squircle", ui.Shapes.squircle),
            ("Cut", ui.CutCornerShape(12 * dp)),
            ("Custom", ui.Shape.corners(20 * dp, 6 * dp, 20 * dp, 6 * dp)),
            ("Pill", ui.Shapes.pill),
        )
    )
    sizes = tuple(
        ui.Button(action(label), label, modifier=Modifier().height(dp(height)))
        for label, height in (("Small", 44), ("Medium", 52), ("Large", 60))
    )
    states = (
        ui.Button(action("Save"), content=lambda: (ui.Icon("save"), ui.Text("Save"))),
        ui.Button(action("Disabled"), "Disabled", enabled=False),
        ui.OutlinedButton(action("Next"), content=lambda: (ui.Text("Next"), ui.Icon("chevron-right"))),
    )
    icon_buttons = tuple(
        ui.IconButton(action(label), icon, content_description=label)
        for icon, label in (("plus", "Add"), ("search", "Search"), ("settings", "Settings"))
    )
    disabled_icon = ui.IconButton(action("Disabled"), "x", content_description="Close", enabled=False)
    floating_buttons = (
        ui.FloatingActionButton(action("Add"), "plus", content_description="Add"),
        ui.ExtendedFloatingActionButton(
            action("Create"), content=lambda: (ui.Icon("plus"), ui.Text("Create")),
        ),
    )
    def toggle_notifications(checked):
        notifications.value = checked
        action("Alerts on" if checked else "Alerts off")()

    toggle = ui.IconToggleButton(
        notifications.value, toggle_notifications,
        "bell", content_description="Alerts",
    )
    split_button = SplitButton(
        action("split primary"), "Publish",
        on_menu_click=action("split menu"), menu_label="More publish actions", key="split-button",
    ).build()
    menu_button = ui.OutlinedButton(
        action("menu"), content=lambda: (ui.Text("More actions"), ui.Icon("chevron-down")),
    )
    toolbar_buttons = tuple(
        ui.IconButton(action(label), icon, content_description=label)
        for icon, label in (("folder", "Open"), ("save", "Save"), ("x", "Close"))
    )
    def select_period(value):
        period.value = value
        action(value)()

    segmented = ui.SegmentedButton(
        period.value, select_period, options=("Day", "Week", "Month"), key="segmented-button",
    )

    def update_quantity(value):
        quantity.value = value
        action(f"stepper {value:g}")()

    stepper = Stepper(
        value=quantity.value,
        minimum=0,
        maximum=10,
        label="Quantity",
        on_change=update_quantity,
        key="stepper-button",
    ).build()

    def change_alerts(checked):
        alerts.value = checked
        action("notifications on" if checked else "notifications off")()

    switch = Switch(
        "Notifications",
        checked=alerts.value,
        on_change=change_alerts,
        key="toggle-switch",
    ).build()

    status_panel = LayoutNode.box(
        status,
        padding=Insets.all(12),
        background=0xFFEAF2FF,
        radius=12,
        key="button-gallery-status",
    )

    scroll_content = LayoutNode.column(
        Text("Complete button gallery", role="h3", color=INK).build(),
        _card("Button styles", *variants, key="button-variants"),
        _card("Shared shapes", *shapes, key="button-shapes"),
        _card("Small, medium, and large", *sizes, key="button-sizes"),
        _card("Icon and interaction states", *states, key="button-states"),
        _card("Icon buttons", *icon_buttons, disabled_icon, key="icon-button-variants"),
        _card("Floating action buttons", *floating_buttons, key="floating-button-variants"),
        _card(
            "Toggle, split, menu, and toolbar",
            toggle,
            split_button,
            menu_button,
            LayoutNode.row(*toolbar_buttons, spacing=6, cross_align=Alignment.CENTER),
            key="button-combinations",
        ),
        _card("Segmented control", segmented, key="segmented-button-card"),
        _card("Stepper", stepper, key="stepper-button-card"),
        _card("Switch", switch, key="toggle-switch-card"),
        _card(
            "Full-width button",
            ui.Button(
                action("full-width button"), "Expand to available space",
                modifier=Modifier().fillMaxWidth(),
                key="button-full-width",
            ),
            key="button-full-width-card",
        ),
        status_panel,
        spacing=14,
        padding=Insets.all(18),
    )

    scroll_node = LayoutNode.scroll(
        scroll_content,
        scroll_axis="vertical",
        accessibility_role="region",
        accessibility_label="Complete button gallery",
    )
    scroll_node.weight = 1

    body = LayoutNode.row(scroll_node, cross_align=Alignment.STRETCH)
    body.weight = 1
    header = LayoutNode.column(
        Text("Button library", role="title", color=INK).build(),
        Text(
            "Action buttons, icon slots and selection controls",
            role="caption",
            color=MUTED,
        ).build(),
        spacing=4,
        padding=Insets.symmetric(horizontal=20, vertical=12),
        height=78,
        background=PANEL,
    )
    return LayoutNode.column(
        header,
        body,
        background=CANVAS,
        accessibility_role="main",
        accessibility_label="Complete button gallery",
    )


def main() -> None:
    renderer = SkiaRenderer(RenderSize(WINDOW_WIDTH, WINDOW_HEIGHT))
    window = SDL3Window(
        "Yuktara UI — Complete Button Gallery",
        WINDOW_WIDTH,
        WINDOW_HEIGHT,
        resizable=True,
    )
    root = build_button_gallery()
    runtime = NativeRuntime(
        lambda: root,
        renderer,
        WINDOW_WIDTH,
        WINDOW_HEIGHT,
    )
    skia = renderer._module()
    watch = "--watch" in sys.argv[1:]
    stop_watcher = Event()
    watcher = None

    if watch:
        gallery_path = Path(__file__).resolve()
        observed_mtime = [gallery_path.stat().st_mtime_ns]
        reload_key = object()

        def reload_gallery() -> None:
            spec = importlib.util.spec_from_file_location(
                "_yuktara_button_gallery_reload", gallery_path
            )
            if spec is None or spec.loader is None:
                raise ImportError(f"cannot reload button gallery from {gallery_path}")
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)
            runtime.component._build_fn = module.build_button_gallery
            runtime.component.invalidate()
            print("Button gallery reloaded.")

        def watch_gallery() -> None:
            while not stop_watcher.wait(0.5):
                current_mtime = gallery_path.stat().st_mtime_ns
                if current_mtime != observed_mtime[0]:
                    observed_mtime[0] = current_mtime
                    runtime.scheduler.schedule(reload_key, reload_gallery)

        watcher = Thread(target=watch_gallery, name="button-gallery-reload", daemon=True)
        watcher.start()
        print(f"Watching {gallery_path} for changes.")

    try:
        window.run_runtime(
            runtime,
            lambda _app: renderer_frame(renderer, skia_module=skia),
        )
    finally:
        stop_watcher.set()
        if watcher is not None:
            watcher.join(timeout=1)


if __name__ == "__main__":
    main()
