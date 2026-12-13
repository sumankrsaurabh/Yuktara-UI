"""Small application-launch helpers for native Yuktara UI apps."""
from __future__ import annotations

import ctypes
import sys
from typing import Callable

from compose.runtime import DesktopApp
from core.theme import NativeTheme
from layout import LayoutNode


def _primary_display_size() -> tuple[int, int] | None:
    if sys.platform != "win32":
        return None
    user32 = ctypes.windll.user32
    width = int(user32.GetSystemMetrics(0))
    height = int(user32.GetSystemMetrics(1))
    return (width, height) if width > 0 and height > 0 else None


def _default_window_size() -> tuple[int, int]:
    display_size = _primary_display_size()
    if display_size is None:
        return 1067, 600
    display_width, display_height = display_size
    height = min(600.0, display_height * 0.6)
    scale = height / display_height
    return round(display_width * scale), round(display_height * scale)


def run_app(
    screen: Callable[[], LayoutNode],
    *,
    title: str = "Yuktara UI",
    theme: NativeTheme | None = None,
    width: int | None = None,
    height: int | None = None,
    borderless: bool = False,
    icon_path: str | None = None,
    title_bar_mode: str = "auto",
    title_bar_dark: bool | None = None,
    renderer_backend: str = "cpu",
) -> None:
    """Create and run a native window for a composable screen.

    Window dimensions default to a monitor-proportional size on Windows and a
    16:9 fallback elsewhere. Pass both ``width`` and ``height`` to override it.
    The default renderer is CPU raster; ``renderer_backend="opengl"`` opts into
    the experimental SDL-owned OpenGL + Skia GPU path.
    """
    if not callable(screen):
        raise TypeError("screen must be callable")
    if not isinstance(renderer_backend, str) or renderer_backend not in {"cpu", "opengl"}:
        raise ValueError("renderer_backend must be 'cpu' or 'opengl'.")
    if (width is None) != (height is None):
        raise ValueError("width and height must be provided together")
    resolved_width, resolved_height = (
        (width, height) if width is not None else _default_window_size()
    )
    app = DesktopApp(
        title=title,
        width=resolved_width,
        height=resolved_height,
        theme=theme or NativeTheme(),
        borderless=borderless,
        renderer_backend=renderer_backend,
        icon_path=icon_path,
        title_bar_mode=title_bar_mode,
        title_bar_dark=title_bar_dark,
    )
    app.run(screen)
