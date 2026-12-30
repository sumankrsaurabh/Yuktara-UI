"""SDL3 window + texture presentation backend, loaded dynamically with ctypes.

This module intentionally avoids a mandatory Python SDL binding. It talks to
the stable SDL3 C ABI and keeps SDL optional until a window is actually opened.
Frames passed to present() must be tightly packed RGBA8 bytes.
"""

from __future__ import annotations

import ctypes
import ctypes.util
import sys
import threading
from collections import deque
from contextlib import nullcontext
from dataclasses import dataclass, field, replace
from math import cos, isfinite, radians, sin, sqrt
from time import perf_counter
from typing import Callable, Sequence

from .materials import (
    CocoaTitleBar,
    TITLE_BAR_MODES,
    TitleBar,
    apply_cocoa_corner_radius,
    apply_windows_corner_preference,
    windows_material,
)

SDL_INIT_VIDEO = 0x00000020
SDL_WINDOW_RESIZABLE = 0x00000020
SDL_WINDOW_BORDERLESS = 0x00000010
SDL_WINDOW_HIGH_PIXEL_DENSITY = 0x00002000
SDL_WINDOW_OPENGL = 0x00000002
SDL_TEXTUREACCESS_STREAMING = 1
SDL_GL_RED_SIZE = 0
SDL_GL_GREEN_SIZE = 1
SDL_GL_BLUE_SIZE = 2
SDL_GL_ALPHA_SIZE = 3
SDL_GL_DOUBLEBUFFER = 5
SDL_GL_STENCIL_SIZE = 7
SDL_GL_CONTEXT_MAJOR_VERSION = 17
SDL_GL_CONTEXT_MINOR_VERSION = 18
SDL_GL_CONTEXT_PROFILE_MASK = 21
SDL_GL_CONTEXT_PROFILE_CORE = 0x0001
SDL_EVENT_QUIT = 0x100
SDL_RENDERER_VSYNC_DISABLED = 0
SDL_RENDERER_VSYNC_ADAPTIVE = -1
SDL_HINT_IME_IMPLEMENTED_UI = b"SDL_IME_IMPLEMENTED_UI"
SDL_HITTEST_NORMAL = 0
SDL_HITTEST_DRAGGABLE = 1
SDL_HITTEST_RESIZE_TOPLEFT = 2
SDL_HITTEST_RESIZE_TOP = 3
SDL_HITTEST_RESIZE_TOPRIGHT = 4
SDL_HITTEST_RESIZE_RIGHT = 5
SDL_HITTEST_RESIZE_BOTTOMRIGHT = 6
SDL_HITTEST_RESIZE_BOTTOM = 7
SDL_HITTEST_RESIZE_BOTTOMLEFT = 8
SDL_HITTEST_RESIZE_LEFT = 9


class _SDLDialogFileFilter(ctypes.Structure):
    _fields_ = [("name", ctypes.c_char_p), ("pattern", ctypes.c_char_p)]


class _SDLRect(ctypes.Structure):
    _fields_ = [
        ("x", ctypes.c_int),
        ("y", ctypes.c_int),
        ("w", ctypes.c_int),
        ("h", ctypes.c_int),
    ]


class _SDLFRect(ctypes.Structure):
    _fields_ = [
        ("x", ctypes.c_float),
        ("y", ctypes.c_float),
        ("w", ctypes.c_float),
        ("h", ctypes.c_float),
    ]


class _SDLWindowsPoint(ctypes.Structure):
    _fields_ = [("x", ctypes.c_int32), ("y", ctypes.c_int32)]


_SDLWindowHitTest = ctypes.CFUNCTYPE(
    ctypes.c_int,
    ctypes.c_void_p,
    ctypes.POINTER(_SDLWindowsPoint),
    ctypes.c_void_p,
)


class _SDLWindowsMessage(ctypes.Structure):
    _fields_ = [
        ("hwnd", ctypes.c_void_p),
        ("message", ctypes.c_uint32),
        ("wParam", ctypes.c_size_t),
        ("lParam", ctypes.c_ssize_t),
        ("time", ctypes.c_uint32),
        ("pt", _SDLWindowsPoint),
    ]


_SDLWindowsMessageHook = getattr(
    ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE
)(
    ctypes.c_bool,
    ctypes.c_void_p,
    ctypes.POINTER(_SDLWindowsMessage),
)


_SDLEventFilter = ctypes.CFUNCTYPE(
    ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p
)


_SDLDialogCallback = ctypes.CFUNCTYPE(
    None, ctypes.c_void_p, ctypes.POINTER(ctypes.c_char_p), ctypes.c_int
)


def _window_resize_hit_test(x, y, width, height, edge_size):
    """Return SDL's native resize hit-test region for a borderless window edge."""
    if width <= 0 or height <= 0 or edge_size <= 0:
        return SDL_HITTEST_NORMAL
    left = x < edge_size
    right = x >= width - edge_size
    top = y < edge_size
    bottom = y >= height - edge_size
    if top and left:
        return SDL_HITTEST_RESIZE_TOPLEFT
    if top and right:
        return SDL_HITTEST_RESIZE_TOPRIGHT
    if bottom and left:
        return SDL_HITTEST_RESIZE_BOTTOMLEFT
    if bottom and right:
        return SDL_HITTEST_RESIZE_BOTTOMRIGHT
    if top:
        return SDL_HITTEST_RESIZE_TOP
    if right:
        return SDL_HITTEST_RESIZE_RIGHT
    if bottom:
        return SDL_HITTEST_RESIZE_BOTTOM
    if left:
        return SDL_HITTEST_RESIZE_LEFT
    return SDL_HITTEST_NORMAL


def sys_byteorder_little() -> bool:
    return sys.byteorder == "little"


# SDL_PIXELFORMAT_RGBA32 is an alias for the byte-array order RGBA.
# SDL's packed pixel enum differs by host byte order.
SDL_PIXELFORMAT_RGBA32 = (
    0x16762004 if sys_byteorder_little() else 0x16462004
)


@dataclass(frozen=True, slots=True)
class PixelFrame:
    width: int
    height: int
    pixels: bytes
    row_bytes: int | None = None

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ValueError("Frame dimensions must be positive.")
        stride = self.row_bytes if self.row_bytes is not None else self.width * 4
        if stride < self.width * 4:
            raise ValueError("RGBA row stride cannot be smaller than width * 4.")
        if len(self.pixels) != stride * self.height:
            raise ValueError(
                f"Expected {stride * self.height} pixel bytes, got {len(self.pixels)}."
            )
        object.__setattr__(self, "row_bytes", stride)


@dataclass(frozen=True, slots=True)
class DisplayMetrics:
    """Current display characteristics for the monitor hosting a window."""

    display_id: int
    width: int
    height: int
    pixel_density: float
    refresh_rate: float
    refresh_rate_numerator: int = 0
    refresh_rate_denominator: int = 0


class _SDLDisplayMode(ctypes.Structure):
    _fields_ = [
        ("displayID", ctypes.c_uint32),
        ("format", ctypes.c_uint32),
        ("w", ctypes.c_int),
        ("h", ctypes.c_int),
        ("pixel_density", ctypes.c_float),
        ("refresh_rate", ctypes.c_float),
        ("refresh_rate_numerator", ctypes.c_int),
        ("refresh_rate_denominator", ctypes.c_int),
        ("internal", ctypes.c_void_p),
    ]


def _fit_window_size(display_width: int, display_height: int) -> tuple[int, int]:
    """Choose a comfortable launch size that fits the active display."""
    for name, value in (
        ("display width", display_width),
        ("display height", display_height),
    ):
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{name} must be an integer")
        if value <= 0:
            raise ValueError(f"{name} must be positive")

    scale = min(0.8, 1440 / display_width, 900 / display_height)
    return (
        max(1, round(display_width * scale)),
        max(1, round(display_height * scale)),
    )


@dataclass(frozen=True, slots=True)
class SDLEvent:
    """Minimal normalized event. `raw_type` preserves SDL3 event identity."""

    raw_type: int
    quit_requested: bool = False
    raw: bytes = b""
    _text_buffer: object | None = field(default=None, repr=False, compare=False)


class SDL3Error(RuntimeError):
    """Raised when SDL3 cannot initialize or complete an operation."""


_WINDOW_ANIMATION_INITIAL_SCALE = 0.1
_WINDOW_ANIMATION_MIN_SCALE = 0.04
_WINDOW_ANIMATION_MAX_SCALE = 1.03
_WINDOW_ANIMATION_SPRING_STIFFNESS = 320.0
_WINDOW_ANIMATION_SPRING_DAMPING = 0.78
_WINDOW_ANIMATION_POSITION_THRESHOLD = 0.001
_WINDOW_ANIMATION_VELOCITY_THRESHOLD = 0.01


class _WindowTransition:
    """Scale root content from a configurable launcher-like anchor."""

    def __init__(self, root, origin=(0.5, 1.0)):
        self.root = root
        self._base_opacity = root.opacity
        self._base_transform = root.paint_transform
        bounds = root.bounds
        self._center = (bounds.x + bounds.width / 2, bounds.y + bounds.height / 2)
        local_origin = (
            bounds.x + bounds.width * origin[0],
            bounds.y + bounds.height * origin[1],
        )
        dx, dy, scale, angle = self._base_transform or (0.0, 0.0, 1.0, 0.0)
        center_x, center_y = self._center
        relative_x = local_origin[0] - center_x
        relative_y = local_origin[1] - center_y
        angle_radians = radians(angle)
        self._origin = (
            center_x + dx + scale * (
                relative_x * cos(angle_radians) - relative_y * sin(angle_radians)
            ),
            center_y + dy + scale * (
                relative_x * sin(angle_radians) + relative_y * cos(angle_radians)
            ),
        )
        self._progress = 1.0
        self._position = 1.0
        self._velocity = 0.0
        self._target = 1.0
        self._clock = None
        self._handle = None

    def _apply(self, progress):
        self._progress = progress
        visible_progress = max(0.0, min(1.0, progress))
        self.root.opacity = self._base_opacity * visible_progress
        if progress == 1.0:
            self.root.paint_transform = self._base_transform
            return
        dx, dy, scale, angle = self._base_transform or (0.0, 0.0, 1.0, 0.0)
        animated_scale = _WINDOW_ANIMATION_INITIAL_SCALE + (
            1.0 - _WINDOW_ANIMATION_INITIAL_SCALE
        ) * progress
        animated_scale = max(
            _WINDOW_ANIMATION_MIN_SCALE,
            min(_WINDOW_ANIMATION_MAX_SCALE, animated_scale),
        )
        center_x, center_y = self._center
        origin_x, origin_y = self._origin
        animated_dx = (
            animated_scale * dx
            + (1.0 - animated_scale) * (origin_x - center_x)
        )
        animated_dy = (
            animated_scale * dy
            + (1.0 - animated_scale) * (origin_y - center_y)
        )
        self.root.paint_transform = (
            animated_dx, animated_dy, scale * animated_scale, angle
        )

    def start_opening(self, clock):
        self._position = 0.0
        self._velocity = 0.0
        self._apply(0.0)
        self.animate_to(1.0, clock)

    def animate_to(self, target, clock, *, on_finish=None):
        if self._handle is not None and self._clock is not None:
            self._clock.cancel(self._handle)
            self._handle = None
        self._target = target
        if (
            abs(self._position - target) < _WINDOW_ANIMATION_POSITION_THRESHOLD
            and abs(self._velocity) < _WINDOW_ANIMATION_VELOCITY_THRESHOLD
        ):
            self._position = target
            self._velocity = 0.0
            self._apply(target)
            if on_finish is not None:
                on_finish()
            return
        if clock.reduced_motion:
            self._position = target
            self._velocity = 0.0
            self._apply(target)
            if on_finish is not None:
                on_finish()
            return

        self._clock = clock

        def step(dt):
            remaining = dt
            while remaining > 0.0:
                step_dt = min(remaining, 1.0 / 120.0)
                acceleration = (
                    -_WINDOW_ANIMATION_SPRING_STIFFNESS
                    * (self._position - target)
                    - 2.0
                    * _WINDOW_ANIMATION_SPRING_DAMPING
                    * sqrt(_WINDOW_ANIMATION_SPRING_STIFFNESS)
                    * self._velocity
                )
                self._velocity += acceleration * step_dt
                self._position += self._velocity * step_dt
                remaining -= step_dt
            self._apply(self._position)
            return not (
                abs(self._position - target) < _WINDOW_ANIMATION_POSITION_THRESHOLD
                and abs(self._velocity) < _WINDOW_ANIMATION_VELOCITY_THRESHOLD
            )

        def finish():
            self._position = target
            self._velocity = 0.0
            self._apply(target)
            self._handle = None
            if on_finish is not None:
                on_finish()

        self._handle = clock.register(
            step, on_finish=finish, requires_layout=False
        )


class SDL3Window:
    """SDL3 window using CPU texture presentation or an owned OpenGL context.

    SDL calls and presentation must remain on the thread that opens the window.
    The event API intentionally exposes raw SDL_Event bytes for the next input
    adapter layer; only the global quit event is normalized in this milestone.
    ``window_animation_origin`` is a normalized client-area anchor; SDL does not
    expose the operating system's Dock or taskbar icon position.
    ``window_corner_radius`` uses native window rounding where the platform
    supports it; Windows exposes a rounded/square preference rather than an
    arbitrary per-window radius.
    """

    def __init__(
            self,
            title: str = "Yuktara UI",
            width: int | None = None,
            height: int | None = None,
            *,
            resizable: bool = True,
            borderless: bool = False,
            high_dpi: bool = True,
            min_width: int = 320,
            min_height: int = 240,
            preserve_aspect: bool = True,
            vsync: int = 1,
            library_path: str | None = None,
            gpu_backend: str = "cpu",
            icon_path: str | None = None,
            title_bar_mode: TitleBar | str = TitleBar.AUTO,
            title_bar_dark: bool | None = None,
            window_animation_origin: tuple[float, float] = (0.5, 1.0),
            window_corner_radius: float | None = None,
    ) -> None:
        if (width is None) != (height is None):
            raise ValueError("width and height must be provided together")
        for name, value in (("width", width), ("height", height)):
            if value is None:
                continue
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError(f"{name} must be an integer")
            if value <= 0:
                raise ValueError("Window dimensions must be positive.")
        for name, value in (("min_width", min_width), ("min_height", min_height)):
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError(f"{name} must be an integer")
        if min_width < 0 or min_height < 0 or (min_width == 0) != (min_height == 0):
            raise ValueError("minimum window dimensions must both be zero or positive")
        if not isinstance(resizable, bool):
            raise TypeError("resizable must be a boolean")
        if not isinstance(borderless, bool):
            raise TypeError("borderless must be a boolean")
        if not isinstance(high_dpi, bool) or not isinstance(preserve_aspect, bool):
            raise TypeError("high_dpi and preserve_aspect must be booleans")
        if isinstance(vsync, bool) or not isinstance(vsync, int):
            raise TypeError("vsync must be an integer interval")
        if vsync < -1:
            raise ValueError("vsync must be -1 (adaptive), 0 (off), or a positive interval")
        if not isinstance(gpu_backend, str) or gpu_backend not in {"cpu", "opengl"}:
            raise ValueError("gpu_backend must be 'cpu' or 'opengl'.")
        if icon_path is not None and not isinstance(icon_path, str):
            raise TypeError("icon_path must be a string or None")
        if not isinstance(title_bar_mode, str):
            raise TypeError("title_bar_mode must be a string")
        if title_bar_mode not in TITLE_BAR_MODES:
            raise ValueError(f"title_bar_mode must be one of {TITLE_BAR_MODES}")
        if title_bar_dark is not None and not isinstance(title_bar_dark, bool):
            raise TypeError("title_bar_dark must be a bool or None")
        if window_corner_radius is not None:
            if isinstance(window_corner_radius, bool) or not isinstance(
                window_corner_radius, (int, float)
            ):
                raise TypeError(
                    "window_corner_radius must be a finite non-negative number or None"
                )
            window_corner_radius = float(window_corner_radius)
            if not isfinite(window_corner_radius) or window_corner_radius < 0:
                raise ValueError(
                    "window_corner_radius must be a finite non-negative number"
                )
        if (
            not isinstance(window_animation_origin, tuple)
            or len(window_animation_origin) != 2
            or any(
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
                or not 0.0 <= value <= 1.0
                for value in window_animation_origin
            )
        ):
            raise ValueError(
                "window_animation_origin must be a normalized (x, y) tuple"
            )
        self.title = title
        self.width = width
        self.height = height
        self.resizable = resizable
        self.borderless = borderless
        self.high_dpi = high_dpi
        self.min_width = min_width
        self.min_height = min_height
        self.preserve_aspect = preserve_aspect
        self.requested_vsync = vsync
        self.actual_vsync: int | None = None
        self.gl_vendor: str | None = None
        self.gl_renderer: str | None = None
        self.hardware_accelerated = False
        self.display_metrics: DisplayMetrics | None = None
        self.letterbox_color = (0, 0, 0, 255)
        self.library_path = library_path
        self.gpu_backend = gpu_backend
        self.icon_path = icon_path
        self.window_animation_origin = window_animation_origin
        self.applied_title_bar_mode = 'auto'
        self._cocoa_title = None
        self.title_bar_mode = title_bar_mode
        self.title_bar_dark = title_bar_dark
        self.window_corner_radius = window_corner_radius
        self._coordinate_scale = 1.0
        self._pixel_density = 1.0
        self._display_scale = 1.0
        self._lib = None
        self._system_cursors = {}
        self._cursor_name = "default"
        self._sdl_initialized = False
        self._window = None
        self._native_window_handle = None
        self._renderer = None
        self._gl_context = None
        self._gl_viewport = None
        self._texture = None
        self._texture_size: tuple[int, int] | None = None
        self._native_presenter = None
        self._native_presenter_attempted = False
        self._native_renderer_owned = False
        self._native_event_pump = None
        self._native_wait_event_timeout_pointer = None
        self._native_wait_event_timeout_resolved = False
        self._event_decoder = None
        self._opened = False
        self._closed = False
        self._thread_id = None
        self._windows_message_hook = None
        self._window_hit_test_callback = None
        self._dialog_lock = threading.Lock()
        self._dialog_results = deque()
        self._dialog_callbacks = {}
        self._next_dialog_token = 1

    def _load_library(self):
        if self._lib is not None:
            return self._lib

        # Preserve explicit paths, but verify the runtime is at the framework's
        # supported SDL3 baseline. Older system SDL builds are not silently used.
        if self.library_path:
            try:
                candidate = ctypes.CDLL(self.library_path)
                version_fn = candidate.SDL_GetVersion
                version_fn.restype = ctypes.c_int
                version_fn.argtypes = []
                version = int(version_fn())
                if version >= 3_004_020:
                    self._lib = candidate
                    return self._lib
            except (OSError, AttributeError, TypeError, ValueError):
                pass

        try:
            from dependencies import ensure_sdl3_runtime

            library_path = ensure_sdl3_runtime()
            self._lib = ctypes.CDLL(library_path)
            return self._lib
        except Exception as exc:
            raise SDL3Error(
                "Yuktara UI could not prepare SDL3 3.4.20 automatically. "
                "Check the network connection and, on Linux, ensure a C "
                "compiler/build toolchain is available. You can override the "
                f"library path with YUKTARA_UI_SDL3_LIBRARY. Details: {exc}"
            ) from exc

    def _bind(self, name, restype, argtypes):
        fn = getattr(self._lib, name)
        fn.restype = restype
        fn.argtypes = argtypes
        return fn

    def _create_native_window(self, title: str, width: int, height: int, flags: int):
        from .sdl3_events import _NativeSDL3Window

        if _NativeSDL3Window is None:
            return None
        signatures = {
            "create_window": (
                "SDL_CreateWindow",
                ctypes.c_void_p,
                [ctypes.c_char_p, ctypes.c_int, ctypes.c_int, ctypes.c_uint64],
            ),
            "destroy_window": (
                "SDL_DestroyWindow",
                None,
                [ctypes.c_void_p],
            ),
            "set_window_size": (
                "SDL_SetWindowSize",
                ctypes.c_bool,
                [ctypes.c_void_p, ctypes.c_int, ctypes.c_int],
            ),
            "set_window_minimum_size": (
                "SDL_SetWindowMinimumSize",
                ctypes.c_bool,
                [ctypes.c_void_p, ctypes.c_int, ctypes.c_int],
            ),
            "get_window_size": (
                "SDL_GetWindowSize",
                ctypes.c_bool,
                [
                    ctypes.c_void_p,
                    ctypes.POINTER(ctypes.c_int),
                    ctypes.POINTER(ctypes.c_int),
                ],
            ),
            "minimize_window": (
                "SDL_MinimizeWindow",
                ctypes.c_bool,
                [ctypes.c_void_p],
            ),
            "get_window_flags": (
                "SDL_GetWindowFlags",
                ctypes.c_uint64,
                [ctypes.c_void_p],
            ),
            "set_window_fullscreen": (
                "SDL_SetWindowFullscreen",
                ctypes.c_bool,
                [ctypes.c_void_p, ctypes.c_bool],
            ),
            "maximize_window": (
                "SDL_MaximizeWindow",
                ctypes.c_bool,
                [ctypes.c_void_p],
            ),
            "restore_window": (
                "SDL_RestoreWindow",
                ctypes.c_bool,
                [ctypes.c_void_p],
            ),
            "push_event": (
                "SDL_PushEvent",
                ctypes.c_bool,
                [ctypes.c_void_p],
            ),
            "get_error": ("SDL_GetError", ctypes.c_char_p, []),
        }
        function_pointers = {}
        for name, (symbol, result_type, arguments) in signatures.items():
            function = self._bind(symbol, result_type, arguments)
            try:
                pointer = ctypes.cast(function, ctypes.c_void_p).value
            except (ctypes.ArgumentError, TypeError, ValueError):
                return None
            if not pointer:
                raise SDL3Error(f"SDL function pointer unavailable: {symbol}")
            function_pointers[name] = pointer
        optional_signatures = {
            "sync_window": (
                "SDL_SyncWindow",
                ctypes.c_bool,
                [ctypes.c_void_p],
            ),
            "get_window_size_in_pixels": (
                "SDL_GetWindowSizeInPixels",
                ctypes.c_bool,
                [
                    ctypes.c_void_p,
                    ctypes.POINTER(ctypes.c_int),
                    ctypes.POINTER(ctypes.c_int),
                ],
            ),
            "get_window_pixel_density": (
                "SDL_GetWindowPixelDensity",
                ctypes.c_float,
                [ctypes.c_void_p],
            ),
            "get_window_display_scale": (
                "SDL_GetWindowDisplayScale",
                ctypes.c_float,
                [ctypes.c_void_p],
            ),
        }
        for name, (symbol, result_type, arguments) in optional_signatures.items():
            try:
                function = self._bind(symbol, result_type, arguments)
            except AttributeError:
                continue
            try:
                pointer = ctypes.cast(function, ctypes.c_void_p).value
            except (ctypes.ArgumentError, TypeError, ValueError):
                continue
            if pointer:
                function_pointers[name] = pointer
        try:
            return _NativeSDL3Window(title, width, height, flags, function_pointers)
        except RuntimeError as exc:
            raise SDL3Error(str(exc)) from exc

    def _call_native_window(self, method_name: str, *args) -> bool:
        owner = self._native_window_handle
        method = getattr(owner, method_name, None) if owner is not None else None
        if not callable(method):
            return False
        try:
            result = method(*args)
        except RuntimeError as exc:
            raise SDL3Error(str(exc)) from exc
        return result is not False

    def _set_mouse_cursor(self, name):
        """Reuse SDL_SystemCursor handles on the window thread."""
        if name == self._cursor_name:
            return
        ids = {"text": 1, "ew-resize": 7, "ns-resize": 8, "grab": 9,
               "grabbing": 9, "pointer": 11}
        cursor_id = ids.get(name)
        try:
            if cursor_id is None:
                cursor = self._bind("SDL_GetDefaultCursor", ctypes.c_void_p, [])()
            else:
                if cursor_id not in self._system_cursors:
                    create = self._bind("SDL_CreateSystemCursor", ctypes.c_void_p, [ctypes.c_int])
                    self._system_cursors[cursor_id] = create(cursor_id)
                cursor = self._system_cursors[cursor_id]
            if cursor and self._bind("SDL_SetCursor", ctypes.c_bool, [ctypes.c_void_p])(cursor):
                self._cursor_name = name
            elif not cursor and cursor_id is not None:
                self._set_mouse_cursor("default")
        except AttributeError:
            # Some embedded SDL builds omit mouse support.
            return

    def _set_windows_message_hook(self, callback) -> None:
        if sys.platform != "win32":
            return
        set_hook = self._bind(
            "SDL_SetWindowsMessageHook",
            None,
            [_SDLWindowsMessageHook, ctypes.c_void_p],
        )
        native_callback = (
            callback
            if callback is not None
            else ctypes.cast(None, _SDLWindowsMessageHook)
        )
        set_hook(native_callback, None)
        self._windows_message_hook = callback

    def _apply_windows_native_title_bar(self, mode, *, initial=False) -> str:
        """Apply native Windows title-bar icon and DWM backdrop customization."""
        window_handle = self._get_windows_handle()
        if not window_handle:
            return "auto"

        if initial and self.icon_path:
            try:
                user32 = ctypes.windll.user32
                load_image = user32.LoadImageW
                load_image.restype = ctypes.c_void_p
                load_image.argtypes = [
                    ctypes.c_void_p,
                    ctypes.c_wchar_p,
                    ctypes.c_uint,
                    ctypes.c_int,
                    ctypes.c_int,
                    ctypes.c_uint,
                ]
                icon = load_image(
                    None,
                    self.icon_path,
                    1,
                    256,
                    256,
                    0x00000010,
                )
                if icon:
                    send_message = user32.SendMessageW
                    send_message.restype = ctypes.c_ssize_t
                    send_message.argtypes = [
                        ctypes.c_void_p,
                        ctypes.c_uint,
                        ctypes.c_size_t,
                        ctypes.c_ssize_t,
                    ]
                    send_message(int(window_handle), 0x0080, 1, int(icon))
                    send_message(int(window_handle), 0x0080, 0, int(icon))
            except (AttributeError, OSError, ValueError):
                pass

        try:
            dwm = ctypes.windll.dwmapi
            set_attribute = dwm.DwmSetWindowAttribute
            set_attribute.restype = ctypes.c_long
            set_attribute.argtypes = [
                ctypes.c_void_p,
                ctypes.c_uint,
                ctypes.c_void_p,
                ctypes.c_uint,
            ]

            return windows_material(window_handle, mode, self.title_bar_dark, set_attribute)
        except (AttributeError, OSError):
            return "auto"

    def _apply_title_bar(self, *, initial=False):
        self.applied_title_bar_mode = "auto"
        if self.borderless:
            return
        mode = TitleBar(self.title_bar_mode).resolve().value
        if sys.platform == "win32":
            self.applied_title_bar_mode = self._apply_windows_native_title_bar(mode, initial=initial)
        elif sys.platform == "darwin":
            if self._cocoa_title is None and mode == "auto" and self.title_bar_dark is None:
                return
            try:
                if self._cocoa_title is None:
                    pointer = self._native_pointer(b"SDL.window.cocoa.window")
                    if not pointer:
                        return
                    self._cocoa_title = CocoaTitleBar(pointer)
                self.applied_title_bar_mode = self._cocoa_title.apply(mode, self.title_bar_dark)
            except Exception as exc:
                # Cocoa exceptions and missing optional bindings must not break the SDL window.
                import logging
                logging.getLogger(__name__).warning("Native title bar unavailable: %s", exc)
                self._release_title_bar()

    def _apply_window_corner_radius(self):
        radius = self.window_corner_radius
        if radius is None:
            return
        try:
            if sys.platform == "win32":
                window_handle = self._get_windows_handle()
                if not window_handle:
                    return
                dwm = ctypes.windll.dwmapi
                set_attribute = dwm.DwmSetWindowAttribute
                set_attribute.restype = ctypes.c_long
                set_attribute.argtypes = [
                    ctypes.c_void_p,
                    ctypes.c_uint,
                    ctypes.c_void_p,
                    ctypes.c_uint,
                ]
                apply_windows_corner_preference(
                    window_handle, radius, set_attribute
                )
            elif sys.platform == "darwin":
                pointer = self._native_pointer(b"SDL.window.cocoa.window")
                if pointer:
                    apply_cocoa_corner_radius(pointer, radius)
        except Exception as exc:
            import logging

            logging.getLogger(__name__).warning(
                "Native window corner radius unavailable: %s", exc
            )

    def _install_borderless_resize_hit_test(self):
        try:
            set_hit_test = self._bind(
                "SDL_SetWindowHitTest",
                ctypes.c_bool,
                [ctypes.c_void_p, _SDLWindowHitTest, ctypes.c_void_p],
            )
        except AttributeError:
            return
        callback = _SDLWindowHitTest(self._borderless_resize_hit_test)
        if set_hit_test(self._window, callback, None):
            self._window_hit_test_callback = callback

    def _borderless_resize_hit_test(self, _window, point, _data):
        if not self.borderless or not self.resizable or not point:
            return SDL_HITTEST_NORMAL
        try:
            width = ctypes.c_int()
            height = ctypes.c_int()
            self._bind(
                "SDL_GetWindowSize",
                None,
                [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int)],
            )(self._window, ctypes.byref(width), ctypes.byref(height))
            return _window_resize_hit_test(
                point.contents.x, point.contents.y, width.value, height.value, 8
            )
        except Exception:
            return SDL_HITTEST_NORMAL

    def _release_title_bar(self):
        if self._cocoa_title is not None:
            try:
                self._cocoa_title.reset()
            except Exception as exc:
                import logging
                logging.getLogger(__name__).warning("Could not restore the Cocoa title bar: %s", exc)
            finally:
                self._cocoa_title = None

    def _get_windows_handle(self):
        return self._native_pointer(b"SDL.window.win32.hwnd")

    def _native_pointer(self, key):
        properties = self._bind(
            "SDL_GetWindowProperties", ctypes.c_uint32, [ctypes.c_void_p]
        )(self._window)
        if not properties:
            raise SDL3Error(f"SDL_GetWindowProperties failed: {self._error()}")
        return self._bind(
            "SDL_GetPointerProperty",
            ctypes.c_void_p,
            [ctypes.c_uint32, ctypes.c_char_p, ctypes.c_void_p],
        )(properties, key, None)

    def _error(self) -> str:
        try:
            self._bind("SDL_GetError", ctypes.c_char_p, [])
            value = self._lib.SDL_GetError()
            return value.decode("utf-8", "replace") if value else "unknown SDL error"
        except Exception:
            return "unknown SDL error"

    def _read_gl_identity(self) -> None:
        get_proc_address = self._bind(
            "SDL_GL_GetProcAddress", ctypes.c_void_p, [ctypes.c_char_p]
        )
        address = get_proc_address(b"glGetString")
        if not address:
            return
        function_type = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)
        get_string = function_type(ctypes.c_char_p, ctypes.c_uint)(address)

        def read(name: int) -> str | None:
            value = get_string(name)
            return value.decode("utf-8", "replace") if value else None

        self.gl_vendor = read(0x1F00)
        self.gl_renderer = read(0x1F01)
        normalized_renderer = (self.gl_renderer or "").lower()
        software_markers = (
            "llvmpipe",
            "softpipe",
            "swiftshader",
            "software rasterizer",
            "swrast",
            "gdi generic",
            "basic render driver",
        )
        self.hardware_accelerated = bool(normalized_renderer) and not any(
            marker in normalized_renderer for marker in software_markers
        )

    def _apply_vsync(self) -> None:
        if self.gpu_backend == "opengl":
            try:
                set_vsync = self._bind(
                    "SDL_GL_SetSwapInterval", ctypes.c_bool, [ctypes.c_int]
                )
                if set_vsync(self.requested_vsync):
                    self.actual_vsync = self.requested_vsync
                elif self.requested_vsync != SDL_RENDERER_VSYNC_DISABLED and set_vsync(
                    SDL_RENDERER_VSYNC_DISABLED
                ):
                    self.actual_vsync = SDL_RENDERER_VSYNC_DISABLED
                else:
                    self.actual_vsync = None
            except AttributeError:
                self.actual_vsync = None
            return
        try:
            set_vsync = self._bind(
                "SDL_SetRenderVSync", ctypes.c_bool,
                [ctypes.c_void_p, ctypes.c_int],
            )
            if set_vsync(self._renderer, self.requested_vsync):
                self.actual_vsync = self.requested_vsync
            elif self.requested_vsync != SDL_RENDERER_VSYNC_DISABLED and set_vsync(
                    self._renderer, SDL_RENDERER_VSYNC_DISABLED
            ):
                self.actual_vsync = SDL_RENDERER_VSYNC_DISABLED
            else:
                self.actual_vsync = None
        except AttributeError:
            self.actual_vsync = None

    def _resolve_default_size(self) -> tuple[int, int]:
        try:
            display_id = int(self._bind("SDL_GetPrimaryDisplay", ctypes.c_uint32, [])())
            if not display_id:
                return 1100, 720
            mode = self._bind(
                "SDL_GetCurrentDisplayMode", ctypes.POINTER(_SDLDisplayMode),
                [ctypes.c_uint32],
            )(display_id)
            if not mode:
                return 1100, 720
        except AttributeError:
            return 1100, 720

        display_mode = mode.contents
        density = float(display_mode.pixel_density)
        if not isfinite(density) or density <= 0:
            density = 1.0
        display_width = round(display_mode.w / density)
        display_height = round(display_mode.h / density)
        if display_width <= 0 or display_height <= 0:
            return 1100, 720
        return _fit_window_size(display_width, display_height)

    def open(self) -> "SDL3Window":
        if self._opened:
            self._assert_open()
            return self
        if self._closed:
            raise SDL3Error("A closed SDL3Window cannot be reopened.")
        self._lib = self._load_library()
        self._thread_id = threading.get_ident()

        try:
            # The framework paints SDL text-editing pre-edit strings itself;
            # keep candidate-list presentation native to the operating system.
            try:
                set_hint = self._bind(
                    "SDL_SetHint", ctypes.c_bool, [ctypes.c_char_p, ctypes.c_char_p]
                )
            except AttributeError:
                set_hint = None
            if set_hint is not None and not set_hint(
                    SDL_HINT_IME_IMPLEMENTED_UI, b"composition"
            ):
                raise SDL3Error(f"SDL_SetHint for IME composition failed: {self._error()}")

            init = self._bind("SDL_Init", ctypes.c_bool, [ctypes.c_uint])
            if not init(SDL_INIT_VIDEO):
                raise SDL3Error(f"SDL_Init failed: {self._error()}")
            self._sdl_initialized = True
            if self.width is None:
                self.width, self.height = self._resolve_default_size()

            if self.gpu_backend == "opengl":
                set_gl_attribute = self._bind(
                    "SDL_GL_SetAttribute", ctypes.c_bool, [ctypes.c_int, ctypes.c_int]
                )
                gl_attributes = (
                    (SDL_GL_CONTEXT_MAJOR_VERSION, 3),
                    (SDL_GL_CONTEXT_MINOR_VERSION, 3),
                    (SDL_GL_CONTEXT_PROFILE_MASK, SDL_GL_CONTEXT_PROFILE_CORE),
                    (SDL_GL_DOUBLEBUFFER, 1),
                    (SDL_GL_RED_SIZE, 8),
                    (SDL_GL_GREEN_SIZE, 8),
                    (SDL_GL_BLUE_SIZE, 8),
                    (SDL_GL_ALPHA_SIZE, 8),
                    (SDL_GL_STENCIL_SIZE, 8),
                )
                for attribute, value in gl_attributes:
                    if not set_gl_attribute(attribute, value):
                        raise SDL3Error(
                            f"SDL_GL_SetAttribute({attribute}) failed: {self._error()}"
                        )

            flags = SDL_WINDOW_RESIZABLE if self.resizable else 0
            if self.borderless:
                flags |= SDL_WINDOW_BORDERLESS
            if self.high_dpi:
                flags |= SDL_WINDOW_HIGH_PIXEL_DENSITY
            if self.gpu_backend == "opengl":
                flags |= SDL_WINDOW_OPENGL
            title_bytes = self.title.encode("utf-8")
            native_title = title_bytes.split(b"\0", 1)[0].decode("utf-8")
            self._native_window_handle = self._create_native_window(
                native_title, self.width, self.height, flags
            )
            if self._native_window_handle is not None:
                self._window = self._native_window_handle.window_pointer
            else:
                create_window = self._bind(
                    "SDL_CreateWindow",
                    ctypes.c_void_p,
                    [ctypes.c_char_p, ctypes.c_int, ctypes.c_int, ctypes.c_uint64],
                )
                self._window = create_window(
                    title_bytes, self.width, self.height, flags
                )
            if not self._window:
                raise SDL3Error(f"SDL_CreateWindow failed: {self._error()}")
            self._apply_title_bar(initial=True)
            self._apply_window_corner_radius()
            if self.borderless and self.resizable:
                self._install_borderless_resize_hit_test()

            try:
                pixel_density = float(self._bind(
                    "SDL_GetWindowPixelDensity", ctypes.c_float, [ctypes.c_void_p]
                )(self._window))
                display_scale = float(self._bind(
                    "SDL_GetWindowDisplayScale", ctypes.c_float, [ctypes.c_void_p]
                )(self._window))
                if (isfinite(pixel_density) and pixel_density > 0
                        and isfinite(display_scale) and display_scale > 0):
                    self._coordinate_scale = display_scale / pixel_density
            except AttributeError:
                pass

            # Width/height are public UI-unit dimensions. SDL window coordinates
            # are physical pixels on Windows/X11 but logical points on macOS/
            # Wayland, so convert the initial request using the same display scale.
            if self._coordinate_scale != 1.0 and not hasattr(sys, "getandroidapilevel"):
                native_width = round(self.width * self._coordinate_scale)
                native_height = round(self.height * self._coordinate_scale)
                if not self._call_native_window("resize", native_width, native_height):
                    set_size = self._bind(
                        "SDL_SetWindowSize", ctypes.c_bool,
                        [ctypes.c_void_p, ctypes.c_int, ctypes.c_int],
                    )
                    if not set_size(self._window, native_width, native_height):
                        raise SDL3Error(f"SDL_SetWindowSize failed: {self._error()}")
                if not self._call_native_window("sync"):
                    try:
                        sync_window = self._bind(
                            "SDL_SyncWindow", ctypes.c_bool, [ctypes.c_void_p]
                        )
                        sync_window(self._window)
                    except AttributeError:
                        pass

            if self.min_width and self.min_height and not hasattr(sys, "getandroidapilevel"):
                minimum_width = round(self.min_width * self._coordinate_scale)
                minimum_height = round(self.min_height * self._coordinate_scale)
                if not self._call_native_window(
                    "set_minimum_size", minimum_width, minimum_height
                ):
                    set_minimum = self._bind(
                        "SDL_SetWindowMinimumSize", ctypes.c_bool,
                        [ctypes.c_void_p, ctypes.c_int, ctypes.c_int],
                    )
                    if not set_minimum(self._window, minimum_width, minimum_height):
                        raise SDL3Error(
                            f"SDL_SetWindowMinimumSize failed: {self._error()}"
                        )

            if self.gpu_backend == "opengl":
                create_context = self._bind(
                    "SDL_GL_CreateContext", ctypes.c_void_p, [ctypes.c_void_p]
                )
                self._gl_context = create_context(self._window)
                if not self._gl_context:
                    raise SDL3Error(f"SDL_GL_CreateContext failed: {self._error()}")
                make_current = self._bind(
                    "SDL_GL_MakeCurrent",
                    ctypes.c_bool,
                    [ctypes.c_void_p, ctypes.c_void_p],
                )
                if not make_current(self._window, self._gl_context):
                    raise SDL3Error(f"SDL_GL_MakeCurrent failed: {self._error()}")
                get_proc_address = self._bind(
                    "SDL_GL_GetProcAddress", ctypes.c_void_p, [ctypes.c_char_p]
                )
                viewport_address = get_proc_address(b"glViewport")
                if not viewport_address:
                    raise SDL3Error("SDL_GL_GetProcAddress(glViewport) failed.")
                function_type = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)
                viewport_type = function_type(
                    None, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int
                )
                self._gl_viewport = viewport_type(viewport_address)
                self._read_gl_identity()
            else:
                self._native_presenter = self._create_native_presenter(
                    create_renderer=True
                )
                if self._native_presenter is not None:
                    self._renderer = self._native_presenter.renderer_pointer
                    self._native_renderer_owned = True
                    self._native_presenter_attempted = True
                else:
                    create_renderer = self._bind(
                        "SDL_CreateRenderer",
                        ctypes.c_void_p,
                        [ctypes.c_void_p, ctypes.c_char_p],
                    )
                    self._renderer = create_renderer(self._window, None)
                    if not self._renderer:
                        raise SDL3Error(f"SDL_CreateRenderer failed: {self._error()}")

            self._apply_vsync()
            self._opened = True
            try:
                self.display_metrics = self.get_display_metrics()
            except (AttributeError, SDL3Error):
                self.display_metrics = None
            return self
        except Exception:
            self.close()
            raise

    def _assert_open(self) -> None:
        if not self._opened or self._closed:
            raise SDL3Error("Open the SDL3 window before using it.")
        current = threading.get_ident()
        if current != self._thread_id:
            raise SDL3Error("SDL window operations must run on the opening thread.")

    def make_current(self) -> None:
        """Make the SDL-owned OpenGL context current and refresh its viewport."""
        self._assert_open()
        if self._gl_context is None:
            raise SDL3Error("This SDL3 window does not own an OpenGL context.")
        make_current = self._bind(
            "SDL_GL_MakeCurrent", ctypes.c_bool,
            [ctypes.c_void_p, ctypes.c_void_p],
        )
        if not make_current(self._window, self._gl_context):
            raise SDL3Error(f"SDL_GL_MakeCurrent failed: {self._error()}")
        if self._gl_viewport is not None:
            _, (width, height) = self.get_sizes()
            if width <= 0 or height <= 0:
                raise SDL3Error("SDL returned invalid OpenGL drawable dimensions.")
            self._gl_viewport(0, 0, width, height)

    def get_proc_address(self, name: str) -> int:
        """Return an OpenGL entry point for the current SDL context."""
        self.make_current()
        if not isinstance(name, str) or not name.isascii():
            raise TypeError("OpenGL procedure names must be ASCII strings.")
        address = self._bind(
            "SDL_GL_GetProcAddress", ctypes.c_void_p, [ctypes.c_char_p]
        )(name.encode("ascii"))
        if not address:
            return 0
        return int(address)

    def present_surface(self, surface) -> bool:
        self._assert_open()
        if self.gpu_backend == "opengl":
            return False
        if not self._native_presenter_attempted:
            self._native_presenter = self._create_native_presenter()
            self._native_presenter_attempted = True
        presenter = self._native_presenter
        present_surface = getattr(presenter, "present_surface", None)
        if not callable(present_surface):
            return False
        color = self.letterbox_color
        try:
            present_surface(
                surface,
                (color[0], color[1], color[2], color[3]),
                self.preserve_aspect,
            )
        except RuntimeError as exc:
            raise SDL3Error(str(exc)) from exc
        self._texture_size = presenter.texture_size
        return True

    def _ensure_texture(self, width: int, height: int) -> None:
        if self._texture is not None and self._texture_size == (width, height):
            return
        if self._texture is not None:
            self._bind("SDL_DestroyTexture", None, [ctypes.c_void_p])(self._texture)
            self._texture = None
            self._texture_size = None
        create_texture = self._bind(
            "SDL_CreateTexture",
            ctypes.c_void_p,
            [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int],
        )
        self._texture = create_texture(
            self._renderer,
            SDL_PIXELFORMAT_RGBA32,
            SDL_TEXTUREACCESS_STREAMING,
            width,
            height,
        )
        if not self._texture:
            raise SDL3Error(f"SDL_CreateTexture failed: {self._error()}")
        self._texture_size = (width, height)

    def _create_native_presenter(self, *, create_renderer=False):
        from .sdl3_events import _NativeSDL3Presenter

        if _NativeSDL3Presenter is None:
            return None
        signatures = {
            "create_texture": (
                "SDL_CreateTexture",
                ctypes.c_void_p,
                [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_int, ctypes.c_int],
            ),
            "destroy_texture": ("SDL_DestroyTexture", None, [ctypes.c_void_p]),
            "update_texture": (
                "SDL_UpdateTexture",
                ctypes.c_bool,
                [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int],
            ),
            "set_draw_color": (
                "SDL_SetRenderDrawColor",
                ctypes.c_bool,
                [
                    ctypes.c_void_p,
                    ctypes.c_uint8,
                    ctypes.c_uint8,
                    ctypes.c_uint8,
                    ctypes.c_uint8,
                ],
            ),
            "render_clear": ("SDL_RenderClear", ctypes.c_bool, [ctypes.c_void_p]),
            "render_texture": (
                "SDL_RenderTexture",
                ctypes.c_bool,
                [
                    ctypes.c_void_p,
                    ctypes.c_void_p,
                    ctypes.POINTER(_SDLFRect),
                    ctypes.POINTER(_SDLFRect),
                ],
            ),
            "render_present": ("SDL_RenderPresent", None, [ctypes.c_void_p]),
            "get_output_size": (
                "SDL_GetRenderOutputSize",
                ctypes.c_bool,
                [
                    ctypes.c_void_p,
                    ctypes.POINTER(ctypes.c_int),
                    ctypes.POINTER(ctypes.c_int),
                ],
            ),
            "get_error": ("SDL_GetError", ctypes.c_char_p, []),
        }
        if create_renderer:
            signatures["create_renderer"] = (
                "SDL_CreateRenderer",
                ctypes.c_void_p,
                [ctypes.c_void_p, ctypes.c_char_p],
            )
            signatures["destroy_renderer"] = (
                "SDL_DestroyRenderer",
                None,
                [ctypes.c_void_p],
            )
        function_pointers = {}
        for name, (symbol, result_type, arguments) in signatures.items():
            function = self._bind(symbol, result_type, arguments)
            try:
                pointer = ctypes.cast(function, ctypes.c_void_p).value
            except (ctypes.ArgumentError, TypeError):
                return None
            if not pointer:
                raise SDL3Error(f"SDL function pointer unavailable: {symbol}")
            function_pointers[name] = pointer
        return _NativeSDL3Presenter(
            int(self._renderer or 0),
            SDL_PIXELFORMAT_RGBA32,
            SDL_TEXTUREACCESS_STREAMING,
            function_pointers,
            int(self._window or 0) if create_renderer else None,
        )

    def start_text_input(self) -> None:
        """Activate SDL3 committed text input for this window."""
        self._assert_open()
        start = self._bind("SDL_StartTextInput", ctypes.c_bool, [ctypes.c_void_p])
        if not start(self._window):
            raise SDL3Error(f"SDL_StartTextInput failed: {self._error()}")

    def stop_text_input(self) -> None:
        """Deactivate SDL3 text input for this window."""
        self._assert_open()
        stop = self._bind("SDL_StopTextInput", ctypes.c_bool, [ctypes.c_void_p])
        if not stop(self._window):
            raise SDL3Error(f"SDL_StopTextInput failed: {self._error()}")

    def set_text_input_area(
            self, x: int, y: int, width: int, height: int, cursor: int = 0
    ) -> None:
        """Position the native IME candidate window near the current text caret.

        Coordinates are logical window coordinates as required by SDL3.
        The cursor is the horizontal offset from the input rectangle's x edge.
        """
        self._assert_open()
        values = (x, y, width, height, cursor)
        if any(not isinstance(value, int) or isinstance(value, bool) for value in values):
            raise TypeError("text input area coordinates and cursor must be integers")
        if width <= 0 or height <= 0 or cursor < 0:
            raise ValueError("text input area must have positive dimensions and a non-negative cursor")
        scale = self._coordinate_scale
        rect = _SDLRect(
            round(x * scale), round(y * scale),
            max(1, round(width * scale)), max(1, round(height * scale)),
        )
        set_area = self._bind(
            "SDL_SetTextInputArea", ctypes.c_bool,
            [ctypes.c_void_p, ctypes.POINTER(_SDLRect), ctypes.c_int],
        )
        if not set_area(self._window, ctypes.byref(rect), round(cursor * scale)):
            raise SDL3Error(f"SDL_SetTextInputArea failed: {self._error()}")

    def clear_composition(self) -> None:
        """Ask SDL3 to dismiss the active platform input-method composition."""
        self._assert_open()
        clear = self._bind("SDL_ClearComposition", ctypes.c_bool, [ctypes.c_void_p])
        if not clear(self._window):
            raise SDL3Error(f"SDL_ClearComposition failed: {self._error()}")

    def get_clipboard_text(self) -> str:
        """Read UTF-8 text from the OS clipboard through SDL3."""
        self._assert_open()
        getter = self._bind("SDL_GetClipboardText", ctypes.c_void_p, [])
        free = self._bind("SDL_free", None, [ctypes.c_void_p])
        pointer = getter()
        if not pointer:
            return ""
        try:
            return ctypes.string_at(pointer).decode("utf-8", "replace")
        finally:
            free(pointer)

    def set_clipboard_text(self, text: str) -> None:
        """Write UTF-8 text to the OS clipboard through SDL3."""
        self._assert_open()
        if not isinstance(text, str):
            raise TypeError("clipboard text must be a string")
        if "\0" in text:
            raise ValueError("clipboard text cannot contain a NUL character")
        setter = self._bind("SDL_SetClipboardText", ctypes.c_bool, [ctypes.c_char_p])
        if not setter(text.encode("utf-8")):
            raise SDL3Error(f"SDL_SetClipboardText failed: {self._error()}")

    # TextField accepts a clipboard service with get_text()/set_text().
    def get_text(self) -> str:
        return self.get_clipboard_text()

    def set_text(self, text: str) -> None:
        self.set_clipboard_text(text)

    def _start_file_dialog(self, function_name: str, callback: Callable,
                           filters: Sequence[tuple[str, str]] = (), *,
                           default_location: str | None = None,
                           allow_many: bool = False, folder: bool = False) -> None:
        """Start an SDL native file dialog and marshal completion to the UI thread."""
        self._assert_open()
        if not callable(callback):
            raise TypeError("file dialog callback must be callable")
        encoded_filters = []
        for item in filters:
            if (not isinstance(item, (tuple, list)) or len(item) != 2 or
                    not all(isinstance(value, str) and value for value in item)):
                raise ValueError("filters must be (display_name, extension_pattern) pairs")
            name, pattern = item
            if pattern != "*" and any(ch not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.;"
                                      for ch in pattern):
                raise ValueError("filter patterns may contain only extensions separated by semicolons")
            encoded_filters.append((name.encode("utf-8"), pattern.encode("utf-8")))
        filter_array = None
        if encoded_filters:
            filter_array = (_SDLDialogFileFilter * len(encoded_filters))(
                *[_SDLDialogFileFilter(name, pattern) for name, pattern in encoded_filters]
            )
        location = default_location.encode("utf-8") if default_location else None
        with self._dialog_lock:
            token = self._next_dialog_token
            self._next_dialog_token += 1

            # Keep the C callback, filter array and encoded strings alive until
            # SDL reports completion. The callback itself only queues data.
            def completed(_userdata, filelist, selected_filter):
                paths = None
                if filelist:
                    collected = []
                    for index in range(4096):
                        value = filelist[index]
                        if value is None:
                            break
                        collected.append(value.decode("utf-8", "replace"))
                    paths = tuple(collected)
                with self._dialog_lock:
                    pending = self._dialog_callbacks.pop(token, None)
                    if pending is not None:
                        self._dialog_results.append((pending[0], paths, int(selected_filter)))

            c_callback = _SDLDialogCallback(completed)
            self._dialog_callbacks[token] = (callback, c_callback, filter_array, encoded_filters)
        try:
            if folder:
                fn = self._bind(
                    function_name, None,
                    [_SDLDialogCallback, ctypes.c_void_p, ctypes.c_void_p,
                     ctypes.c_char_p, ctypes.c_bool],
                )
                fn(c_callback, None, self._window, location, bool(allow_many))
            else:
                fn = self._bind(
                    function_name, None,
                    [_SDLDialogCallback, ctypes.c_void_p, ctypes.c_void_p,
                     ctypes.POINTER(_SDLDialogFileFilter), ctypes.c_int,
                     ctypes.c_char_p] + ([ctypes.c_bool] if function_name.endswith("OpenFileDialog") else []),
                )
                fn(c_callback, None, self._window,
                   ctypes.cast(filter_array, ctypes.POINTER(_SDLDialogFileFilter)) if filter_array else None,
                   len(encoded_filters), location,
                   *([bool(allow_many)] if function_name.endswith("OpenFileDialog") else []))
        except Exception:
            with self._dialog_lock:
                self._dialog_callbacks.pop(token, None)
            raise

    def show_open_file_dialog(self, callback: Callable, *, filters=(),
                              default_location: str | None = None,
                              allow_many: bool = False) -> None:
        """Open an OS-native file dialog; callback receives (paths, filter_index)."""
        self._start_file_dialog(
            "SDL_ShowOpenFileDialog", callback, filters,
            default_location=default_location, allow_many=allow_many,
        )

    def show_save_file_dialog(self, callback: Callable, *, filters=(),
                              default_location: str | None = None) -> None:
        """Open an OS-native save dialog; callback receives (paths, filter_index)."""
        self._start_file_dialog(
            "SDL_ShowSaveFileDialog", callback, filters,
            default_location=default_location,
        )

    def show_open_folder_dialog(self, callback: Callable, *,
                                default_location: str | None = None,
                                allow_many: bool = False) -> None:
        """Open an OS-native folder dialog; callback receives (paths, -1)."""
        self._start_file_dialog(
            "SDL_ShowOpenFolderDialog", callback,
            default_location=default_location, allow_many=allow_many, folder=True,
        )

    def process_file_dialog_results(self) -> int:
        """Deliver completed asynchronous file dialogs on the SDL window thread."""
        self._assert_open()
        results = []
        with self._dialog_lock:
            while self._dialog_results:
                results.append(self._dialog_results.popleft())
        for callback, paths, filter_index in results:
            callback(paths, filter_index)
        return len(results)

    @property
    def coordinate_scale(self) -> float:
        """Scale native window coordinates into device-independent UI units."""
        return self._coordinate_scale

    def get_sizes(self) -> tuple[tuple[int, int], tuple[int, int]]:
        """Return UI logical dimensions and backing pixel dimensions."""
        self._assert_open()
        native_sizes = None
        owner = self._native_window_handle
        get_native_sizes = getattr(owner, "get_sizes", None) if owner is not None else None
        if callable(get_native_sizes):
            try:
                native_sizes = get_native_sizes()
            except RuntimeError as exc:
                raise SDL3Error(str(exc)) from exc

        if native_sizes is not None:
            logical_width, logical_height, pixel_width, pixel_height, density, scale = (
                native_sizes
            )
            window_size = (int(logical_width), int(logical_height))
            pixel_size = (int(pixel_width), int(pixel_height))
            pixel_density = None if density is None else float(density)
            display_scale = None if scale is None else float(scale)
        else:
            logical_w = ctypes.c_int()
            logical_h = ctypes.c_int()
            self._bind(
                "SDL_GetWindowSize", ctypes.c_bool,
                [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int)],
            )(self._window, ctypes.byref(logical_w), ctypes.byref(logical_h))
            window_size = (int(logical_w.value), int(logical_h.value))

            pixel_w = ctypes.c_int(window_size[0])
            pixel_h = ctypes.c_int(window_size[1])
            try:
                get_pixel_size = self._bind(
                    "SDL_GetWindowSizeInPixels", ctypes.c_bool,
                    [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int)],
                )
                result = get_pixel_size(
                    self._window, ctypes.byref(pixel_w), ctypes.byref(pixel_h)
                )
                if result is False:
                    pixel_w.value, pixel_h.value = window_size
            except AttributeError:
                pixel_w.value, pixel_h.value = window_size
            pixel_size = (int(pixel_w.value), int(pixel_h.value))

            try:
                get_pixel_density = self._bind(
                    "SDL_GetWindowPixelDensity", ctypes.c_float, [ctypes.c_void_p]
                )
                pixel_density = float(get_pixel_density(self._window))
            except AttributeError:
                pixel_density = None
            try:
                get_display_scale = self._bind(
                    "SDL_GetWindowDisplayScale", ctypes.c_float, [ctypes.c_void_p]
                )
                display_scale = float(get_display_scale(self._window))
            except AttributeError:
                display_scale = None

        if min(*window_size, *pixel_size) <= 0:
            raise SDL3Error("SDL returned an invalid window or pixel size.")

        if pixel_density is None:
            pixel_density = pixel_size[0] / window_size[0]
        if display_scale is None:
            display_scale = pixel_density
        if not isfinite(pixel_density) or pixel_density <= 0:
            pixel_density = pixel_size[0] / window_size[0]
        if not isfinite(display_scale) or display_scale <= 0:
            display_scale = pixel_density
        coordinate_scale = display_scale / pixel_density
        if not isfinite(coordinate_scale) or coordinate_scale <= 0:
            coordinate_scale = 1.0

        self._pixel_density = pixel_density
        self._display_scale = display_scale
        self._coordinate_scale = coordinate_scale
        ui_size = (
            max(1, round(window_size[0] / coordinate_scale)),
            max(1, round(window_size[1] / coordinate_scale)),
        )
        self.width, self.height = ui_size
        return ui_size, pixel_size

    def get_display_metrics(self) -> DisplayMetrics:
        """Return the active monitor's current resolution and refresh rate."""
        self._assert_open()
        get_display = self._bind(
            "SDL_GetDisplayForWindow", ctypes.c_uint32, [ctypes.c_void_p]
        )
        display_id = int(get_display(self._window))
        if display_id == 0:
            raise SDL3Error(f"SDL_GetDisplayForWindow failed: {self._error()}")
        get_mode = self._bind(
            "SDL_GetCurrentDisplayMode", ctypes.POINTER(_SDLDisplayMode),
            [ctypes.c_uint32],
        )
        mode = get_mode(display_id)
        if not mode:
            raise SDL3Error(f"SDL_GetCurrentDisplayMode failed: {self._error()}")
        value = mode.contents
        metrics = DisplayMetrics(
            display_id=display_id,
            width=int(value.w),
            height=int(value.h),
            pixel_density=float(value.pixel_density),
            refresh_rate=float(value.refresh_rate),
            refresh_rate_numerator=int(value.refresh_rate_numerator),
            refresh_rate_denominator=int(value.refresh_rate_denominator),
        )
        if (metrics.width <= 0 or metrics.height <= 0
                or not isfinite(metrics.refresh_rate) or metrics.refresh_rate < 0
                or not isfinite(metrics.pixel_density) or metrics.pixel_density <= 0):
            raise SDL3Error("SDL returned invalid active display metrics.")
        self.display_metrics = metrics
        return metrics

    def get_safe_area(self, *, width: float | None = None, height: float | None = None):
        """Return the usable SDL window rectangle in Yuktara layout units."""
        from layout import Rect
        area = _SDLRect()
        try:
            query = self._bind("SDL_GetWindowSafeArea", ctypes.c_bool,
                               [ctypes.c_void_p, ctypes.POINTER(_SDLRect)])
        except AttributeError:
            return None
        if not query(self._window, ctypes.byref(area)) or area.w <= 0 or area.h <= 0:
            return None
        scale = self.coordinate_scale
        left, top = max(0, area.x / scale), max(0, area.y / scale)
        right = min(self.width if width is None else width, (area.x + area.w) / scale)
        bottom = min(
            self.height if height is None else height,
            (area.y + area.h) / scale,
        )
        if right <= left or bottom <= top:
            return None
        return Rect(left, top, right - left, bottom - top)

    def sync_runtime_size(self, runtime) -> None:
        """Synchronize logical layout, backing pixels and active display metrics."""
        logical, pixels = self.get_sizes()
        safe = self.get_safe_area()
        changed = getattr(runtime, "safe_area", None) != safe
        runtime.safe_area = safe
        runtime.resize(
            *logical, pixel_width=pixels[0], pixel_height=pixels[1]
        )
        if changed and getattr(runtime, "root", None) is not None:
            runtime.render()
        try:
            self.get_display_metrics()
        except (AttributeError, SDL3Error):
            self.display_metrics = None

    @staticmethod
    def _aspect_fit_rect(
            frame_width: int, frame_height: int, output_width: int, output_height: int
    ) -> tuple[float, float, float, float]:
        """Return a centered destination rectangle without distorting a frame."""
        if min(frame_width, frame_height, output_width, output_height) <= 0:
            raise ValueError("frame and output dimensions must be positive")
        scale = min(output_width / frame_width, output_height / frame_height)
        width = frame_width * scale
        height = frame_height * scale
        return (
            (output_width - width) / 2,
            (output_height - height) / 2,
            width,
            height,
        )

    def present(
        self,
        frame: PixelFrame | None,
        *,
        dirty_rects: list[tuple[int, int, int, int]] | tuple[tuple[int, int, int, int], ...] | None = None,
    ) -> None:
        self._assert_open()
        if self.gpu_backend == "opengl":
            if frame is not None:
                raise SDL3Error("OpenGL presentation accepts no CPU pixel frame.")
            swap = self._bind("SDL_GL_SwapWindow", None, [ctypes.c_void_p])
            swap(self._window)
            return
        if not isinstance(frame, PixelFrame):
            raise TypeError("CPU presentation requires a PixelFrame.")
        if not self._native_presenter_attempted:
            native_presenter = self._create_native_presenter()
            self._native_presenter = native_presenter
            self._native_presenter_attempted = True
        if self._native_presenter is not None:
            try:
                present_damage = getattr(self._native_presenter, "present_damage", None)
                if dirty_rects and callable(present_damage):
                    present_damage(
                        frame.width,
                        frame.height,
                        frame.pixels,
                        int(frame.row_bytes),
                        list(dirty_rects),
                        self.letterbox_color,
                        self.preserve_aspect,
                    )
                else:
                    self._native_presenter.present(
                        frame.width,
                        frame.height,
                        frame.pixels,
                        int(frame.row_bytes),
                        self.letterbox_color,
                        self.preserve_aspect,
                    )
            except RuntimeError as exc:
                raise SDL3Error(str(exc)) from exc
            self._texture_size = self._native_presenter.texture_size
            return
        self._ensure_texture(frame.width, frame.height)
        update = self._bind(
            "SDL_UpdateTexture",
            ctypes.c_bool,
            [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int],
        )
        if not update(
                self._texture, None, frame.pixels, int(frame.row_bytes)
        ):
            raise SDL3Error(f"SDL_UpdateTexture failed: {self._error()}")

        set_color = self._bind(
            "SDL_SetRenderDrawColor",
            ctypes.c_bool,
            [ctypes.c_void_p, ctypes.c_uint8, ctypes.c_uint8, ctypes.c_uint8, ctypes.c_uint8],
        )
        clear = self._bind("SDL_RenderClear", ctypes.c_bool, [ctypes.c_void_p])
        render_texture = self._bind(
            "SDL_RenderTexture",
            ctypes.c_bool,
            [ctypes.c_void_p, ctypes.c_void_p,
             ctypes.POINTER(_SDLFRect), ctypes.POINTER(_SDLFRect)],
        )
        present = self._bind("SDL_RenderPresent", None, [ctypes.c_void_p])
        if not set_color(self._renderer, *self.letterbox_color):
            raise SDL3Error(f"SDL_SetRenderDrawColor failed: {self._error()}")
        if not clear(self._renderer):
            raise SDL3Error(f"SDL_RenderClear failed: {self._error()}")

        destination = None
        if self.preserve_aspect:
            output_width = ctypes.c_int()
            output_height = ctypes.c_int()
            get_output_size = self._bind(
                "SDL_GetRenderOutputSize", ctypes.c_bool,
                [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int)],
            )
            if not get_output_size(
                    self._renderer, ctypes.byref(output_width), ctypes.byref(output_height)
            ):
                raise SDL3Error(f"SDL_GetRenderOutputSize failed: {self._error()}")
            x, y, width, height = self._aspect_fit_rect(
                frame.width, frame.height, output_width.value, output_height.value
            )
            destination_rect = _SDLFRect(x, y, width, height)
            destination = ctypes.byref(destination_rect)

        if not render_texture(self._renderer, self._texture, None, destination):
            raise SDL3Error(f"SDL_RenderTexture failed: {self._error()}")
        present(self._renderer)

    def poll_events(self) -> list[SDLEvent]:
        from .sdl3_events import (
            SDL_EVENT_TEXT_EDITING,
            SDL_EVENT_TEXT_INPUT,
            _NativeSDL3EventPump,
            _TextEditing,
            _TextInput,
        )

        self._assert_open()
        poll = self._bind(
            "SDL_PollEvent", ctypes.c_bool, [ctypes.c_void_p]
        )
        if self._native_event_pump is None and _NativeSDL3EventPump is not None:
            try:
                function_pointer = ctypes.cast(poll, ctypes.c_void_p).value
            except (ctypes.ArgumentError, TypeError):
                function_pointer = None
            if function_pointer:
                delay_precise_pointer = None
                try:
                    delay_precise = self._bind(
                        "SDL_DelayPrecise", None, [ctypes.c_uint64]
                    )
                    delay_precise_pointer = ctypes.cast(
                        delay_precise, ctypes.c_void_p
                    ).value
                except (AttributeError, ctypes.ArgumentError, TypeError, ValueError):
                    pass
                self._native_event_pump = _NativeSDL3EventPump(
                    function_pointer,
                    delay_precise_pointer=delay_precise_pointer,
                )
                self._native_wait_event_timeout_pointer = None
                self._native_wait_event_timeout_resolved = False
        events: list[SDLEvent] = []
        if self._native_event_pump is not None:
            for raw_bytes, text_bytes in self._native_event_pump.poll():
                raw = bytes(raw_bytes)
                event_type = int.from_bytes(
                    raw[:4], byteorder=sys.byteorder, signed=False
                )
                event_buffer = ctypes.create_string_buffer(raw, len(raw))
                text_buffer = None
                if text_bytes is not None:
                    text_buffer = ctypes.create_string_buffer(bytes(text_bytes))
                    structure = (
                        _TextInput
                        if event_type == SDL_EVENT_TEXT_INPUT
                        else _TextEditing
                    )
                    text_event = structure.from_buffer(event_buffer)
                    text_event.text = ctypes.addressof(text_buffer)
                    raw = bytes(event_buffer.raw)
                events.append(
                    SDLEvent(
                        raw_type=event_type,
                        quit_requested=(event_type == SDL_EVENT_QUIT),
                        raw=raw,
                        _text_buffer=text_buffer,
                    )
                )
        else:
            event_buffer = ctypes.create_string_buffer(128)
            while poll(ctypes.cast(event_buffer, ctypes.c_void_p)):
                raw = bytes(event_buffer.raw)
                event_type = int.from_bytes(
                    raw[:4], byteorder=sys.byteorder, signed=False
                )
                text_buffer = None
                if event_type in (SDL_EVENT_TEXT_INPUT, SDL_EVENT_TEXT_EDITING):
                    structure = (
                        _TextInput
                        if event_type == SDL_EVENT_TEXT_INPUT
                        else _TextEditing
                    )
                    text_event = structure.from_buffer(event_buffer)
                    if text_event.text:
                        text_buffer = ctypes.create_string_buffer(
                            ctypes.string_at(text_event.text)
                        )
                        text_event.text = ctypes.addressof(text_buffer)
                        raw = bytes(event_buffer.raw)
                events.append(
                    SDLEvent(
                        raw_type=event_type,
                        quit_requested=(event_type == SDL_EVENT_QUIT),
                        raw=raw,
                        _text_buffer=text_buffer,
                    )
                )
        self.process_file_dialog_results()
        return events

    def wait_event_timeout(self, timeout_ms: int) -> bool:
        wait = self._bind(
            "SDL_WaitEventTimeout",
            ctypes.c_bool,
            [ctypes.c_void_p, ctypes.c_int32],
        )
        if self._native_event_pump is not None:
            if not self._native_wait_event_timeout_resolved:
                try:
                    pointer = ctypes.cast(wait, ctypes.c_void_p).value
                except (ctypes.ArgumentError, TypeError):
                    pointer = None
                if pointer:
                    set_wait = getattr(
                        self._native_event_pump, "set_wait_event_timeout", None
                    )
                    if callable(set_wait):
                        set_wait(pointer)
                        self._native_wait_event_timeout_pointer = pointer
                self._native_wait_event_timeout_resolved = True
            if self._native_wait_event_timeout_pointer is not None:
                return self._native_event_pump.wait(timeout_ms)
        return bool(wait(None, timeout_ms))

    def poll_input_events(self):
        """Poll SDL events and normalize pointer/window coordinates to UI units."""
        from integrations.events import EventType
        from .sdl3_events import SDL3EventDecoder

        if self._event_decoder is None:
            self._event_decoder = SDL3EventDecoder()
        decoder = self._event_decoder
        decoded = []
        for raw_event in self.poll_events():
            event = decoder.decode(raw_event.raw)
            if event.type in {
                EventType.WINDOW_PIXEL_SIZE_CHANGED,
                EventType.WINDOW_DISPLAY_CHANGED,
                EventType.WINDOW_DISPLAY_SCALE_CHANGED,
            }:
                self.get_sizes()
                try:
                    self.get_display_metrics()
                except (AttributeError, SDL3Error):
                    pass
            coordinate_scale = self._coordinate_scale
            if event.type == EventType.WINDOW_RESIZED and event.window is not None:
                event = replace(
                    event,
                    window=replace(
                        event.window,
                        width=max(1, round(event.window.width / coordinate_scale)),
                        height=max(1, round(event.window.height / coordinate_scale)),
                        scale=self._display_scale,
                    ),
                )
            elif event.pointer is not None:
                # NativeRuntime owns the single normalized-touch to logical conversion.
                if event.pointer.source != "touch":
                    event = replace(
                        event,
                        pointer=replace(
                            event.pointer,
                            x=event.pointer.x / coordinate_scale,
                            y=event.pointer.y / coordinate_scale,
                            delta_x=event.pointer.delta_x / coordinate_scale,
                            delta_y=event.pointer.delta_y / coordinate_scale,
                        ),
                    )
            decoded.append(event)
        return decoded

    def _idle_if_unsynchronized(self, *, force: bool = False) -> None:
        """Yield while idle, or briefly pace frames when VSync is unavailable."""
        if force:
            self._bind("SDL_Delay", None, [ctypes.c_uint32])(8)
        elif self.actual_vsync in (None, SDL_RENDERER_VSYNC_DISABLED):
            self._bind("SDL_Delay", None, [ctypes.c_uint32])(1)

    def _pace_frame(self, frame_started: float) -> None:
        """Cap unsynchronized rendering to the active display's refresh rate."""
        if self._lib is None:
            return
        if self.actual_vsync not in (None, SDL_RENDERER_VSYNC_DISABLED):
            return
        refresh_rate = (
            self.display_metrics.refresh_rate if self.display_metrics is not None else 0.0
        )
        if not isfinite(refresh_rate) or not 30.0 <= refresh_rate <= 240.0:
            refresh_rate = 60.0
        remaining = (1.0 / refresh_rate) - (perf_counter() - frame_started)
        if remaining > 0.0:
            delay_ns = max(1, int(remaining * 1_000_000_000))
            delay_precise = getattr(self._native_event_pump, "delay_precise", None)
            if callable(delay_precise) and delay_precise(delay_ns):
                return
            try:
                self._bind("SDL_DelayPrecise", None, [ctypes.c_uint64])(delay_ns)
                return
            except AttributeError:
                pass
            delay_ms = max(1, int(remaining * 1000.0 + 0.5))
            self._bind("SDL_Delay", None, [ctypes.c_uint32])(delay_ms)

    def run(self, draw_frame: Callable[[], PixelFrame], *, on_event=None) -> None:
        """Run a raw SDL loop, presenting initially and after input events."""
        self.open()
        running = True
        needs_draw = True
        try:
            while running:
                events = self.poll_events()
                for event in events:
                    if on_event is not None:
                        on_event(event)
                    if event.quit_requested:
                        running = False
                if running and (needs_draw or events):
                    self.present(draw_frame())
                    needs_draw = False
                if running and not events:
                    self.wait_event_timeout(1000)
        finally:
            self.close()

    def run_runtime(self, runtime, frame_provider: Callable, *,
                    on_event: Callable | None = None,
                    on_lifecycle: Callable[[str], None] | None = None,
                    max_frames: int | None = None) -> None:
        """Drive a :class:`NativeRuntime` from the SDL3 window lifecycle."""
        if not callable(frame_provider):
            raise TypeError("frame_provider must be callable")
        if on_lifecycle is not None and not callable(on_lifecycle):
            raise TypeError("on_lifecycle must be callable or None")
        if max_frames is not None and max_frames < 1:
            raise ValueError("max_frames must be positive")
        self.open()
        runtime_started = False
        lifecycle_resumed = False
        text_input_started = False
        last_text_input_area = None
        frame_count = 0
        last_presented_render_count: int | None = None
        previous = perf_counter()
        windows_hook_error: list[Exception] = []
        resize_event_watch = None
        previous_schedule_frame = None
        schedule_frame_installed = False
        try:
            if self.gpu_backend == "opengl":
                enable_gpu = getattr(runtime.renderer, "enable_gpu", None)
                if not callable(enable_gpu):
                    raise SDL3Error(
                        "The renderer does not support SDL3 OpenGL integration."
                    )
                enable_gpu(self)
            self.sync_runtime_size(runtime)
            runtime.start()
            runtime_started = True
            transition = _WindowTransition(
                runtime.root, origin=self.window_animation_origin
            )
            transition.start_opening(runtime.animation_clock)
            runtime.render()
            if (
                hasattr(runtime, "schedule_frame")
                and callable(getattr(runtime, "_mark_pending_render", None))
            ):
                previous_schedule_frame = runtime.schedule_frame

                def schedule_frame(*, layout=True):
                    runtime._mark_pending_render(requires_layout=layout)
                    if previous_schedule_frame is not None:
                        previous_schedule_frame(layout=layout)

                runtime.schedule_frame = schedule_frame
                schedule_frame_installed = True
            if on_lifecycle is not None:
                on_lifecycle("start")
                on_lifecycle("resume")
                lifecycle_resumed = True

            def present_resized_window(
                logical_width, logical_height, pixel_width, pixel_height
            ):
                nonlocal frame_count, last_presented_render_count
                nonlocal previous
                if (
                    runtime.width == logical_width
                    and runtime.height == logical_height
                    and getattr(runtime, "pixel_width", pixel_width) == pixel_width
                    and getattr(runtime, "pixel_height", pixel_height) == pixel_height
                ):
                    return
                now = perf_counter()
                batch_events = getattr(runtime, "batch_events", None)
                batch_context = (
                    batch_events() if callable(batch_events) else nullcontext()
                )
                with batch_context:
                    runtime.process_pending()
                    runtime.advance_time(max(0.0, (now - previous) * 1000.0))
                    previous = now
                    safe_area = self.get_safe_area(
                        width=logical_width,
                        height=logical_height,
                    )
                    self.width = logical_width
                    self.height = logical_height
                    runtime.safe_area = safe_area
                    runtime.resize(
                        logical_width,
                        logical_height,
                        pixel_width=pixel_width,
                        pixel_height=pixel_height,
                    )
                if schedule_frame_installed:
                    runtime.render(immediate=True)
                else:
                    runtime.render()

                frame = frame_provider(runtime)
                if self.gpu_backend == "opengl":
                    if frame is not None:
                        raise TypeError("OpenGL frame_provider must return None.")
                    flush_gpu = getattr(runtime.renderer, "flush_gpu", None)
                    if not callable(flush_gpu):
                        raise SDL3Error(
                            "The OpenGL renderer cannot submit its frame."
                        )
                    flush_gpu()
                elif not isinstance(frame, PixelFrame):
                    raise TypeError("frame_provider must return a PixelFrame")
                self.present(frame)
                previous = perf_counter()
                frame_count += 1
                last_presented_render_count = getattr(
                    runtime, "frame_count", None
                )

            if (
                sys.platform == "win32"
                and self.resizable
                and max_frames is None
                and self._lib is not None
            ):
                window_handle = self._get_windows_handle()
                if not window_handle:
                    raise SDL3Error("SDL did not provide the native Windows window handle.")

                def redraw_during_windows_resize(_userdata, message):
                    if windows_hook_error or not message:
                        return True
                    native_message = message.contents
                    if (
                        int(native_message.hwnd or 0) != int(window_handle)
                        or native_message.message != 0x0005  # WM_SIZE
                    ):
                        return True
                    packed_size = int(native_message.lParam) & 0xFFFFFFFF
                    pixel_width = packed_size & 0xFFFF
                    pixel_height = (packed_size >> 16) & 0xFFFF
                    if pixel_width <= 0 or pixel_height <= 0:
                        return True
                    try:
                        scale = self._coordinate_scale
                        logical_width = max(1, round(pixel_width / scale))
                        logical_height = max(1, round(pixel_height / scale))
                        present_resized_window(
                            logical_width,
                            logical_height,
                            pixel_width,
                            pixel_height,
                        )
                    except Exception as exc:
                        windows_hook_error.append(exc)
                    return True

                self._set_windows_message_hook(
                    _SDLWindowsMessageHook(redraw_during_windows_resize)
                )
            if self.resizable and max_frames is None and self._lib is not None:
                try:
                    from . import sdl3_events

                    get_window_id = self._bind(
                        "SDL_GetWindowID", ctypes.c_uint32, [ctypes.c_void_p]
                    )
                    window_id = int(get_window_id(self._window))
                    resize_event_types = {
                        sdl3_events.SDL_EVENT_WINDOW_RESIZED,
                        sdl3_events.SDL_EVENT_WINDOW_PIXEL_SIZE_CHANGED,
                    }

                    def redraw_during_sdl_resize(_userdata, event_pointer):
                        if (
                            windows_hook_error
                            or not event_pointer
                            or threading.get_ident()
                            != getattr(runtime, "_owner_thread_id", None)
                        ):
                            return True
                        try:
                            event_bytes = ctypes.string_at(
                                event_pointer, sdl3_events.SDL_EVENT_SIZE
                            )
                            event_type = int.from_bytes(
                                event_bytes[:4], sys.byteorder
                            )
                            if event_type not in resize_event_types:
                                return True
                            event = sdl3_events._Window.from_buffer_copy(event_bytes)
                            if event.windowID != window_id:
                                return True
                            logical_size, pixel_size = self.get_sizes()
                            present_resized_window(
                                *logical_size,
                                *pixel_size,
                            )
                        except Exception as exc:
                            windows_hook_error.append(exc)
                        return True

                    resize_event_watch = _SDLEventFilter(
                        redraw_during_sdl_resize
                    )
                    add_event_watch = self._bind(
                        "SDL_AddEventWatch",
                        ctypes.c_bool,
                        [_SDLEventFilter, ctypes.c_void_p],
                    )
                    if not add_event_watch(resize_event_watch, None):
                        resize_event_watch = None
                except AttributeError:
                    resize_event_watch = None
            running = True
            closing = False
            window_minimized = False
            close_finished = [False]

            def finish_closing():
                close_finished[0] = True

            while running and not runtime.quit_requested:
                frame_started = perf_counter()
                events = self.poll_input_events()
                if windows_hook_error:
                    raise windows_hook_error[0]
                from integrations.events import EventType
                metrics_dirty = False
                display_changed = False
                window_state_changed = False
                metrics_events = {
                    EventType.WINDOW_RESIZED,
                    EventType.WINDOW_PIXEL_SIZE_CHANGED,
                    EventType.WINDOW_DISPLAY_CHANGED,
                    EventType.WINDOW_DISPLAY_SCALE_CHANGED,
                    EventType.WINDOW_SAFE_AREA_CHANGED,
                }
                batch_events = getattr(runtime, "batch_events", None)
                batch_context = batch_events() if callable(batch_events) else nullcontext()
                with batch_context:
                    for event in events:
                        if on_lifecycle is not None:
                            if event.type == EventType.WINDOW_FOCUS_LOST and lifecycle_resumed:
                                on_lifecycle("pause")
                                lifecycle_resumed = False
                            elif event.type == EventType.WINDOW_FOCUS_GAINED and not lifecycle_resumed:
                                on_lifecycle("resume")
                                lifecycle_resumed = True
                        if on_event is not None:
                            on_event(event)
                        if closing:
                            continue
                        if event.type == EventType.WINDOW_MINIMIZED:
                            window_minimized = True
                            continue
                        if event.type in {
                            EventType.WINDOW_MAXIMIZED,
                            EventType.WINDOW_RESTORED,
                        }:
                            window_minimized = False
                            window_state_changed = True
                            metrics_dirty = True
                            previous = perf_counter()
                            continue
                        if event.type in {
                            EventType.QUIT,
                            EventType.WINDOW_CLOSE_REQUESTED,
                        }:
                            closing = True
                            transition.animate_to(
                                0.0,
                                runtime.animation_clock,
                                on_finish=finish_closing,
                            )
                            continue
                        if event.type == EventType.WINDOW_EXPOSED:
                            if not window_minimized:
                                runtime.render()
                            continue
                        if event.type in metrics_events:
                            metrics_dirty = True
                            display_changed = display_changed or event.type in {
                                EventType.WINDOW_DISPLAY_CHANGED,
                                EventType.WINDOW_DISPLAY_SCALE_CHANGED,
                            }
                            continue
                        backend = getattr(runtime, "backend", None)
                        handled = (backend.dispatch_event(runtime, event) if backend
                                   else runtime.handle_event(event))
                        if not handled:
                            running = False
                            break
                    if running and metrics_dirty:
                        self.sync_runtime_size(runtime)
                    if running and window_state_changed and not window_minimized:
                        runtime.render()
                    if running and display_changed:
                        self._apply_vsync()
                    runtime.process_pending()
                    self._set_mouse_cursor(getattr(getattr(runtime, "dispatcher", None), "mouse_cursor", "default"))
                    focused = getattr(getattr(runtime, "dispatcher", None), "focused", None)
                    editing = (focused is not None and focused.accessibility_role == "textbox"
                               and not focused.accessibility_read_only and not focused.accessibility_disabled
                               and getattr(runtime, "window_focused", True))
                    if editing and not text_input_started:
                        self.start_text_input()
                        text_input_started = True
                    elif not editing and text_input_started:
                        self.stop_text_input()
                        text_input_started = False
                    if editing:
                        bounds = focused.bounds
                        text_layout = focused.text_layout
                        cursor_x = 0.0
                        if text_layout is not None:
                            caret_x, _caret_y, _line = text_layout.caret_position(
                                focused.text_cursor or 0
                            )
                            cursor_x = focused.content_bounds.x - bounds.x + caret_x
                        area = (
                            round(bounds.x), round(bounds.y),
                            max(1, round(bounds.width)), max(1, round(bounds.height)),
                            max(0, round(cursor_x)),
                        )
                        if area != last_text_input_area:
                            self.set_text_input_area(*area)
                            last_text_input_area = area
                    elif last_text_input_area is not None:
                        last_text_input_area = None
                    now = perf_counter()
                    if not window_minimized or closing:
                        runtime.advance_time(max(0.0, (now - previous) * 1000.0))
                        if getattr(runtime, "_pending_render", False):
                            runtime.process_pending()
                    previous = now
                runtime.process_pending()
                if close_finished[0]:
                    running = False
                if not running or runtime.quit_requested:
                    break
                if window_minimized:
                    last_presented_render_count = getattr(runtime, "frame_count", None)
                    if not events:
                        self.wait_event_timeout(16)
                    continue
                render_count = getattr(runtime, "frame_count", None)
                # A bounded run is also used by headless smoke tests. Force
                # presentation on each loop iteration so a static scene cannot
                # become idle before max_frames is reached.
                frame_dirty = (
                    max_frames is not None
                    or last_presented_render_count is None
                    or render_count is None
                    or render_count != last_presented_render_count
                )
                if not frame_dirty:
                    if not events:
                        # A null event pointer waits without consuming the next event.
                        # Bound the wait so cross-thread updates and timers still run.
                        self.wait_event_timeout(16)
                    continue
                frame = frame_provider(runtime)
                if self.gpu_backend == "opengl":
                    if frame is not None:
                        raise TypeError("OpenGL frame_provider must return None.")
                    flush_gpu = getattr(runtime.renderer, "flush_gpu", None)
                    if not callable(flush_gpu):
                        raise SDL3Error("The OpenGL renderer cannot submit its frame.")
                    flush_gpu()
                elif not isinstance(frame, PixelFrame):
                    raise TypeError("frame_provider must return a PixelFrame")
                self.present(frame)
                frame_count += 1
                last_presented_render_count = render_count
                self._pace_frame(frame_started)
                if max_frames is not None and frame_count >= max_frames:
                    break
        finally:
            try:
                if lifecycle_resumed and on_lifecycle is not None:
                    on_lifecycle("pause")
            finally:
                try:
                    if self._windows_message_hook is not None:
                        self._set_windows_message_hook(None)
                finally:
                    try:
                        if resize_event_watch is not None:
                            try:
                                remove_event_watch = self._bind(
                                    "SDL_RemoveEventWatch",
                                    None,
                                    [_SDLEventFilter, ctypes.c_void_p],
                                )
                                remove_event_watch(resize_event_watch, None)
                            except Exception:
                                pass
                        try:
                            if text_input_started and not self._closed:
                                self.stop_text_input()
                        finally:
                            if runtime_started:
                                try:
                                    runtime.stop()
                                finally:
                                    if schedule_frame_installed:
                                        runtime.schedule_frame = previous_schedule_frame
                                    if on_lifecycle is not None:
                                        on_lifecycle("stop")
                    finally:
                        try:
                            if self.gpu_backend == "opengl":
                                release_gpu = getattr(runtime.renderer, "release_gpu", None)
                                if callable(release_gpu):
                                    release_gpu()
                        finally:
                            self.close()

    def configure_native_title_bar(
        self,
        *,
        mode: TitleBar | str | None = None,
        dark: bool | None = None,
    ) -> str:
        """Return the accepted title-bar mode after platform fallback."""
        self._require_open_thread()
        if mode is not None:
            if mode not in TITLE_BAR_MODES:
                raise ValueError("unsupported title-bar mode")
            self.title_bar_mode = mode
        if dark is not None:
            self.title_bar_dark = dark
        self._apply_title_bar()
        return self.applied_title_bar_mode

    def start_window_drag(self) -> None:
        """Start a native window drag from a custom title-bar node."""
        self._require_open_thread()
        if sys.platform == "win32":
            window_handle = self._get_windows_handle()
            if not window_handle:
                raise SDL3Error("SDL did not provide the native Windows window handle.")
            user32 = ctypes.windll.user32
            if hasattr(user32, "ReleaseCapture"):
                user32.ReleaseCapture()
            send_message = getattr(user32, "SendMessageW", None)
            if send_message is not None:
                send_message(int(window_handle), 0x00A1, 2, 0)
            return
        try:
            started = self._bind(
                "SDL_StartWindowDrag", ctypes.c_bool, [ctypes.c_void_p]
            )(self._window)
        except AttributeError:
            raise SDL3Error("This SDL3 build does not support native window dragging.")
        if not started:
            raise SDL3Error(f"SDL could not start window drag: {self._error()}")

    def minimize(self) -> None:
        self._require_open_thread()
        if self._call_native_window("minimize"):
            return
        if not self._bind("SDL_MinimizeWindow", ctypes.c_bool, [ctypes.c_void_p])(self._window):
            raise SDL3Error(f"SDL could not minimize the window: {self._error()}")

    def resize(self, width: int, height: int) -> None:
        """Set the native window size in logical pixels."""
        self._require_open_thread()
        if (
            isinstance(width, bool)
            or isinstance(height, bool)
            or not isinstance(width, int)
            or not isinstance(height, int)
        ):
            raise TypeError("window width and height must be integers")
        if width <= 0 or height <= 0:
            raise ValueError("window width and height must be positive")
        if self._call_native_window("resize", width, height):
            return
        set_size = self._bind(
            "SDL_SetWindowSize",
            ctypes.c_bool,
            [ctypes.c_void_p, ctypes.c_int, ctypes.c_int],
        )
        if not set_size(self._window, width, height):
            raise SDL3Error(f"SDL could not resize the window: {self._error()}")

    def system_theme(self) -> str | None:
        self._require_open_thread()
        value = self._bind("SDL_GetSystemTheme", ctypes.c_int, [])()
        return {1: "light", 2: "dark"}.get(value)

    def toggle_fullscreen(self) -> None:
        self._require_open_thread()
        if self._call_native_window("toggle_fullscreen"):
            return
        flags = self._bind("SDL_GetWindowFlags", ctypes.c_uint64, [ctypes.c_void_p])(self._window)
        fullscreen = bool(flags & 0x00000001)  # SDL_WINDOW_FULLSCREEN
        change = self._bind("SDL_SetWindowFullscreen", ctypes.c_bool, [ctypes.c_void_p, ctypes.c_bool])
        if not change(self._window, not fullscreen):
            raise SDL3Error(f"SDL could not switch fullscreen mode: {self._error()}")

    def toggle_maximize(self) -> None:
        self._require_open_thread()
        if self._call_native_window("toggle_maximize"):
            return
        is_maximized = self._bind(
            "SDL_GetWindowFlags", ctypes.c_uint64, [ctypes.c_void_p]
        )(self._window) & 0x00000080
        operation = "SDL_RestoreWindow" if is_maximized else "SDL_MaximizeWindow"
        if not self._bind(operation, ctypes.c_bool, [ctypes.c_void_p])(self._window):
            raise SDL3Error(f"SDL could not toggle window size: {self._error()}")

    def request_close(self) -> None:
        self._require_open_thread()
        if self._call_native_window("request_close"):
            return
        event = (ctypes.c_uint32 * 16)(0x100)
        pushed = self._bind("SDL_PushEvent", ctypes.c_bool, [ctypes.c_void_p])
        if not pushed(ctypes.cast(event, ctypes.c_void_p)):
            raise SDL3Error(f"SDL could not request window close: {self._error()}")

    def _require_open_thread(self) -> None:
        if not self._opened or self._window is None:
            raise SDL3Error("Open the SDL3 window before using it.")
        if self._thread_id is not None and threading.get_ident() != self._thread_id:
            raise SDL3Error("This SDL3 window operation must run on the opening thread.")

    def close(self) -> None:
        if self._closed:
            return
        if self._thread_id is not None and threading.get_ident() != self._thread_id:
            raise SDL3Error("SDL window resources must be closed on the opening thread.")
        native_renderer_owned = self._native_renderer_owned
        if self._native_presenter is not None:
            self._native_presenter.close()
            self._native_presenter = None
            self._texture_size = None
            if native_renderer_owned:
                self._renderer = None
        self._native_presenter_attempted = False
        self._native_event_pump = None
        self._native_wait_event_timeout_pointer = None
        self._native_wait_event_timeout_resolved = False
        with self._dialog_lock:
            self._dialog_callbacks.clear()
            self._dialog_results.clear()
        if self._lib is not None:
            self._set_mouse_cursor("default")
            for cursor in self._system_cursors.values():
                if cursor:
                    self._bind("SDL_DestroyCursor", None, [ctypes.c_void_p])(cursor)
            self._system_cursors.clear()
            if self._texture:
                self._bind("SDL_DestroyTexture", None, [ctypes.c_void_p])(self._texture)
                self._texture = None
                self._texture_size = None
            if self._renderer:
                if not native_renderer_owned:
                    self._bind("SDL_DestroyRenderer", None, [ctypes.c_void_p])(
                        self._renderer
                    )
                self._renderer = None
            if self._gl_context:
                self._bind("SDL_GL_DestroyContext", None, [ctypes.c_void_p])(
                    self._gl_context
                )
                self._gl_context = None
                self._gl_viewport = None
            if self._window:
                self._release_title_bar()
                if self._native_window_handle is None:
                    self._bind("SDL_DestroyWindow", None, [ctypes.c_void_p])(
                        self._window
                    )
                self._window = None
                self._window_hit_test_callback = None
            if self._native_window_handle is not None:
                self._native_window_handle.close()
                self._native_window_handle = None
            if self._sdl_initialized:
                try:
                    self._bind("SDL_Quit", None, [])()
                except AttributeError:
                    pass
                self._sdl_initialized = False
        self._opened = False
        self._closed = True
        self._native_renderer_owned = False

    def __enter__(self):
        return self.open()

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False
