from yuktara_ui.native.compose.state import composable, mutable_state_of
from yuktara_ui.native.layout import LayoutNode
from yuktara_ui.native.runtime import NativeRuntime


class RecordingRenderer:
    def __init__(self):
        self.ops = []

    def clear(self, color):
        self.ops.append(("clear", color))

    def draw_rect(self, *args, **kwargs):
        self.ops.append(("rect", args, kwargs))

    def draw_text(self, *args, **kwargs):
        self.ops.append(("text", args, kwargs))


def test_native_runtime_flushes_and_paints_composable_state_changes():
    state = mutable_state_of("before")

    @composable
    def screen():
        return LayoutNode("text", text=state.value)

    renderer = RecordingRenderer()
    runtime = NativeRuntime(screen, renderer, 320, 200)
    runtime.start()
    try:
        state.value = "after"
        runtime.process_pending()

        assert runtime.root.text == "after"
        assert any(op[0] == "text" and op[1][0] == "after" for op in renderer.ops)
    finally:
        runtime.stop()


def test_desktop_app_runs_the_existing_runtime_with_injected_native_boundaries(monkeypatch):
    from yuktara_ui.native.compose.runtime import DesktopApp
    from yuktara_ui.native.platform.sdl3 import PixelFrame
    from yuktara_ui.native.platform import sdl3, skia_bridge
    from yuktara_ui.native.rendering import renderer as renderer_module

    class FakeWindow:
        def __init__(self, **_kwargs):
            self.runtime = None
            self.frame = None
            self.root = None
            self.letterbox_color = None

        def run_runtime(self, runtime, frame_provider, **_kwargs):
            self.runtime = runtime
            runtime.start()
            try:
                self.root = runtime.root
                self.frame = frame_provider(runtime)
            finally:
                runtime.stop()

    class FakeRenderer:
        def __init__(self, size):
            self.size = size
            self.ops = []

        def clear(self, color):
            self.ops.append(("clear", color))

        def draw_rect(self, *args, **kwargs):
            self.ops.append(("rect", args, kwargs))

        def draw_text(self, *args, **kwargs):
            self.ops.append(("text", args, kwargs))

        def _module(self):
            return None

    window = FakeWindow()
    monkeypatch.setattr(sdl3, "SDL3Window", lambda **_kwargs: window)
    monkeypatch.setattr(renderer_module, "SkiaRenderer", FakeRenderer)
    monkeypatch.setattr(
        skia_bridge,
        "renderer_frame",
        lambda *_args, **_kwargs: PixelFrame(1, 1, bytes(4)),
    )

    app = DesktopApp(title="Test Workspace", width=320, height=200)
    app.run(lambda: LayoutNode.box(width=100, height=50, background="#336699"))

    assert window.runtime is app.runtime
    assert window.root is not None
    assert isinstance(window.frame, PixelFrame)
    assert window.letterbox_color == (245, 247, 250, 255)


def test_desktop_app_validates_renderer_backend():
    from yuktara_ui.native.compose.runtime import DesktopApp

    assert DesktopApp().renderer_backend == "cpu"
    assert DesktopApp(renderer_backend="opengl").renderer_backend == "opengl"
    try:
        DesktopApp(renderer_backend="vulkan")
    except ValueError as exc:
        assert "renderer_backend" in str(exc)
    else:
        raise AssertionError("Unsupported renderer backends must be rejected.")