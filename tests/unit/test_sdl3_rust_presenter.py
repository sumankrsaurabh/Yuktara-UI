import ctypes
import threading

import pytest

import integrations.events
from backends.sdl3 import PixelFrame, SDL3Window, _SDLFRect
from backends.sdl3_events import _NativeSDL3Presenter
from backends.rust_renderer import NativeSkiaSurface


pytestmark = pytest.mark.skipif(
    _NativeSDL3Presenter is None or NativeSkiaSurface is None,
    reason="native SDL3 presenter is unavailable",
)


def _native_function(callbacks, result_type, argument_types, implementation):
    callback = ctypes.CFUNCTYPE(result_type, *argument_types)(implementation)
    callbacks.append(callback)
    return callback


def test_cpu_presentation_uses_rust_texture_and_preserves_aspect_ratio(monkeypatch):
    calls = []
    callbacks = []
    output_width = 16
    output_height = 8

    functions = {
        "SDL_CreateTexture": _native_function(
            callbacks,
            ctypes.c_void_p,
            [
                ctypes.c_void_p,
                ctypes.c_uint32,
                ctypes.c_int,
                ctypes.c_int,
                ctypes.c_int,
            ],
            lambda renderer, fmt, access, width, height: (
                calls.append(("create", renderer, fmt, access, width, height))
                or 0x1234
            ),
        ),
        "SDL_DestroyTexture": _native_function(
            callbacks,
            None,
            [ctypes.c_void_p],
            lambda texture: calls.append(("destroy", texture)),
        ),
        "SDL_UpdateTexture": _native_function(
            callbacks,
            ctypes.c_bool,
            [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int],
            lambda renderer, _rect, pixels, pitch: (
                calls.append(
                    ("update", renderer, ctypes.string_at(pixels, pitch * 2), pitch)
                )
                or True
            ),
        ),
        "SDL_SetRenderDrawColor": _native_function(
            callbacks,
            ctypes.c_bool,
            [
                ctypes.c_void_p,
                ctypes.c_uint8,
                ctypes.c_uint8,
                ctypes.c_uint8,
                ctypes.c_uint8,
            ],
            lambda renderer, red, green, blue, alpha: (
                calls.append(("color", renderer, red, green, blue, alpha)) or True
            ),
        ),
        "SDL_RenderClear": _native_function(
            callbacks,
            ctypes.c_bool,
            [ctypes.c_void_p],
            lambda renderer: calls.append(("clear", renderer)) or True,
        ),
        "SDL_RenderTexture": _native_function(
            callbacks,
            ctypes.c_bool,
            [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p],
            lambda renderer, texture, _source, destination: (
                calls.append(
                    (
                        "copy",
                        renderer,
                        texture,
                        None
                        if not destination
                        else tuple(
                            getattr(
                                ctypes.cast(
                                    destination, ctypes.POINTER(_SDLFRect)
                                ).contents,
                                name,
                            )
                            for name in ("x", "y", "w", "h")
                        ),
                    )
                )
                or True
            ),
        ),
        "SDL_RenderPresent": _native_function(
            callbacks,
            None,
            [ctypes.c_void_p],
            lambda renderer: calls.append(("present", renderer)),
        ),
        "SDL_GetRenderOutputSize": _native_function(
            callbacks,
            ctypes.c_bool,
            [
                ctypes.c_void_p,
                ctypes.POINTER(ctypes.c_int),
                ctypes.POINTER(ctypes.c_int),
            ],
            lambda _renderer, width, height: (
                setattr(width.contents, "value", output_width)
                or setattr(height.contents, "value", output_height)
                or True
            ),
        ),
        "SDL_GetError": _native_function(
            callbacks, ctypes.c_char_p, [], lambda: b"mock SDL error"
        ),
    }

    window = SDL3Window()
    window._renderer = 0x55
    monkeypatch.setattr(window, "_assert_open", lambda: None)
    monkeypatch.setattr(window, "_bind", lambda name, *_args: functions[name])
    pixels = bytes(range(16))

    window.present(PixelFrame(2, 2, pixels))

    assert window._texture_size == (2, 2)
    assert ("update", 0x1234, pixels, 8) in calls
    assert ("color", 0x55, 0, 0, 0, 255) in calls
    assert ("copy", 0x55, 0x1234, (4.0, 0.0, 8.0, 8.0)) in calls
    assert calls[-1] == ("present", 0x55)

    window.close()
    assert calls[-1] == ("destroy", 0x1234)


def test_native_presenter_can_own_renderer_lifecycle():
    calls = []
    callbacks = []
    functions = {}
    symbols = {}
    symbol_names = {
        "create_renderer": "SDL_CreateRenderer",
        "destroy_renderer": "SDL_DestroyRenderer",
        "create_texture": "SDL_CreateTexture",
        "destroy_texture": "SDL_DestroyTexture",
        "update_texture": "SDL_UpdateTexture",
        "set_draw_color": "SDL_SetRenderDrawColor",
        "render_clear": "SDL_RenderClear",
        "render_texture": "SDL_RenderTexture",
        "render_present": "SDL_RenderPresent",
        "get_output_size": "SDL_GetRenderOutputSize",
        "get_error": "SDL_GetError",
    }

    def register(name, result_type, argument_types, implementation):
        callback = _native_function(
            callbacks, result_type, argument_types, implementation
        )
        functions[name] = ctypes.cast(callback, ctypes.c_void_p).value
        symbols[symbol_names[name]] = callback

    register(
        "create_renderer",
        ctypes.c_void_p,
        [ctypes.c_void_p, ctypes.c_char_p],
        lambda window, name: calls.append(("create_renderer", window, name)) or 0x5678,
    )
    register(
        "destroy_renderer",
        None,
        [ctypes.c_void_p],
        lambda renderer: calls.append(("destroy_renderer", renderer)),
    )
    register(
        "create_texture",
        ctypes.c_void_p,
        [
            ctypes.c_void_p,
            ctypes.c_uint32,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
        ],
        lambda *_args: 0x1234,
    )
    register(
        "destroy_texture",
        None,
        [ctypes.c_void_p],
        lambda _texture: None,
    )
    register(
        "update_texture",
        ctypes.c_bool,
        [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int],
        lambda texture, _rect, pixels, pitch: (
            calls.append(
                ("update", texture, ctypes.string_at(pixels, pitch * 2), pitch)
            )
            or True
        ),
    )
    register(
        "set_draw_color",
        ctypes.c_bool,
        [
            ctypes.c_void_p,
            ctypes.c_uint8,
            ctypes.c_uint8,
            ctypes.c_uint8,
            ctypes.c_uint8,
        ],
        lambda *_args: True,
    )
    register("render_clear", ctypes.c_bool, [ctypes.c_void_p], lambda *_args: True)
    register(
        "render_texture",
        ctypes.c_bool,
        [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p],
        lambda *_args: True,
    )
    register("render_present", None, [ctypes.c_void_p], lambda *_args: None)
    register(
        "get_output_size",
        ctypes.c_bool,
        [
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(ctypes.c_int),
        ],
        lambda *_args: True,
    )
    register("get_error", ctypes.c_char_p, [], lambda: b"mock SDL error")

    window = SDL3Window()
    window._window = 0x99
    window._bind = lambda name, *_args: symbols[name]
    presenter = window._create_native_presenter(create_renderer=True)
    window._native_presenter = presenter
    window._native_renderer_owned = True
    window._renderer = presenter.renderer_pointer

    assert presenter.renderer_pointer == 0x5678
    assert presenter.owns_renderer
    surface = NativeSkiaSurface(2, 2, 1.0, 0.0, 0.0)
    surface.clear(0xFF112233)
    window._opened = True
    window._window = 0x99
    window.preserve_aspect = False
    window._thread_id = threading.get_ident()
    window._native_presenter_attempted = True
    assert window.present_surface(surface)
    assert calls[1][0:2] == ("update", 0x1234)
    assert calls[1][2] == bytes((0x11, 0x22, 0x33, 0xFF)) * 4
    assert calls[1][3] == 8
    window.close()
    assert calls[0] == ("create_renderer", 0x99, None)
    assert calls[-1] == ("destroy_renderer", 0x5678)
