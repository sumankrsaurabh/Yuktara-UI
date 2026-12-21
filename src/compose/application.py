"""Small application-launch helpers for native Yuktara UI apps."""
from __future__ import annotations

from typing import Callable

from compose.runtime import DesktopApp
from backends.materials import TitleBar
from backends.web_style import WebFrame, WebStyle
from core.theme import NativeTheme
from layout import LayoutNode

__all__ = ["DesktopApp", "TitleBar", "WebFrame", "WebStyle", "run_app"]


def run_app(
    screen: Callable[[], LayoutNode],
    *,
    title: str = "Yuktara UI",
    theme: NativeTheme | None = None,
    width: int | None = None,
    height: int | None = None,
    borderless: bool = False,
    icon_path: str | None = None,
    title_bar_mode: TitleBar | str = TitleBar.AUTO,
    title_bar_dark: bool | None = None,
    renderer_backend: str = "cpu",
    web_style: WebStyle = WebStyle(),
) -> None:
    """Create and run a native window for a composable screen.

    Window dimensions default to a size fitted to the active display. Pass both
    ``width`` and ``height`` to override it.
    The default renderer is CPU raster; ``renderer_backend="opengl"`` opts into
    the experimental SDL-owned OpenGL + graphics GPU path.
    """
    if not callable(screen):
        raise TypeError("screen must be callable")
    if not isinstance(renderer_backend, str) or renderer_backend not in {"cpu", "opengl"}:
        raise ValueError("renderer_backend must be 'cpu' or 'opengl'.")
    if (width is None) != (height is None):
        raise ValueError("width and height must be provided together")
    app = DesktopApp(
        title=title,
        width=width,
        height=height,
        theme=theme or NativeTheme(),
        borderless=borderless,
        renderer_backend=renderer_backend,
        web_style=web_style,
        icon_path=icon_path,
        title_bar_mode=title_bar_mode,
        title_bar_dark=title_bar_dark,
    )
    app.run(screen)
