"""Native window and shared runtime lifecycle."""
from __future__ import annotations

import ctypes
import os
import sys
from dataclasses import replace

from core.events import KeyEvent, PointerEvent, ResizeEvent
from core.types import SafeArea
from .base import DrawingBackend
from .skia_bridge import renderer_frame


class NativeBackend(DrawingBackend):
    def __init__(self, renderer, window, *, require_native_renderer=False):
        super().__init__(renderer)
        self.window = window
        self.require_native_renderer = require_native_renderer

    def get_safe_area(self):
        rect = self.window.get_safe_area()
        if rect is None:
            return SafeArea()
        w, h = self.get_window_size()
        return SafeArea(rect.x, rect.y, max(0, w-rect.x-rect.width), max(0, h-rect.y-rect.height))

    def pixels(self):
        if self.window.gpu_backend == "opengl":
            return None
        if hasattr(self.renderer, "pixel_frame"):
            return self.renderer.pixel_frame()
        if self.require_native_renderer:
            raise RuntimeError(
                "The desktop SDL renderer must provide native pixel frames."
            )
        return renderer_frame(self.renderer, skia_module=self.renderer._module())

    def present(self):
        if self.window.gpu_backend == "opengl":
            self.renderer.flush_gpu()
        else:
            present_to_sdl = getattr(self.renderer, "present_to_sdl", None)
            if callable(present_to_sdl) and present_to_sdl(self.window):
                self.dirty.consume()
                return
        self.window.present(self.pixels())
        self.dirty.consume()

    def translate(self, event):
        from integrations.events import EventType
        if event.is_pointer_event:
            p = event.pointer
            kind = event.type.name.removeprefix("POINTER_").lower()
            w, h = self.get_window_size() if p.source == "touch" else (1,1)
            dx, dy = (p.wheel_x, p.wheel_y) if kind == "wheel" else (p.delta_x*w, p.delta_y*h)
            return PointerEvent("move" if kind=="motion" else kind, p.pointer_id, p.x*w, p.y*h,
                                dx, dy, p.button, p.source)
        if event.is_key_event:
            from .keys import key_name
            return KeyEvent("down" if event.type == EventType.KEY_DOWN else "up",
                            key_name(event.key.keycode), event.key.modifiers)
        if event.type == EventType.TEXT_INPUT:
            return KeyEvent("text", event.text or "", 0)
        if event.type == EventType.WINDOW_RESIZED and event.window:
            return ResizeEvent(event.window.width,event.window.height,event.window.scale)
        if event.type in (EventType.WINDOW_PIXEL_SIZE_CHANGED, EventType.WINDOW_DISPLAY_SCALE_CHANGED):
            (w,h), _ = self.window.get_sizes()
            return ResizeEvent(w,h,self.window._display_scale)
        return None

    def poll_or_wait_events(self, timeout_ms):
        if timeout_ms > 0 and not self.dirty.needs_paint:
            wait = self.window._bind("SDL_WaitEventTimeout", ctypes.c_bool, [ctypes.c_void_p,ctypes.c_int32])
            wait(None, timeout_ms)
        return [item for raw in self.window.poll_input_events() if (item := self.translate(raw)) is not None]

    def dispatch_event(self, runtime, raw):
        # Keep timestamp, click count, IME metadata and scancode for the extended dispatcher.
        item = self.translate(raw)
        if isinstance(item, PointerEvent):
            pointer = replace(raw.pointer, x=item.x, y=item.y)
            if item.kind != "wheel":
                pointer = replace(pointer, delta_x=item.dx, delta_y=item.dy)
            runtime.dispatch(replace(raw, pointer=pointer), logical=True)
            return True
        if isinstance(item, KeyEvent):
            if item.kind == "text":
                raw = replace(raw, text=item.key)
            else:
                raw = replace(raw, key=replace(raw.key, modifiers=item.modifiers))
        return runtime.handle_event(raw)



def resolve_renderer_backend(requested: str | None, *, android: bool = False) -> str:
    """Resolve the active renderer backend, promoting OpenGL GPU on desktop."""
    if android:
        return "cpu"
    env_backend = os.environ.get("YUKTARA_UI_GPU_BACKEND")
    if env_backend is not None:
        normalized = env_backend.strip().lower()
        if normalized in {"cpu", "opengl"}:
            return normalized
    if requested in ("cpu", "opengl"):
        return requested
    if sys.platform in ("win32", "darwin", "linux"):
        return "opengl"
    return "cpu"


def launch(self, root_builder, max_frames, on_lifecycle):
    from compose.runtime import NativeRuntime, LocalTheme, LocalRules, LayoutNode, PlatformServices
    from compose.composition_local import LocalWindow
    from integrations.sdl3 import SDL3Window
    from rendering.renderer import RenderSize

    android = hasattr(sys, "getandroidapilevel")
    renderer_selection = os.environ.get("YUKTARA_UI_RENDERER", "").lower()
    if not android and renderer_selection not in ("", "rust-skia"):
        raise ValueError(
            "The desktop Python Skia fallback has been removed; use the Rust renderer."
        )
    if android and renderer_selection == "rust-skia":
        raise ValueError("The Rust Skia renderer currently requires desktop SDL.")
    if not android and self.renderer_backend not in ("auto", "cpu", "opengl"):
        raise ValueError("The Rust renderer requires desktop SDL auto, CPU or OpenGL rendering.")
    if android and self.renderer_backend not in ("auto", "cpu"):
        raise ValueError("The Android SDL host currently supports Skia raster presentation only")
    requested_backend = resolve_renderer_backend(self.renderer_backend, android=android)
    active_backend = requested_backend
    self.window = SDL3Window(
        title=self.title,
        library_path="libSDL3.so" if android else None,
        width=self.width,
        height=self.height,
        resizable=self.resizable,
        borderless=self.borderless,
        min_width=self.min_width,
        min_height=self.min_height,
        window_corner_radius=self.window_corner_radius,
        gpu_backend=active_backend,
        icon_path=self.icon_path,
        title_bar_mode=self.title_bar_mode,
        title_bar_dark=self.title_bar_dark,
    )
    try:
        self.window.open()
    except (OSError, RuntimeError, ValueError):
        if active_backend != "opengl":
            raise
        active_backend = "cpu"
        self.window = SDL3Window(
            title=self.title,
            library_path="libSDL3.so" if android else None,
            width=self.width,
            height=self.height,
            resizable=self.resizable,
            borderless=self.borderless,
            min_width=self.min_width,
            min_height=self.min_height,
            window_corner_radius=self.window_corner_radius,
            gpu_backend=active_backend,
            icon_path=self.icon_path,
            title_bar_mode=self.title_bar_mode,
            title_bar_dark=self.title_bar_dark,
        )
        self.window.open()
    self.services = PlatformServices(window=self.window)
    try:
        self.width, self.height = self.window.get_sizes()[0]
        background = self.theme.background
        self.window.letterbox_color = (
            (background >> 16) & 0xFF,
            (background >> 8) & 0xFF,
            background & 0xFF,
            (background >> 24) & 0xFF,
        )
        render_scale = (
            self.window._display_scale if active_backend == "opengl" else 1.0
        )
        size = RenderSize(self.width, self.height, render_scale, render_scale)
        if android:
            from rendering.android_skia import AndroidSkiaRenderer
            self.renderer = AndroidSkiaRenderer(size)
        else:
            from .rust_renderer import RustSkiaRenderer
            if active_backend == "opengl":
                try:
                    self.renderer = RustSkiaRenderer(size, self.window)
                except (OSError, RuntimeError, ValueError):
                    active_backend = "cpu"
                    self.window.gpu_backend = "cpu"
                    size = RenderSize(self.width, self.height, 1.0, 1.0)
                    self.renderer = RustSkiaRenderer(size, None)
            else:
                self.renderer = RustSkiaRenderer(size, None)

        def build_root() -> LayoutNode:
            with LocalTheme.provides(self.theme):
                with LocalRules.provides(self.theme.rules):
                    with LocalWindow.provides(self.window):
                        root = root_builder()
            if not isinstance(root, LayoutNode):
                raise TypeError("root_builder must return a LayoutNode")
            return root

        self.runtime = NativeRuntime(
            build_root,
            self.renderer,
            self.width,
            self.height,
            clear_color=self.theme.background,
            overlays=self.overlays,
        )

        self.runtime.backend = NativeBackend(
            self.renderer, self.window, require_native_renderer=not android
        )

        def frame_provider(runtime: NativeRuntime):
            return runtime.backend.pixels()

        self.window.run_runtime(
            self.runtime,
            frame_provider,
            max_frames=max_frames,
            on_lifecycle=on_lifecycle,
        )
    finally:
        try:
            release_gpu = getattr(getattr(self, "renderer", None), "release_gpu", None)
            if callable(release_gpu):
                release_gpu()
        finally:
            self.window.close()
