"""User-initiated platform actions shared by SDL3 and the browser host."""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
import sys

from .web_style import WebStyle

Completion = Callable[[str | None], None]


class PlatformServices:
    """Actions call done(None) on success, or done(message) on failure or cancellation."""

    def __init__(self, window=None):
        self.window = window
        self.browser = None
        if sys.platform == "emscripten":
            from js import window as browser
            self.browser = browser

    def set_web_style(self, style: WebStyle) -> bool:
        """Replace browser styles at runtime. Desktop hosts return False."""
        if self.browser is None:
            return False
        style.apply(self.browser.document)
        return True

    def supports_css(self, property_name: str, value: str) -> bool:
        return self.browser is not None and bool(self.browser.CSS.supports(property_name, value))

    def matches_media(self, query: str) -> bool:
        return self.browser is not None and bool(self.browser.matchMedia(query).matches)

    @property
    def system_theme(self) -> str | None:
        if self.browser is not None:
            return "dark" if self.browser.matchMedia("(prefers-color-scheme: dark)").matches else "light"
        return self.window.system_theme() if self.window is not None else None

    def _action(self, native, web, done: Completion):
        try:
            if self.browser is not None:
                # Start inside the click event while browser user activation is valid.
                promise = web(self.browser)
                if promise is not None:
                    import asyncio
                    asyncio.ensure_future(self._finish(promise, done))
                    return
            elif self.window is not None:
                native(self.window)
            else:
                raise RuntimeError("Open an application window first.")
        except Exception as exc:
            done(str(exc))
        else:
            done(None)

    @staticmethod
    async def _finish(promise, done: Completion):
        try:
            await promise
        except Exception as exc:
            done(str(exc))
        else:
            done(None)

    def copy_text(self, text: str, done: Completion) -> None:
        def copy(browser):
            if not browser.isSecureContext or not browser.navigator.clipboard:
                raise RuntimeError("Clipboard access requires a supported secure browser context.")
            return browser.navigator.clipboard.writeText(text)

        self._action(lambda window: window.set_clipboard_text(text), copy, done)

    def toggle_fullscreen(self, done: Completion) -> None:
        def toggle(browser):
            document = browser.document
            if document.fullscreenElement:
                return document.exitFullscreen()
            if not document.fullscreenEnabled:
                raise RuntimeError("Fullscreen is unavailable in this document.")
            return document.documentElement.requestFullscreen()

        self._action(lambda window: window.toggle_fullscreen(), toggle, done)

    def save_text(self, name: str, text: str, done: Completion) -> None:
        """Show Save As or request a UTF-8 browser download. The browser owns final delivery."""
        if name in {"", ".", ".."} or any(c in name for c in "/\\\x00"):
            raise ValueError("Provide a filename without a directory.")
        if self.browser is not None:
            try:
                self.browser.yuktaraDownload(name, text)
            except Exception as exc:
                done(str(exc))
            else:
                done(None)
            return

        def selected(paths, _filter):
            if not paths:
                done("Save cancelled.")
                return
            try:
                Path(paths[0]).write_text(text, encoding="utf-8", newline="")
            except (OSError, UnicodeError) as exc:
                done(str(exc))
            else:
                done(None)

        if self.window is None:
            done("Open an application window first.")
            return
        try:
            self.window.show_save_file_dialog(selected, default_location=name)
        except Exception as exc:
            done(str(exc))
