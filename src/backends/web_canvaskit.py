"""Python browser lifecycle, input, and demand-driven CanvasKit rendering."""
from __future__ import annotations

import runpy
from math import hypot

from core.events import KeyEvent, PointerEvent, ResizeEvent
from core.types import SafeArea
from .keys import KEYS
from .base import DrawingBackend
from .kit_renderer import KitRenderer
from .renderer import RenderSize

kit = host = None


def modifiers(e):
    return int(e.shiftKey) | (64 if e.ctrlKey or e.metaKey else 0) | (256 if e.altKey else 0)


class WebBackend(DrawingBackend):
    def __init__(self, renderer, window):
        super().__init__(renderer)
        self.window = window
        self.events = []
        self.scheduled = None
        self.closed = False
        self.previous = window.performance.now()
        self.listeners = []
        renderer.invalidate = self.request_frame

    def get_safe_area(self):
        return SafeArea()

    def request_frame(self, *, layout=False):
        from pyodide.ffi import create_once_callable
        if self.closed:
            return
        self.dirty.invalidate(layout=layout)
        if self.scheduled is None:
            self.scheduled = self.window.requestAnimationFrame(create_once_callable(self.frame))

    def poll_or_wait_events(self, timeout_ms):
        # The browser dispatches DOM events synchronously and owns all waiting.
        events, self.events = self.events, []
        return events

    def present(self):
        self.renderer.surface.flush()

    def frame(self, now):
        runtime = self.host.runtime
        self.host.frame(min(100, max(0, now - self.previous)))
        self.previous = now
        layout, paint = self.dirty.consume()
        self.scheduled = None
        if paint:
            runtime.render(immediate=True, layout=layout)
            self.present()
        if (runtime.spinner_active or runtime.animations.active_count or runtime.animation_clock._animations
                or any(e.remaining_ms is not None for e in runtime.overlays.entries)):
            self.request_frame()

    def listen(self, target, name, callback):
        from pyodide.ffi import create_proxy
        proxy = create_proxy(callback)
        self.listeners.append((target, name, proxy))
        target.addEventListener(name, proxy)

    def connect(self, host):
        from js import document, window, ResizeObserver, Blob, URL, Object
        from pyodide.ffi import create_proxy, create_once_callable, to_js
        self.host = host
        canvas = self.renderer.element
        editor = document.querySelector("textarea")

        def download(name, text):
            options = to_js({"type":"text/plain;charset=utf-8"}, dict_converter=Object.fromEntries)
            url = URL.createObjectURL(Blob.new(to_js([text]), options))
            link = document.createElement("a")
            link.download, link.href = name, url
            link.click()
            window.setTimeout(create_once_callable(lambda: URL.revokeObjectURL(url)), 30000)

        window.yuktaraDownload = create_proxy(download)

        def focus():
            target = editor if host.editing() else canvas
            if target != document.activeElement:
                target.focus()

        def send(event, raw=None, clicks=1):
            self.events.append(event)
            for item in self.poll_or_wait_events(0):
                if isinstance(item, ResizeEvent):
                    host.resize(item.width_dp, item.height_dp, item.scale)
                elif isinstance(item, PointerEvent):
                    kind = "MOTION" if item.kind == "move" else item.kind.upper()
                    host.pointer("POINTER_"+kind, item.pointer_type, item.pointer_id,
                                 item.x, item.y, raw.buttons, item.button, clicks,
                                 item.dx, item.dy, modifiers(raw))
                    if item.pointer_type == "mouse":
                        cursor = getattr(host.runtime.dispatcher, "mouse_cursor", "default")
                        if canvas.style.cursor != cursor:
                            canvas.style.cursor = cursor
                elif item.kind == "text":
                    host.text(item.key, False)
                else:
                    code = KEYS.get(item.key, ord(item.key) if len(item.key)==1 else 0)
                    if code and host.key(item.kind=="down", code, item.modifiers,
                                         bool(raw and raw.repeat)) and raw:
                        raw.preventDefault()

        last = None

        def pointer(e):
            nonlocal last
            e.preventDefault()
            kind = e.type.removeprefix("pointer")
            source = getattr(e, "pointerType", "") or "mouse"
            pid = getattr(e, "pointerId", 0)
            if kind == "down":
                canvas.setPointerCapture(pid)
            rect = canvas.getBoundingClientRect()
            x = (e.clientX-rect.left)*canvas.clientWidth/rect.width
            y = (e.clientY-rect.top)*canvas.clientHeight/rect.height
            clicks = 1
            if kind == "up":
                if (last and e.timeStamp-last[0] < 350 and hypot(x-last[1],y-last[2]) < 8
                        and source == last[3]):
                    clicks = 2
                last = None if clicks == 2 else (e.timeStamp, x, y, source)
            factor = {1:16, 2:rect.height}.get(getattr(e, "deltaMode", 0), 1)/40
            send(PointerEvent(kind, pid, x, y, -getattr(e,"deltaX",0)*factor,
                              -getattr(e,"deltaY",0)*factor, e.button+1, source), e, clicks)
            if kind in ("down","up"):
                focus()

        for name in ("pointerdown","pointermove","pointerup","pointercancel","wheel"):
            self.listen(canvas, name, pointer)

        def keyboard(e):
            if e.target in (canvas, editor) and not e.isComposing and e.keyCode != 229:
                send(KeyEvent(e.type[3:], e.key, modifiers(e)), e)
                focus()

        def before(e):
            if e.isComposing or "Composition" in e.inputType:
                return
            e.preventDefault()
            if e.inputType.startswith("delete"):
                send(KeyEvent("down", "Delete" if e.inputType.endswith("Forward") else "Backspace", 0))
            elif e.inputType == "insertLineBreak":
                send(KeyEvent("down","Enter",0))
            elif e.data:
                send(KeyEvent("text", e.data, 0))

        def commit(e):
            host.text("", True)
            if e.data:
                send(KeyEvent("text",e.data,0))
            editor.value = ""

        self.listen(document,"keydown",keyboard)
        self.listen(document,"keyup",keyboard)
        self.listen(editor,"beforeinput",before)
        self.listen(editor,"compositionupdate",lambda e: host.text(e.data or "",True))
        self.listen(editor,"compositionend",commit)

        def resize(*_):
            send(ResizeEvent(max(1,canvas.clientWidth),max(1,canvas.clientHeight),window.devicePixelRatio))

        self.observer_callback = create_proxy(resize)
        self.observer = ResizeObserver.new(self.observer_callback)
        self.observer.observe(canvas)
        self.listen(window,"resize",resize)
        self.listen(document,"visibilitychange",lambda _: host.activate(not document.hidden))
        button = document.getElementById("web-fullscreen")
        button.hidden = not document.fullscreenEnabled

        async def fullscreen(_):
            message = document.getElementById("web-message")
            message.textContent = ""
            try:
                if document.fullscreenElement:
                    await document.exitFullscreen()
                else:
                    await document.documentElement.requestFullscreen()
            except Exception:
                message.textContent = "Fullscreen unavailable"

        def label(_):
            button.textContent = "Exit fullscreen" if document.fullscreenElement else "Fullscreen"

        self.listen(button,"click",fullscreen)
        self.listen(document,"fullscreenchange",label)

        def close(e):
            if e.persisted:
                return
            self.closed = True
            if self.scheduled is not None:
                window.cancelAnimationFrame(self.scheduled)
            self.observer.disconnect()
            self.observer_callback.destroy()
            for target,name,proxy in self.listeners:
                target.removeEventListener(name,proxy)
                proxy.destroy()
            host.close()
            self.renderer.close()
            window.yuktaraDownload.destroy()
            window.app.destroy()

        self.listen(window, "pagehide", close)
        focus()


def mount(app, screen, lifecycle):
    from js import document, window
    from compose.runtime import NativeRuntime
    from compose.composition_local import LocalRules, LocalTheme
    from integrations.browser import BrowserHost

    global host
    if host is not None:
        raise RuntimeError("Only one app can be mounted in a browser document")
    canvas = document.getElementById("surface")
    document.title = app.title
    app.services.set_web_style(app.web_style)
    size = RenderSize(max(1, canvas.clientWidth), max(1, canvas.clientHeight), window.devicePixelRatio)
    app.renderer = KitRenderer(kit, canvas, size)
    backend = WebBackend(app.renderer,window)

    def build():
        with LocalTheme.provides(app.theme), LocalRules.provides(app.theme.rules):
            return screen()

    app.runtime = NativeRuntime(build, app.renderer, size.width, size.height, overlays=app.overlays,
                                clear_color=app.theme.background,
                                reduced_motion=window.matchMedia("(prefers-reduced-motion: reduce)").matches)
    app.runtime.schedule_frame = backend.request_frame
    app.runtime.start()
    host = BrowserHost(app.runtime, lifecycle)
    backend.connect(host)
    host.lifecycle("start")
    host.lifecycle("resume")


async def start():
    from js import CanvasKitInit, document, window
    from pyodide.ffi import create_proxy
    global kit
    kit = await CanvasKitInit()
    runpy.run_path("main.py", run_name="__main__")
    if host is None:
        raise RuntimeError("The Python entry point must launch run_app or Activity.run()")
    window.app = create_proxy(host)
    document.getElementById("status").hidden = True
