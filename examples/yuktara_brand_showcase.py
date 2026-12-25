"""Runnable reference for Yuktara UI's shared semantic design tokens.

Run with the Yuktara UI app dependencies installed:
    python examples/yuktara_brand_showcase.py
"""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = PROJECT_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from yuktara.ui import Box, Button, Column, Row, Surface, Text
from yuktara.ui.material3 import Checkbox, Switch, TextField
from compose.application import run_app
from compose.composition_local import LocalTheme


def _swatch(label: str, color: int, theme) -> Column:
    return Column(
        children=(
            Box(width=52, height=32, background=color, radius=8, theme=theme),
            Text(label, role="caption", color=theme.muted, theme=theme),
        ),
        spacing=6,
    )


def screen() -> Any:
    theme = LocalTheme.current
    status = Text("Choose an action to preview feedback.", role="body", theme=theme).build()

    def announce(label: str):
        def update(_event=None) -> None:
            status.text = f"Action selected: {label}"

        return update

    colors = Row(
        children=(
            _swatch("Brand", theme.primary, theme),
            _swatch("Soft", theme.primary_soft, theme),
            _swatch("Success", theme.success, theme),
            _swatch("Warning", theme.warning, theme),
            _swatch("Danger", theme.danger, theme),
            _swatch("Info", theme.info, theme),
        ),
        spacing=16,
    )

    actions = Row(
        children=(
            Button("Primary action", variant="primary", on_click=announce("Primary"), theme=theme),
            Button("Secondary", variant="secondary", on_click=announce("Secondary"), theme=theme),
            Button("Quiet action", variant="outline", on_click=announce("Outline"), theme=theme),
        ),
        spacing=10,
    )

    fields = Row(
        children=(
            TextField(
                label="Project name",
                placeholder="Enter a name",
                width=280,
                theme=theme,
            ),
            Switch("Notifications", theme=theme),
            Checkbox("Remember this choice", theme=theme),
        ),
        spacing=20,
    )

    return Surface(
        child=Column(
            children=(
                Row(
                    children=(
                        Text("YUKTARA", role="label", weight="bold", theme=theme),
                        Text("UI", role="label", color=theme.primary, weight="bold", theme=theme),
                    ),
                    spacing=8,
                ),
                Text("Shared design language", role="headline", theme=theme),
                Text(
                    "One semantic foundation for Yuktara apps, adapted to each product and platform.",
                    role="body",
                    color=theme.muted,
                    theme=theme,
                ),
                Text("Color roles", role="title", theme=theme),
                colors,
                Text("Actions", role="title", theme=theme),
                actions,
                Text("Inputs and preferences", role="title", theme=theme),
                fields,
                Surface(child=status, color=theme.surface_variant, theme=theme),
            ),
            spacing=12,
        ),
        color=theme.background,
        theme=theme,
    ).build()


if __name__ == "__main__":
    run_app(screen, title="Yuktara UI · Design system")
