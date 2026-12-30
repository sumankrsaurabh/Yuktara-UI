"""The same host contract applies regardless of the device scale or event loop."""
from yuktara.theme import dp
from yuktara.ui import Modifier
from pathlib import Path
import re
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from backends.base import Backend
from backends.sdl3_skia import NativeBackend
from backends.web_canvaskit import WebBackend
from core.events import PointerEvent, ResizeEvent, KeyEvent
from core.layout import LayoutEngine
from core.types import Rect, Stroke, SafeArea, TextStyle
from yuktara.ui import Button
from integrations.events import EventType, InputEvent, PointerEvent as RawPointer, WindowEvent
from layout import LayoutNode
from rendering import RenderSize, SkiaRenderer


def test_python_platform_boundary():
    root = Path(__file__).resolve().parents[2] / "src"
    terms = re.compile(r"sdl3|skia|pyodide|from js\b|import js\b", re.I)
    leaks = [str(p.relative_to(root)) for p in root.rglob("*.py")
             if p.relative_to(root).parts[0] != "backends" and terms.search(p.read_text(encoding="utf8"))]
    assert not leaks


@pytest.mark.parametrize("host", [NativeBackend, WebBackend])
@pytest.mark.parametrize("scale", [1, 1.25, 2])
def test_drawing_contract_logical_units(host, scale):
    # Hold the painter fixed to isolate host scaling and measurement.
    renderer = SkiaRenderer(RenderSize(320,200,scale))
    window = Mock()
    window.get_safe_area.return_value = None
    window.poll_input_events.return_value = []
    window.performance.now.return_value = 0
    backend = host(renderer,window)
    assert isinstance(backend, Backend)
    assert backend.get_window_size() == (320,200)
    assert backend.get_scale_factor() == scale
    assert backend.get_safe_area() == SafeArea()
    assert backend.poll_or_wait_events(0) == []
    style = TextStyle()
    width,height = backend.measure_text("Yuktara", style, 160)
    assert 0 < width < 160 and height > 0
    backend.clear(0xffffffff)
    backend.push_clip(0,0,320,200,6)
    backend.draw_rect(4,4,280,64,8,0xffdddddd,Stroke(0xff111111))
    backend.draw_text("Yuktara",12,36,style)
    backend.pop_clip()
    root = LayoutNode.column(Button(lambda: None, "Review", modifier=Modifier().width(dp(140))))
    LayoutEngine(text_measurer=backend.metrics).layout(root,Rect(0,0,*backend.get_window_size()))
    rect = root.children[0].bounds
    assert (rect.width, rect.height) == (140,48)


def test_native_event_conversion_and_idle_wait():
    window = Mock()
    renderer = Mock(size=RenderSize(360,640,3))
    backend = NativeBackend(renderer,window)
    window.poll_input_events.return_value = [
        InputEvent(EventType.POINTER_DOWN,pointer=RawPointer(.5,.25,pointer_id=7,source="touch")),
        InputEvent(EventType.WINDOW_RESIZED,window=WindowEvent(240,320,scale=2)),
        InputEvent(EventType.TEXT_INPUT,text="hello"),
    ]
    assert backend.poll_or_wait_events(50) == [
        PointerEvent("down",7,180,160,pointer_type="touch"),
        ResizeEvent(240,320,2),KeyEvent("text","hello",0)]
    window._bind.return_value.assert_called_once_with(None,50)
    backend.request_frame()
    backend.poll_or_wait_events(50)
    assert window._bind.call_count == 1


def test_web_frame_consumes_dirty_flags_then_idles():
    window = Mock()
    window.performance.now.return_value = 0
    backend = WebBackend(Mock(),window)
    runtime = Mock(spinner_active=False, animations=SimpleNamespace(active_count=0),
                   animation_clock=SimpleNamespace(_animations={}), overlays=SimpleNamespace(entries=[]))
    backend.host = Mock(runtime=runtime)
    backend.dirty.invalidate(layout=True)
    backend.dirty.invalidate()
    backend.frame(16)
    runtime.render.assert_called_once_with(immediate=True,layout=True)
    backend.renderer.surface.flush.assert_called_once()
    assert backend.scheduled is None
    assert not backend.dirty.needs_paint
