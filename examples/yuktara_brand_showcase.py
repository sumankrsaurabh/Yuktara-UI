"""Runnable reference for Yuktara UI's shared semantic design tokens.

Run with the Yuktara UI app dependencies installed:
    python examples/yuktara_brand_showcase.py
"""
from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = PROJECT_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from component import Button, Checkbox, Switch, Text, TextField
from compose.application import run_app
from compose.composition_local import LocalTheme
from layout import Alignment, Insets, LayoutNode


def _swatch(label: str, color: int, theme) -> LayoutNode:
    return LayoutNode.column(
        LayoutNode.box(width=52, height=32, background=color, radius=8),
        Text(label, role="caption", color=theme.muted, theme=theme).build(),
        spacing=6,
        accessibility_role="group",
        accessibility_label=f"Color token: {label}",
    )


def screen() -> LayoutNode:
    theme = LocalTheme.current
    status = Text("Choose an action to preview feedback.", role="body", theme=theme).build()

    def announce(label: str):
        def update(_event=None) -> None:
            status.text = f"Action selected: {label}"

        return update

    colors = LayoutNode.row(
        _swatch("Brand", theme.primary, theme),
        _swatch("Soft", theme.primary_soft, theme),
        _swatch("Success", theme.success, theme),
        _swatch("Warning", theme.warning, theme),
        _swatch("Danger", theme.danger, theme),
        _swatch("Info", theme.info, theme),
        spacing=16,
        flex_wrap=True,
        wrap_spacing=12,
        cross_align=Alignment.CENTER,
    )

    actions = LayoutNode.row(
        Button("Primary action", variant="primary", on_click=announce("Primary"), theme=theme).build(),
        Button("Secondary", variant="secondary", on_click=announce("Secondary"), theme=theme).build(),
        Button("Quiet action", variant="outline", on_click=announce("Outline"), theme=theme).build(),
        spacing=10,
        flex_wrap=True,
        wrap_spacing=10,
        cross_align=Alignment.CENTER,
    )

    fields = LayoutNode.row(
        TextField(
            label="Project name",
            placeholder="Enter a name",
            width=280,
            theme=theme,
        ).build(),
        Switch("Notifications", theme=theme).build(),
        Checkbox("Remember this choice", theme=theme).build(),
        spacing=20,
        flex_wrap=True,
        wrap_spacing=12,
        cross_align=Alignment.CENTER,
    )

    return LayoutNode.column(
        LayoutNode.row(
            Text("YUKTARA", role="label", weight="bold", theme=theme).build(),
            Text("UI", role="label", color=theme.primary, weight="bold", theme=theme).build(),
            spacing=8,
            cross_align=Alignment.CENTER,
            accessibility_role="group",
            accessibility_label="Yuktara UI brand",
        ),
        Text("Shared design language", role="headline", theme=theme).build(),
        Text(
            "One semantic foundation for Yuktara apps, adapted to each product and platform.",
            role="body",
            color=theme.muted,
            theme=theme,
        ).build(),
        Text("Color roles", role="title", theme=theme).build(),
        colors,
        Text("Actions", role="title", theme=theme).build(),
        actions,
        Text("Inputs and preferences", role="title", theme=theme).build(),
        fields,
        LayoutNode.box(
            status,
            padding=Insets.all(12),
            background=theme.surface_variant,
            radius=theme.radius_medium,
        ),
        padding=Insets.all(24),
        spacing=12,
        background=theme.background,
        accessibility_role="main",
        accessibility_label="Yuktara UI design system showcase",
    )


if __name__ == "__main__":
    run_app(screen, title="Yuktara UI · Design system")
