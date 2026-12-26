import ctypes
from types import SimpleNamespace

import pytest

import backends.sdl3 as sdl3
from backends.sdl3 import PixelFrame, SDL3Window, _WindowTransition
from compose.animations import AnimationClock
from integrations import sdl3_events
from integrations.events import EventType
from layout import LayoutNode
from layout.geometry import Rect


def test_native_window_resize_action_calls_sdl_set_window_size(monkeypatch):
    window = SDL3Window()
    window._opened = True
    window._window = object()
    window._thread_id = __import__("threading").get_ident()
    calls = []

    def bind(name, _restype, _argtypes):
        def set_size(native_window, width, height):
            calls.append((name, native_window, width, height))
            return True
        return set_size

    monkeypatch.setattr(window, "_bind", bind)
    window.resize(960, 600)

    assert calls == [("SDL_SetWindowSize", window._window, 960, 600)]


@pytest.mark.parametrize(("width", "height"), [(0, 600), (960, 0), (-1, 600)])
def test_native_window_resize_rejects_non_positive_dimensions(width, height):
    window = SDL3Window()
    window._opened = True
    window._window = object()
    window._thread_id = __import__("threading").get_ident()
    with pytest.raises(ValueError):
        window.resize(width, height)


def test_raw_sdl_loop_does_not_redraw_while_idle(monkeypatch):
    window = SDL3Window()
    events = iter(([], [], [SimpleNamespace(quit_requested=True)]))
    presented = []
    waits = []

    monkeypatch.setattr(window, "open", lambda: window)
    monkeypatch.setattr(window, "close", lambda: None)
    monkeypatch.setattr(window, "poll_events", lambda: next(events))
    monkeypatch.setattr(window, "present", presented.append)
    monkeypatch.setattr(
        window,
        "_bind",
        lambda *_args: lambda *call_args: waits.append(call_args),
    )

    window.run(lambda: "frame")

    assert presented == ["frame"]
    assert waits == [(None, 1000), (None, 1000)]


def test_sdl_resize_event_watch_presents_intermediate_window_size(monkeypatch):
    monkeypatch.setattr(sdl3.sys, "platform", "win32")
    callbacks = []
    windows_message_hooks = []

    def add_event_watch(callback, _userdata):
        callbacks.append(callback)
        return True

    def remove_event_watch(callback, _userdata):
        callbacks.remove(callback)

    window = SDL3Window()
    window._lib = SimpleNamespace(
        SDL_AddEventWatch=add_event_watch,
        SDL_RemoveEventWatch=remove_event_watch,
        SDL_GetWindowID=lambda _window: 7,
    )
    window._window = object()
    window._get_windows_handle = lambda: 1
    window._set_windows_message_hook = windows_message_hooks.append
    monkeypatch.setattr(window, "open", lambda: window)
    monkeypatch.setattr(window, "close", lambda: None)
    monkeypatch.setattr(window, "sync_runtime_size", lambda _runtime: None)
    safe_area_sizes = []

    def get_safe_area(*, width, height):
        safe_area_sizes.append((width, height))
        return None

    monkeypatch.setattr(window, "get_safe_area", get_safe_area)
    current_sizes = [((800, 600), (800, 600))]
    monkeypatch.setattr(window, "get_sizes", lambda: current_sizes[0])
    monkeypatch.setattr(window, "_set_mouse_cursor", lambda _name: None)
    monkeypatch.setattr(window, "_pace_frame", lambda _started: None)
    bind = window._bind

    def bind_with_wait(name, restype, argtypes):
        if name == "SDL_WaitEventTimeout":
            return lambda *_args: False
        return bind(name, restype, argtypes)

    monkeypatch.setattr(window, "_bind", bind_with_wait)

    from compose.runtime import NativeRuntime
    from rendering import RendererCapabilities

    class NullRenderer:
        capabilities = RendererCapabilities(name="null-test")

        def __init__(self):
            self.size = None
            self.resized_sizes = []

        def clear(self, *_args, **_kwargs):
            pass

        def draw_rect(self, *_args, **_kwargs):
            pass

        def draw_text(self, *_args, **_kwargs):
            pass

        def save(self):
            return 0

        def restore(self):
            pass

        def clip_rect(self, *_args, **_kwargs):
            pass

        def resize(self, size):
            self.size = size
            self.resized_sizes.append(size)

    viewport_updates = []
    root = LayoutNode.box()
    root.on_viewport_resize = lambda width, height: viewport_updates.append(
        (width, height)
    )
    runtime = NativeRuntime(lambda: root, NullRenderer(), 640, 480)
    presented_sizes = []
    poll_count = 0

    def poll_input_events():
        nonlocal poll_count
        poll_count += 1
        if poll_count == 1:
            for width, height in ((790, 590), (800, 600)):
                current_sizes[0] = ((width, height), (width, height))
                resize_event = sdl3_events._Window(
                    type=sdl3_events.SDL_EVENT_WINDOW_RESIZED,
                    windowID=7,
                    data1=width,
                    data2=height,
                )
                event_buffer = ctypes.create_string_buffer(
                    bytes(resize_event).ljust(sdl3_events.SDL_EVENT_SIZE, b"\0")
                )
                for callback in callbacks:
                    callback(None, ctypes.cast(event_buffer, ctypes.c_void_p))
            message = sdl3._SDLWindowsMessage(
                hwnd=1,
                message=0x0005,
                lParam=(610 << 16) | 810,
            )
            for callback in windows_message_hooks:
                if callback is not None:
                    callback(None, ctypes.byref(message))
        else:
            runtime.quit_requested = True
        return []

    monkeypatch.setattr(window, "poll_input_events", poll_input_events)

    def record_present(frame):
        root = runtime.root
        presented_sizes.append(
            (
                runtime.width,
                runtime.height,
                frame.width,
                frame.height,
                root.bounds.width,
                root.bounds.height,
            )
        )

    monkeypatch.setattr(window, "present", record_present)

    window.run_runtime(
        runtime,
        lambda current: PixelFrame(
            current.pixel_width,
            current.pixel_height,
            bytes(current.pixel_width * current.pixel_height * 4),
        ),
    )

    assert presented_sizes[:2] == [
        (790, 590, 790, 590, 790, 590),
        (800, 600, 800, 600, 800, 600),
    ]
    assert presented_sizes[2] == (810, 610, 810, 610, 810, 610)
    assert viewport_updates[-3:] == [(790, 590), (800, 600), (810, 610)]
    assert safe_area_sizes[-3:] == [(790, 590), (800, 600), (810, 610)]
    assert (window.width, window.height) == (810, 610)
    assert (runtime.renderer.size.pixel_width, runtime.renderer.size.pixel_height) == (
        runtime.pixel_width,
        runtime.pixel_height,
    )
    assert runtime.renderer.resized_sizes[-1].width == 810
    assert callbacks == []


@pytest.mark.parametrize(
    ("raw_type", "event_type"),
    [
        (sdl3_events.SDL_EVENT_WINDOW_MINIMIZED, EventType.WINDOW_MINIMIZED),
        (sdl3_events.SDL_EVENT_WINDOW_MAXIMIZED, EventType.WINDOW_MAXIMIZED),
        (sdl3_events.SDL_EVENT_WINDOW_RESTORED, EventType.WINDOW_RESTORED),
    ],
)
def test_sdl_window_state_events_are_decoded(raw_type, event_type):
    raw_event = sdl3_events._Window(type=raw_type, windowID=7)

    event = sdl3_events.SDL3EventDecoder().decode(
        bytes(raw_event).ljust(sdl3_events.SDL_EVENT_SIZE, b"\0")
    )

    assert event.type is event_type
    assert event.window.window_id == 7


def _run_until_transition_finishes(clock, transition):
    for _ in range(60):
        if transition._handle is None:
            break
        clock.tick(1 / 60)
    assert transition._handle is None


def test_window_opening_fades_and_scales_root_then_restores_its_transform():
    root = LayoutNode.box()
    root.opacity = 0.8
    root.paint_transform = (4.0, 6.0, 1.2, 5.0)
    clock = AnimationClock()
    transition = _WindowTransition(root)

    transition.start_opening(clock)

    assert root.opacity == 0.0
    assert root.paint_transform == (4.0, 6.0, 1.2 * 0.1, 5.0)
    saw_overshoot = False
    for _ in range(60):
        clock.tick(1 / 60)
        if root.paint_transform[2] > 1.2:
            saw_overshoot = True
        if transition._handle is None:
            break

    assert saw_overshoot
    assert root.opacity == 0.8
    assert root.paint_transform == (4.0, 6.0, 1.2, 5.0)


def test_window_transition_grows_from_and_closes_to_configured_origin():
    root = LayoutNode.box()
    root.bounds = Rect(0, 0, 100, 80)
    clock = AnimationClock()
    transition = _WindowTransition(root, origin=(0.25, 0.75))

    transition.start_opening(clock)
    assert root.paint_transform == (-22.5, 18.0, 0.1, 0.0)

    def transformed_origin():
        dx, dy, scale, _angle = root.paint_transform
        return (50 + dx + scale * (25 - 50), 40 + dy + scale * (60 - 40))

    assert transformed_origin() == pytest.approx((25.0, 60.0))
    clock.tick(0.1)
    assert transformed_origin() == pytest.approx((25.0, 60.0))

    transition.animate_to(0.0, clock)
    _run_until_transition_finishes(clock, transition)

    assert transformed_origin() == pytest.approx((25.0, 60.0))
    assert root.paint_transform == (-22.5, 18.0, 0.1, 0.0)


def test_window_animation_origin_must_be_a_normalized_pair():
    with pytest.raises(ValueError):
        SDL3Window(window_animation_origin=(1.1, 0.5))


def test_window_close_reverses_an_in_flight_opening_and_finishes_at_zero_opacity():
    root = LayoutNode.box()
    clock = AnimationClock()
    transition = _WindowTransition(root)
    transition.start_opening(clock)
    clock.tick(0.1)
    opacity_before_close = root.opacity
    velocity_before_close = transition._velocity
    finished = []

    transition.animate_to(0.0, clock, on_finish=lambda: finished.append(True))

    assert root.opacity == opacity_before_close
    assert transition._velocity == velocity_before_close
    assert not finished
    _run_until_transition_finishes(clock, transition)

    assert root.opacity == 0.0
    assert root.paint_transform == (0.0, 0.0, 0.1, 0.0)
    assert finished == [True]


def test_window_transition_respects_reduced_motion():
    root = LayoutNode.box()
    clock = AnimationClock(reduced_motion=True)
    transition = _WindowTransition(root)
    finished = []

    transition.start_opening(clock)
    transition.animate_to(0.0, clock, on_finish=lambda: finished.append(True))

    assert root.opacity == 0.0
    assert root.paint_transform == (0.0, 0.0, 0.1, 0.0)
    assert finished == [True]


def test_sdl_window_close_request_is_decoded():
    raw_event = sdl3_events._Window(
        type=sdl3_events.SDL_EVENT_WINDOW_CLOSE_REQUESTED,
        windowID=7,
    )

    event = sdl3_events.SDL3EventDecoder().decode(
        bytes(raw_event).ljust(sdl3_events.SDL_EVENT_SIZE, b"\0")
    )

    assert event.type is EventType.WINDOW_CLOSE_REQUESTED
    assert event.window.window_id == 7


def test_runtime_presents_frames_until_window_close_animation_finishes(monkeypatch):
    root = LayoutNode.box()
    clock = AnimationClock()

    class Runtime:
        def __init__(self):
            self.root = root
            self.animation_clock = clock
            self.quit_requested = False
            self.frame_count = 0
            self.dispatcher = None
            self.renderer = object()

        def start(self):
            pass

        def render(self):
            self.frame_count += 1

        def process_pending(self):
            pass

        def advance_time(self, _delta_ms):
            if self.animation_clock.tick(0.05):
                self.render()

        def stop(self):
            pass

    runtime = Runtime()
    window = SDL3Window()
    events = iter(([], [sdl3_events.SDL3EventDecoder().decode(
        bytes(sdl3_events._Window(
            type=sdl3_events.SDL_EVENT_WINDOW_CLOSE_REQUESTED,
        )).ljust(sdl3_events.SDL_EVENT_SIZE, b"\0")
    )]))
    presented = []
    frame = PixelFrame(1, 1, bytes(4))

    monkeypatch.setattr(window, "open", lambda: window)
    monkeypatch.setattr(window, "close", lambda: None)
    monkeypatch.setattr(window, "sync_runtime_size", lambda _runtime: None)
    monkeypatch.setattr(window, "poll_input_events", lambda: next(events, []))
    monkeypatch.setattr(window, "present", lambda _frame: presented.append(root.opacity))
    monkeypatch.setattr(window, "_set_mouse_cursor", lambda _name: None)
    monkeypatch.setattr(window, "_pace_frame", lambda _started: None)

    window.run_runtime(runtime, lambda _runtime: frame)

    assert runtime.frame_count >= 4
    assert len(presented) >= 3
    assert root.opacity == 0.0
    assert root.paint_transform == (0.0, 0.0, 0.1, 0.0)


def test_minimized_window_skips_presentation_until_restored(monkeypatch):
    root = LayoutNode.box()
    clock = AnimationClock()

    class Runtime:
        def __init__(self):
            self.root = root
            self.animation_clock = clock
            self.quit_requested = False
            self.frame_count = 0
            self.dispatcher = None
            self.renderer = object()

        def start(self):
            pass

        def render(self):
            self.frame_count += 1

        def process_pending(self):
            pass

        def advance_time(self, _delta_ms):
            if self.animation_clock.tick(0.05):
                self.render()

        def stop(self):
            pass

    runtime = Runtime()
    window = SDL3Window()
    events = iter((
        [sdl3_events.SDL3EventDecoder().decode(bytes(sdl3_events._Window(
            type=sdl3_events.SDL_EVENT_WINDOW_MINIMIZED,
        )).ljust(sdl3_events.SDL_EVENT_SIZE, b"\0"))],
        [sdl3_events.SDL3EventDecoder().decode(bytes(sdl3_events._Window(
            type=sdl3_events.SDL_EVENT_WINDOW_RESTORED,
        )).ljust(sdl3_events.SDL_EVENT_SIZE, b"\0"))],
        [sdl3_events.SDL3EventDecoder().decode(bytes(sdl3_events._Window(
            type=sdl3_events.SDL_EVENT_WINDOW_CLOSE_REQUESTED,
        )).ljust(sdl3_events.SDL_EVENT_SIZE, b"\0"))],
    ))
    presented = []
    frame = PixelFrame(1, 1, bytes(4))

    monkeypatch.setattr(window, "open", lambda: window)
    monkeypatch.setattr(window, "close", lambda: None)
    monkeypatch.setattr(window, "sync_runtime_size", lambda _runtime: None)
    monkeypatch.setattr(window, "poll_input_events", lambda: next(events, []))
    monkeypatch.setattr(window, "present", lambda _frame: presented.append(runtime.frame_count))
    monkeypatch.setattr(window, "_set_mouse_cursor", lambda _name: None)
    monkeypatch.setattr(window, "_pace_frame", lambda _started: None)

    window.run_runtime(runtime, lambda _runtime: frame)

    assert presented
    assert presented[0] > 1