"""Public window host and content binding APIs."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from compose.runtime import DesktopApp
from layout import LayoutNode
from core.theme import detect_system_dark


@dataclass
class AppWindow(DesktopApp):
    _content: Callable[[], Any] | None = field(default=None, init=False, repr=False)

    def set_content(self, content):
        if isinstance(content, LayoutNode):
            self._content = lambda: content
            return
        if callable(content):
            self._content = content
            return
        build = getattr(content, "build", None)
        if not callable(build):
            raise TypeError("content must be a builder or a UI component")
        self._content = build

    def run(
        self,
        root_builder: Callable[[], object] | None = None,
        *,
        max_frames: int | None = None,
        on_lifecycle: Callable[[str], None] | None = None,
    ) -> None:
        if root_builder is not None:
            self.set_content(root_builder)
        if self._content is None:
            raise RuntimeError("set_content must be called before running the window")
        super().run(self._content, max_frames=max_frames, on_lifecycle=on_lifecycle)


def set_content(window: AppWindow, content) -> None:
    if not isinstance(window, AppWindow):
        raise TypeError("window must be an AppWindow")
    window.set_content(content)


__all__ = ["AppWindow", "detect_system_dark", "set_content"]
