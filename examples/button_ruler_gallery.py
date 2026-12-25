"""Open a complete interactive button gallery.

Run after installing the app dependencies:
    python examples/button_ruler_gallery.py
"""
from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
from threading import Event, Thread

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from component import Button, FloatingActionButton, IconButton, Switch, Text
from components.button import SplitButton, ToggleButton
from components.extended import Stepper
from components.selection import SegmentedControl
from compose.runtime import NativeRuntime
from integrations import SDL3Window, renderer_frame
from layout import Alignment, Insets, LayoutNode
from rendering import RenderSize, SkiaRenderer

WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 900
CANVAS = 0xFFF7F8FA
PANEL = 0xFFFFFFFF
INK = 0xFF17212B
MUTED = 0xFF667085


def _button(
    label: str,
    *,
    key: str,
    on_click=None,
    **options,
) -> LayoutNode:
    return Button(label, on_click=on_click, key=key, **options).build()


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


def build_button_gallery() -> LayoutNode:
    status = Text(
        "Click any enabled button to see its action here.",
        role="body",
        color=MUTED,
    ).build()

    def action(label: str):
        def update(_event=None) -> None:
            status.text = f"Last activated: {label}"

        return update

    variants = tuple(
        _button(
            label,
            variant=style,
            key=f"button-style-{style}",
            on_click=action(f"style={style}"),
        )
        for label, style in (
            ("Primary", "primary"),
            ("Secondary", "secondary"),
            ("Outline", "outline"),
            ("Ghost", "ghost"),
            ("Destructive", "danger"),
            ("Text", "text"),
        )
    )

    sizes = tuple(
        _button(
            f"{size.title()} button",
            size=size,
            key=f"button-size-{size}",
            on_click=action(f"size={size}"),
        )
        for size in ("small", "medium", "large")
    )

    states = (
        _button(
            "Leading icon",
            icon="check",
            key="button-leading-icon",
            on_click=action("leading icon"),
        ),
        _button(
            "Trailing icon",
            trailing_icon="chevron-down",
            key="button-trailing-icon",
            on_click=action("trailing icon"),
        ),
        _button(
            "Both icons",
            icon="check",
            trailing_icon="chevron-down",
            key="button-both-icons",
            on_click=action("both icons"),
        ),
        _button("Loading", loading=True, key="button-loading"),
        _button("Disabled", disabled=True, key="button-disabled"),
    )

    icon_buttons = tuple(
        IconButton(
            icon=icon,
            label=f"{variant.title()} {icon}",
            variant=variant,
            key=(
                f"icon-button-{icon}"
                if variant == "standard" and icon == "close"
                else f"icon-button-{variant}"
            ),
            on_click=action(f"icon button {variant}"),
        ).build()
        for icon, variant in (
            ("search", "standard"),
            ("check", "filled"),
            ("house", "outlined"),
        )
    )
    disabled_icon = IconButton(
        icon="settings",
        label="Disabled settings",
        variant="outlined",
        disabled=True,
        key="icon-button-disabled",
    ).build()

    floating_buttons = tuple(
        FloatingActionButton(
            label=f"{size.title()} floating action",
            icon="plus",
            size=size,
            key=f"fab-{size}",
            on_click=action(f"floating action size={size}"),
        ).build()
        for size in ("small", "regular", "large")
    )
    floating_buttons += (
        FloatingActionButton(
            label="Create item",
            icon="plus",
            extended=True,
            key="fab-extended",
            on_click=action("extended floating action"),
        ).build(),
        FloatingActionButton(
            label="Disabled action",
            disabled=True,
            key="fab-disabled",
        ).build(),
    )

    toggle = ToggleButton(
        "Favorites",
        on_change=lambda selected: action(
            "selected" if selected else "unselected"
        )(),
        key="toggle-button",
    ).build()

    split_button = SplitButton(
        "Publish",
        on_click=action("split primary"),
        on_menu_click=action("split menu"),
        menu_label="More publish actions",
        key="split-button",
    ).build()

    menu_button = _button(
        "More actions",
        variant="outline",
        trailing_icon="chevron-down",
        key="menu-button",
        on_click=action("menu"),
    )

    toolbar_buttons = tuple(
        IconButton(
            icon,
            label,
            variant="standard",
            shape="compact",
            key=f"toolbar-{icon}",
            on_click=action(f"toolbar {icon}"),
        ).build()
        for icon, label in (
            ("chevron-left", "Back"),
            ("menu", "Menu"),
            ("search", "Search"),
            ("plus", "Add"),
            ("ellipsis", "More"),
        )
    )

    segmented = SegmentedControl(
        ("Day", "Week", "Month"),
        value="Day",
        on_change=lambda value: action(f"segment {value}")(),
        key="segmented-button",
    ).build()

    stepper = Stepper(
        value=1,
        minimum=0,
        maximum=10,
        label="Quantity",
        on_change=lambda value: action(f"stepper {value:g}")(),
        key="stepper-button",
    ).build()

    switch = Switch(
        "Notifications",
        checked=True,
        on_change=lambda checked: action(
            "notifications on" if checked else "notifications off"
        )(),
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
            _button(
                "Expand to available space",
                full_width=True,
                key="button-full-width",
                on_click=action("full-width button"),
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
            "Apple-inspired buttons and native button-like controls",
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
