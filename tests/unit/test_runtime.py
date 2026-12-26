import asyncio
from threading import Event, get_ident
from time import monotonic, sleep

from compose.runtime import NativeRuntime
from compose.state import composable, launched_effect, mutable_state_of
from integrations.events import EventType, InputEvent, PointerEvent
from layout import LayoutNode
from rendering import RendererCapabilities


class NullRenderer:
    size = None
    capabilities = RendererCapabilities(name="null-test")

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


def test_runtime_renders_state_recomposition_and_unmounts():
    state = mutable_state_of(0)

    @composable
    def screen():
        return LayoutNode.column(LayoutNode("text", text=str(state.value)))

    runtime = NativeRuntime(screen, NullRenderer(), 320, 240)
    runtime.start()
    try:
        assert runtime.root.children[0].text == "0"
        initial_frame_count = runtime.frame_count

        state.value = 0

        assert runtime.frame_count == initial_frame_count

        state.value = 1

        assert runtime.root.children[0].text == "1"
        assert runtime.frame_count >= 2
        assert runtime.recomposition_count == 1
    finally:
        runtime.stop()

    assert runtime.root is None


def test_pointer_down_immediately_renders_interaction_feedback():
    node = LayoutNode.box(width=320, height=240)
    node.on_click = lambda _event=None: None

    runtime = NativeRuntime(lambda: node, NullRenderer(), 320, 240)
    runtime.start()
    try:
        frame_count = runtime.frame_count
        runtime.dispatch(
            InputEvent(
                EventType.POINTER_DOWN,
                pointer=PointerEvent(x=10, y=10, button=1, source="mouse"),
            )
        )
        assert runtime.frame_count > frame_count
        assert runtime._motion_pressed
    finally:
        runtime.stop()


def test_scheduled_redraw_requests_coalesce_until_pending_work_is_processed():
    runtime = NativeRuntime(lambda: LayoutNode.box(), NullRenderer(), 320, 240)
    runtime.start()
    requests = []
    runtime.schedule_frame = lambda *, layout=True: (
        requests.append(layout),
        runtime._mark_pending_render(requires_layout=layout),
    )
    try:
        initial_frame_count = runtime.frame_count
        with runtime.batch_events():
            runtime.render()
            runtime.render(layout=False)

        assert runtime.frame_count == initial_frame_count
        assert requests == [True, False, True]

        runtime.process_pending()

        assert runtime.frame_count == initial_frame_count + 1
        assert runtime._pending_render is False
    finally:
        runtime.stop()


def test_resize_clears_stale_pointer_press_feedback():
    node = LayoutNode.box(width=320, height=240)
    node.on_click = lambda _event=None: None

    runtime = NativeRuntime(lambda: node, NullRenderer(), 320, 240)
    runtime.start()
    try:
        runtime.dispatch(
            InputEvent(
                EventType.POINTER_DOWN,
                pointer=PointerEvent(x=10, y=10, button=1, source="mouse"),
            )
        )
        assert runtime._motion_pressed

        runtime.resize(400, 300)

        assert not runtime._motion_pressed
        assert runtime.width == 400
        assert runtime.height == 300
    finally:
        runtime.stop()


def test_runtime_reports_advertised_backend_capability_gaps():
    class IncompleteRenderer(NullRenderer):
        capabilities = RendererCapabilities(name="incomplete", images=True)

    runtime = NativeRuntime(lambda: LayoutNode("text", text="test"), IncompleteRenderer(), 80, 40)

    assert runtime.renderer_capabilities.name == "incomplete"
    assert runtime.renderer_capabilities.images is False
    assert runtime.diagnostics.backend_fallbacks == (
        "images: advertised but draw_image is unavailable",
    )


def test_paint_only_animation_skips_layout_but_default_animation_does_not():
    runtime = NativeRuntime(lambda: LayoutNode.box(), NullRenderer(), 80, 40)
    runtime.start()
    try:
        measure_calls = runtime.layout_engine.measure_calls
        runtime.animation_clock.register(lambda _delta: False)
        runtime.advance_time(16)
        assert runtime.layout_engine.measure_calls > measure_calls

        measure_calls = runtime.layout_engine.measure_calls
        runtime.animation_clock.register(
            lambda _delta: False, requires_layout=False
        )
        runtime.advance_time(16)
        assert runtime.layout_engine.measure_calls == measure_calls
    finally:
        runtime.stop()


def test_launched_effect_errors_are_reported_on_runtime_owner_thread():
    reported = Event()
    handler_threads = []
    owner_thread = get_ident()

    @composable
    def screen():
        async def fail():
            await asyncio.sleep(0.01)
            raise RuntimeError("expected effect failure")

        def on_error(error):
            assert str(error) == "expected effect failure"
            handler_threads.append(get_ident())
            reported.set()

        launched_effect("failure", effect=fail, on_error=on_error)
        return LayoutNode("text", text="effect owner test")

    runtime = NativeRuntime(screen, NullRenderer(), 320, 240)
    runtime.start()
    try:
        deadline = monotonic() + 2.0
        while not reported.is_set() and monotonic() < deadline:
            runtime.process_pending()
            sleep(0.005)

        assert reported.is_set()
        assert handler_threads == [owner_thread]
        assert runtime.diagnostics.effect_error_count == 1
        assert runtime.diagnostics.last_effect_error == (
            "RuntimeError: expected effect failure"
        )
    finally:
        runtime.stop()

    assert runtime.effect_task_runner.thread is not None
    assert not runtime.effect_task_runner.thread.is_alive()
