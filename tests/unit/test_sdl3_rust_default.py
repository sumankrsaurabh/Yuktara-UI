from types import SimpleNamespace

import pytest

from backends import sdl3_skia


def _host():
    return SimpleNamespace(
        title="test",
        width=64,
        height=48,
        resizable=True,
        borderless=False,
        min_width=None,
        min_height=None,
        window_corner_radius=None,
        renderer_backend="cpu",
        icon_path=None,
        title_bar_mode=None,
        title_bar_dark=False,
        theme=SimpleNamespace(background=0xFF000000, rules=None),
        overlays=None,
    )


def test_desktop_sdl_defaults_to_rust_renderer(monkeypatch):
    import backends.rust_renderer as rust_renderer
    import compose.runtime as runtime
    import integrations.sdl3 as sdl3

    monkeypatch.delenv("YUKTARA_UI_RENDERER", raising=False)
    created = []

    class FakeWindow:
        def __init__(self, **kwargs):
            self.gpu_backend = kwargs["gpu_backend"]
            self._display_scale = 1.0

        def open(self):
            pass

        def get_sizes(self):
            return (64, 48), (64, 48)

        def run_runtime(self, *args, **kwargs):
            pass

        def close(self):
            pass

    class FakeRenderer:
        def __init__(self, size, window=None):
            created.append((size, window))

        def create_text_measurer(self):
            return None

    class FakeRuntime:
        def __init__(self, *args, **kwargs):
            self.backend = None

    monkeypatch.setattr(sdl3, "SDL3Window", FakeWindow)
    monkeypatch.setattr(rust_renderer, "RustSkiaRenderer", FakeRenderer)
    monkeypatch.setattr(runtime, "NativeRuntime", FakeRuntime)
    monkeypatch.setattr(runtime, "PlatformServices", lambda **kwargs: None)

    host = _host()
    sdl3_skia.launch(host, lambda: None, 1, None)

    assert len(created) == 1
    assert created[0][1] is None
    assert host.runtime.backend.require_native_renderer is True


def test_desktop_sdl_rejects_python_skia_fallback(monkeypatch):
    monkeypatch.setenv("YUKTARA_UI_RENDERER", "python-skia")

    with pytest.raises(ValueError, match="Python Skia fallback has been removed"):
        sdl3_skia.launch(None, None, None, None)
