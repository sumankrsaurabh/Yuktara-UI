"""Native window and shared runtime lifecycle."""
from __future__ import annotations

import ctypes
import sys
from dataclasses import replace

from core.events import KeyEvent, PointerEvent, ResizeEvent
from core.types import SafeArea
from .base import DrawingBackend
from .skia_bridge import renderer_frame


class NativeBackend(DrawingBackend):
    def __init__(self, renderer, window):
        super().__init__(renderer)
        self.window = window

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
        return renderer_frame(self.renderer, skia_module=self.renderer._module())

    def present(self):
        if self.window.gpu_backend == "opengl":
            self.renderer.flush_gpu()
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



def launch(self, root_builder, max_frames, on_lifecycle):
    from compose.runtime import NativeRuntime, LocalTheme, LocalRules, LayoutNode, PlatformServices
    from compose.composition_local import LocalWindow
    from integrations.sdl3 import SDL3Window
    from rendering.renderer import RenderSize, SkiaRenderer

    android = hasattr(sys, "getandroidapilevel")
    if android and self.renderer_backend != "cpu":
        raise ValueError("The Android SDL host currently supports Skia raster presentation only")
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
        gpu_backend=self.renderer_backend,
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
        size = RenderSize(self.width, self.height)
        if android:
            from rendering.android_skia import AndroidSkiaRenderer
            self.renderer = AndroidSkiaRenderer(size)
        else:
            self.renderer = SkiaRenderer(size)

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

        self.runtime.backend = NativeBackend(self.renderer,self.window)

        def frame_provider(runtime: NativeRuntime):
            return runtime.backend.pixels()

        self.window.run_runtime(
            self.runtime,
            frame_provider,
            max_frames=max_frames,
            on_lifecycle=on_lifecycle,
        )
    finally:
        self.window.close()
