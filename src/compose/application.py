"""Public application entry points for desktop and web hosts."""
from __future__ import annotations

from typing import Any, Callable

from backends.materials import TitleBar
from backends.web_style import WebFrame, WebStyle

from .runtime import DesktopApp


def run_app(screen: Callable, **options: Any) -> None:
    """Create a desktop application with ``options`` and run ``screen``."""
    DesktopApp(**options).run(screen)


__all__ = ["DesktopApp", "TitleBar", "WebFrame", "WebStyle", "run_app"]