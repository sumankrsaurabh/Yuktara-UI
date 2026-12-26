import ctypes
import threading
from time import perf_counter
from types import SimpleNamespace

import pytest

import integrations.events
from backends.sdl3 import SDL3Window
from backends.sdl3_events import _NativeSDL3Window


pytestmark = pytest.mark.skipif(
    _NativeSDL3Window is None,
    reason="native SDL3 window wrapper is unavailable",
)


def _native_function(callbacks, result_type, argument_types, implementation):
    callback = ctypes.CFUNCTYPE(result_type, *argument_types)(implementation)
    callbacks.append(callback)
    return callback


def _window_functions(
    callbacks,
    calls,
    window_pointer=0x1234,
    size_result=True,
    window_flags=0,
):
    error = ctypes.create_string_buffer(b"mock SDL error")
    callbacks.append(error)

    def get_window_size(_window, width, height):
        width.contents.value = 640
        height.contents.value = 480
        return True

    def get_window_size_in_pixels(_window, width, height):
        width.contents.value = 1280
        height.contents.value = 960
        return True

    return {
        "SDL_CreateWindow": _native_function(
            callbacks,
            ctypes.c_void_p,
            [ctypes.c_char_p, ctypes.c_int, ctypes.c_int, ctypes.c_uint64],
            lambda title, width, height, flags: (
                calls.append(("create", title, width, height, flags))
                or window_pointer
            ),
        ),
        "SDL_DestroyWindow": _native_function(
            callbacks,
            None,
            [ctypes.c_void_p],
            lambda window: calls.append(("destroy", window)),
        ),
        "SDL_SetWindowSize": _native_function(
            callbacks,
            ctypes.c_bool,
            [ctypes.c_void_p, ctypes.c_int, ctypes.c_int],
            lambda window, width, height: (
                calls.append(("resize", window, width, height)) or size_result
            ),
        ),
        "SDL_SetWindowMinimumSize": _native_function(
            callbacks,
            ctypes.c_bool,
            [ctypes.c_void_p, ctypes.c_int, ctypes.c_int],
            lambda window, width, height: (
                calls.append(("minimum", window, width, height)) or size_result
            ),
        ),
        "SDL_SyncWindow": _native_function(
            callbacks,
            ctypes.c_bool,
            [ctypes.c_void_p],
            lambda window: calls.append(("sync", window)) or True,
        ),
        "SDL_GetWindowSize": _native_function(
            callbacks,
            ctypes.c_bool,
            [
                ctypes.c_void_p,
                ctypes.POINTER(ctypes.c_int),
                ctypes.POINTER(ctypes.c_int),
            ],
            get_window_size,
        ),
        "SDL_GetWindowSizeInPixels": _native_function(
            callbacks,
            ctypes.c_bool,
            [
                ctypes.c_void_p,
                ctypes.POINTER(ctypes.c_int),
                ctypes.POINTER(ctypes.c_int),
            ],
            get_window_size_in_pixels,
        ),
        "SDL_GetWindowPixelDensity": _native_function(
            callbacks,
            ctypes.c_float,
            [ctypes.c_void_p],
            lambda _window: 2.0,
        ),
        "SDL_GetWindowDisplayScale": _native_function(
            callbacks,
            ctypes.c_float,
            [ctypes.c_void_p],
            lambda _window: 2.0,
        ),
        "SDL_MinimizeWindow": _native_function(
            callbacks,
            ctypes.c_bool,
            [ctypes.c_void_p],
            lambda window: calls.append(("minimize", window)) or True,
        ),
        "SDL_GetWindowFlags": _native_function(
            callbacks,
            ctypes.c_uint64,
            [ctypes.c_void_p],
            lambda _window: window_flags,
        ),
        "SDL_SetWindowFullscreen": _native_function(
            callbacks,
            ctypes.c_bool,
            [ctypes.c_void_p, ctypes.c_bool],
            lambda window, fullscreen: (
                calls.append(("fullscreen", window, fullscreen)) or True
            ),
        ),
        "SDL_MaximizeWindow": _native_function(
            callbacks,
            ctypes.c_bool,
            [ctypes.c_void_p],
            lambda window: calls.append(("maximize", window)) or True,
        ),
        "SDL_RestoreWindow": _native_function(
            callbacks,
            ctypes.c_bool,
            [ctypes.c_void_p],
            lambda window: calls.append(("restore", window)) or True,
        ),
        "SDL_PushEvent": _native_function(
            callbacks,
            ctypes.c_bool,
            [ctypes.c_void_p],
            lambda event: (
                calls.append((
                    "push_event",
                    ctypes.cast(event, ctypes.POINTER(ctypes.c_uint32)).contents.value,
                ))
                or True
            ),
        ),
        "SDL_GetError": _native_function(
            callbacks,
            ctypes.c_void_p,
            [],
            lambda: ctypes.addressof(error),
        ),
    }


def test_native_window_owner_creates_and_destroys_once():
    calls = []
    callbacks = []
    functions = _window_functions(callbacks, calls)
    pointer_map = {
        name: ctypes.cast(function, ctypes.c_void_p).value
        for name, function in functions.items()
    }

    owner = _NativeSDL3Window("native", 640, 480, 5, {
        "create_window": pointer_map["SDL_CreateWindow"],
        "destroy_window": pointer_map["SDL_DestroyWindow"],
        "set_window_size": pointer_map["SDL_SetWindowSize"],
        "set_window_minimum_size": pointer_map["SDL_SetWindowMinimumSize"],
        "sync_window": pointer_map["SDL_SyncWindow"],
        "get_window_size": pointer_map["SDL_GetWindowSize"],
        "get_window_size_in_pixels": pointer_map["SDL_GetWindowSizeInPixels"],
        "get_window_pixel_density": pointer_map["SDL_GetWindowPixelDensity"],
        "get_window_display_scale": pointer_map["SDL_GetWindowDisplayScale"],
        "minimize_window": pointer_map["SDL_MinimizeWindow"],
        "get_window_flags": pointer_map["SDL_GetWindowFlags"],
        "set_window_fullscreen": pointer_map["SDL_SetWindowFullscreen"],
        "maximize_window": pointer_map["SDL_MaximizeWindow"],
        "restore_window": pointer_map["SDL_RestoreWindow"],
        "push_event": pointer_map["SDL_PushEvent"],
        "get_error": pointer_map["SDL_GetError"],
    })

    assert owner.window_pointer == 0x1234
    assert calls == [("create", b"native", 640, 480, 5)]
    owner.resize(800, 600)
    owner.set_minimum_size(320, 240)
    assert owner.sync()
    assert owner.get_sizes() == (640, 480, 1280, 960, 2.0, 2.0)
    owner.close()
    owner.close()
    assert calls[-1] == ("destroy", 0x1234)
    assert calls[1:4] == [
        ("resize", 0x1234, 800, 600),
        ("minimum", 0x1234, 320, 240),
        ("sync", 0x1234),
    ]
    assert len(calls) == 5


def test_native_window_owner_handles_window_state_operations():
    calls = []
    callbacks = []
    functions = _window_functions(
        callbacks, calls, window_flags=0x00000081
    )
    pointer_map = {
        name: ctypes.cast(function, ctypes.c_void_p).value
        for name, function in functions.items()
    }
    owner = _NativeSDL3Window("native", 640, 480, 0, {
        "create_window": pointer_map["SDL_CreateWindow"],
        "destroy_window": pointer_map["SDL_DestroyWindow"],
        "set_window_size": pointer_map["SDL_SetWindowSize"],
        "set_window_minimum_size": pointer_map["SDL_SetWindowMinimumSize"],
        "get_window_size": pointer_map["SDL_GetWindowSize"],
        "minimize_window": pointer_map["SDL_MinimizeWindow"],
        "get_window_flags": pointer_map["SDL_GetWindowFlags"],
        "set_window_fullscreen": pointer_map["SDL_SetWindowFullscreen"],
        "maximize_window": pointer_map["SDL_MaximizeWindow"],
        "restore_window": pointer_map["SDL_RestoreWindow"],
        "push_event": pointer_map["SDL_PushEvent"],
        "get_error": pointer_map["SDL_GetError"],
    })

    owner.minimize()
    owner.toggle_fullscreen()
    owner.toggle_maximize()
    owner.request_close()

    assert calls[1:] == [
        ("minimize", 0x1234),
        ("fullscreen", 0x1234, False),
        ("restore", 0x1234),
        ("push_event", 0x100),
    ]


def test_native_window_owner_reports_sdl_create_errors():
    calls = []
    callbacks = []
    functions = _window_functions(callbacks, calls, window_pointer=None)
    pointer_map = {
        name: ctypes.cast(function, ctypes.c_void_p).value
        for name, function in functions.items()
    }

    with pytest.raises(RuntimeError, match="SDL_CreateWindow failed: mock SDL error"):
        _NativeSDL3Window("failed", 640, 480, 0, {
            "create_window": pointer_map["SDL_CreateWindow"],
            "destroy_window": pointer_map["SDL_DestroyWindow"],
            "set_window_size": pointer_map["SDL_SetWindowSize"],
            "set_window_minimum_size": pointer_map["SDL_SetWindowMinimumSize"],
            "get_window_size": pointer_map["SDL_GetWindowSize"],
            "minimize_window": pointer_map["SDL_MinimizeWindow"],
            "get_window_flags": pointer_map["SDL_GetWindowFlags"],
            "set_window_fullscreen": pointer_map["SDL_SetWindowFullscreen"],
            "maximize_window": pointer_map["SDL_MaximizeWindow"],
            "restore_window": pointer_map["SDL_RestoreWindow"],
            "push_event": pointer_map["SDL_PushEvent"],
            "get_error": pointer_map["SDL_GetError"],
        })


def test_native_window_owner_reports_resize_errors():
    callbacks = []
    functions = _window_functions(callbacks, [], size_result=False)
    pointer_map = {
        name: ctypes.cast(function, ctypes.c_void_p).value
        for name, function in functions.items()
    }
    owner = _NativeSDL3Window("native", 640, 480, 0, {
        "create_window": pointer_map["SDL_CreateWindow"],
        "destroy_window": pointer_map["SDL_DestroyWindow"],
        "set_window_size": pointer_map["SDL_SetWindowSize"],
        "set_window_minimum_size": pointer_map["SDL_SetWindowMinimumSize"],
        "get_window_size": pointer_map["SDL_GetWindowSize"],
        "minimize_window": pointer_map["SDL_MinimizeWindow"],
        "get_window_flags": pointer_map["SDL_GetWindowFlags"],
        "set_window_fullscreen": pointer_map["SDL_SetWindowFullscreen"],
        "maximize_window": pointer_map["SDL_MaximizeWindow"],
        "restore_window": pointer_map["SDL_RestoreWindow"],
        "push_event": pointer_map["SDL_PushEvent"],
        "get_error": pointer_map["SDL_GetError"],
    })

    with pytest.raises(RuntimeError, match="SDL_SetWindowSize failed: mock SDL error"):
        owner.resize(800, 600)


def test_window_resize_uses_native_window_owner(monkeypatch):
    calls = []
    window = SDL3Window()
    window._opened = True
    window._window = 0x1234
    window._thread_id = threading.get_ident()
    window._native_window_handle = SimpleNamespace(
        resize=lambda width, height: calls.append((width, height))
    )
    monkeypatch.setattr(
        window,
        "_bind",
        lambda *_args: pytest.fail("ctypes resize should not be used"),
    )

    window.resize(800, 600)

    assert calls == [(800, 600)]


def test_get_sizes_uses_native_window_owner_and_updates_scale(monkeypatch):
    window = SDL3Window()
    window._opened = True
    window._window = 0x1234
    window._thread_id = threading.get_ident()
    window._native_window_handle = SimpleNamespace(
        get_sizes=lambda: (1280, 960, 2560, 1920, 2.0, 3.0)
    )
    monkeypatch.setattr(
        window,
        "_bind",
        lambda *_args: pytest.fail("ctypes size queries should not be used"),
    )

    assert window.get_sizes() == ((853, 640), (2560, 1920))
    assert window.coordinate_scale == 1.5


def test_frame_pacing_uses_nanosecond_delay_for_high_refresh(monkeypatch):
    delays = []
    window = SDL3Window()
    window._lib = object()
    window.actual_vsync = 0
    window.display_metrics = SimpleNamespace(refresh_rate=240.0)
    window._native_event_pump = SimpleNamespace(
        delay_precise=lambda nanoseconds: delays.append(nanoseconds) or True
    )
    monkeypatch.setattr(
        window,
        "_bind",
        lambda *_args: pytest.fail("millisecond SDL_Delay should not be used"),
    )

    window._pace_frame(perf_counter() - 0.0001)

    assert len(delays) == 1
    assert 3_000_000 <= delays[0] <= 4_166_667


def test_window_close_uses_native_owner_instead_of_destroying_twice(monkeypatch):
    calls = []
    callbacks = []
    functions = _window_functions(callbacks, calls)
    window = SDL3Window()
    monkeypatch.setattr(window, "_bind", lambda name, *_args: functions[name])
    owner = window._create_native_window("native", 640, 480, 0)
    window._native_window_handle = owner
    window._window = owner.window_pointer
    window._lib = object()
    window._thread_id = threading.get_ident()
    monkeypatch.setattr(window, "_set_mouse_cursor", lambda _name: None)
    monkeypatch.setattr(window, "_release_title_bar", lambda: None)

    window.close()

    assert calls[-1] == ("destroy", 0x1234)
    assert len(calls) == 2
    assert window._native_window_handle is None
