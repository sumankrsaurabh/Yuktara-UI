from types import SimpleNamespace

from compose.runtime import DesktopApp
from integrations.sdl3 import SDL3Window, _fit_window_size


def test_desktop_app_leaves_default_size_to_display():
    app = DesktopApp()

    assert app.width is None
    assert app.height is None


def test_default_window_size_scales_with_available_display():
    assert _fit_window_size(1920, 1080) == (1440, 810)
    assert _fit_window_size(1280, 720) == (1024, 576)
    assert _fit_window_size(640, 480) == (512, 384)


def test_window_resolves_default_size_from_primary_display():
    window = SDL3Window()
    display_mode = SimpleNamespace(
        w=3840,
        h=2160,
        pixel_density=2.0,
    )
    functions = {
        "SDL_GetPrimaryDisplay": lambda: 1,
        "SDL_GetCurrentDisplayMode": lambda _display_id: SimpleNamespace(
            contents=display_mode
        ),
    }
    window._bind = lambda name, *_args: functions[name]

    assert window._resolve_default_size() == (1440, 810)


def test_window_accepts_explicit_dimensions_as_an_override():
    window = SDL3Window(width=1000, height=700)

    assert (window.width, window.height) == (1000, 700)