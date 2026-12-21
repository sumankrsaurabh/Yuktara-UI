"""Browser page styling, independent of the canvas widget theme."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Literal


class WebFrame(str, Enum):
    FULL = "full"
    CARD = "card"
    GLASS = "glass"


@dataclass(frozen=True)
class WebStyle:
    """CSS for the browser host. Only supply trusted application CSS."""

    frame: WebFrame = WebFrame.FULL
    scheme: Literal["system", "light", "dark"] = "system"
    toolbar: bool = False
    css: str = ""

    def __post_init__(self):
        object.__setattr__(self, "frame", WebFrame(self.frame))
        if self.scheme not in ("system", "light", "dark"):
            raise ValueError("scheme must be system, light or dark")
        if not isinstance(self.toolbar, bool) or not isinstance(self.css, str):
            raise TypeError("toolbar must be a boolean and css must be a string")

    def apply(self, document):
        root = document.documentElement
        root.setAttribute("data-frame", self.frame.value)
        root.setAttribute("data-scheme", self.scheme)
        document.getElementById("web-toolbar").hidden = not self.toolbar
        document.getElementById("web-title").textContent = document.title
        document.getElementById("app-css").textContent = self.css
