"""Single-window browser host. JavaScript owns the event loop."""
from __future__ import annotations

from time import monotonic_ns

from .events import EventType, InputEvent, KeyEvent, PointerEvent




class BrowserHost:
    def __init__(self, runtime, lifecycle=None):
        self.runtime = runtime
        self.lifecycle = lifecycle or (lambda _: None)
        self.active = True

    def resize(self, width, height, ratio):
        self.runtime.resize(width, height, pixel_width=round(width * ratio),
                            pixel_height=round(height * ratio))

    def pointer(self, kind, source, pointer_id, x, y, buttons, button, clicks, wx, wy, modifiers):
        if source == "touch":
            x /= self.runtime.width
            y /= self.runtime.height
        p = PointerEvent(x, y, button, buttons, clicks, pointer_id=pointer_id, source=source,
                         wheel_x=wx, wheel_y=wy, modifiers=modifiers)
        self.runtime.dispatch(InputEvent(EventType[kind], timestamp_ns=monotonic_ns(), pointer=p))

    def key(self, down, code, modifiers, repeat):
        event = InputEvent(EventType.KEY_DOWN if down else EventType.KEY_UP,
                           key=KeyEvent(code, code, modifiers, repeat))
        return self.runtime.dispatch(event).handled

    def editing(self):
        focused = self.runtime.dispatcher.focused
        return bool(focused and focused.on_text_input)

    def text(self, value, composing):
        self.runtime.dispatch(InputEvent(EventType.TEXT_EDITING if composing else EventType.TEXT_INPUT,
                                         text=value, text_start=0, text_length=len(value)))

    def frame(self, elapsed):
        self.runtime.process_pending()
        self.runtime.advance_time(elapsed)

    def activate(self, active):
        if self.active != active:
            self.active = active
            kind = EventType.WINDOW_FOCUS_GAINED if active else EventType.WINDOW_FOCUS_LOST
            self.runtime.handle_event(InputEvent(kind))
            self.lifecycle("resume" if active else "pause")

    def close(self):
        self.activate(False)
        self.runtime.stop()
        self.lifecycle("stop")
        self.lifecycle("destroy")



