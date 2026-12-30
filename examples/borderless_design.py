"""Borderless desktop window with accessible platform-specific controls."""
from yuktara.ui import Arrangement
import sys

from compose.composition_local import LocalTheme, LocalWindow
from yuktara.ui import Column, IconButton, IconButtonColors, Row, Text, TopAppBar
from yuktara.ui.window import AppWindow


def _window_controls(window, platform):
    theme = LocalTheme.current
    mac = platform == "darwin"
    background = None if platform == "win32" else theme.primary_soft
    normal = IconButtonColors(container_color=background)
    close = IconButton(
        window.request_close, "x", content_description="Close",
        colors=IconButtonColors(
            container_color=theme.danger if mac else background,
            content_color=theme.on_danger if mac else theme.danger,
        ),
    )
    minimize = IconButton(window.minimize, "minus", content_description="Minimize", colors=normal)
    zoom = IconButton(
        window.toggle_maximize, "plus", content_description="Zoom" if mac else "Maximize",
        colors=IconButtonColors(theme.primary, theme.on_primary) if mac else normal,
    )
    return Row(*(close, minimize, zoom) if mac else (minimize, zoom, close), horizontalArrangement=Arrangement.spacedBy("4dp"))


def screen():
    controls = _window_controls(LocalWindow.current, sys.platform)
    mac = sys.platform == "darwin"
    return Column(
        TopAppBar(
            "Yuktara workspace", draggable=True,
            leading=controls if mac else None, actions=() if mac else (controls,),
        ),
        Text("Drag the title bar to move this window."),
    )


if __name__ == "__main__":
    window = AppWindow(title="Yuktara workspace", borderless=True, resizable=True)
    window.set_content(screen)
    window.run()
