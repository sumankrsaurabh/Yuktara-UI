"""Runnable reference for Yuktara UI's shared semantic design tokens.

Run with the Yuktara UI app dependencies installed:
    python examples/yuktara_brand_showcase.py
"""
from __future__ import annotations
from yuktara.ui import Arrangement
from yuktara.theme import dp
from yuktara.ui import Modifier

from pathlib import Path
import sys
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = PROJECT_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from yuktara.ui import Box, Button, Column, FilledTonalButton, OutlinedButton, Row, Surface, Text
from yuktara.ui.material3 import Checkbox, Switch, TextField
from compose.application import run_app
from compose.composition_local import LocalTheme


def _swatch(label: str, color: int, theme) -> Any:
    return Column(
        content=(
            Box(modifier=Modifier().size(dp(52), dp(32)).background(color, radius=dp(8)), theme=theme),
            Text(label, role="caption", color=theme.muted, theme=theme),
        ),
        verticalArrangement=Arrangement.spacedBy("6dp"),
    )


def screen() -> Any:
    theme = LocalTheme.current
    status = Text("Choose an action to preview feedback.", role="body", theme=theme)

    def announce(label: str):
        def update(_event=None) -> None:
            status.text = f"Action selected: {label}"

        return update

    colors = Row(
        content=(
            _swatch("Brand", theme.primary, theme),
            _swatch("Soft", theme.primary_soft, theme),
            _swatch("Success", theme.success, theme),
            _swatch("Warning", theme.warning, theme),
            _swatch("Danger", theme.danger, theme),
            _swatch("Info", theme.info, theme),
        ),
        horizontalArrangement=Arrangement.spacedBy("16dp"),
    )

    actions = Row(
        content=(
            Button(announce("Primary"), "Primary action", theme=theme),
            FilledTonalButton(announce("Secondary"), "Secondary", theme=theme),
            OutlinedButton(announce("Outline"), "Quiet action", theme=theme),
        ),
        horizontalArrangement=Arrangement.spacedBy("10dp"),
    )

    fields = Row(
        content=(
            TextField(
                label="Project name",
                placeholder="Enter a name",
                modifier=Modifier().width(dp(280)),
                theme=theme,
            ),
            Switch(label="Notifications", theme=theme),
            Checkbox(label="Remember this choice", theme=theme),
        ),
        horizontalArrangement=Arrangement.spacedBy("20dp"),
    )

    return Surface(
        content=Column(
            content=(
                Row(
                    content=(
                        Text("YUKTARA", role="label", font_weight="bold", theme=theme),
                        Text("UI", role="label", color=theme.primary, font_weight="bold", theme=theme),
                    ),
                    horizontalArrangement=Arrangement.spacedBy("8dp"),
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
                Surface(content=status, color=theme.surface_variant, theme=theme),
            ),
            verticalArrangement=Arrangement.spacedBy("12dp"),
        ),
        color=theme.background,
        theme=theme,
    )


if __name__ == "__main__":
    run_app(screen, title="Yuktara UI · Design system")
