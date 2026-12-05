import threading
import time

import pytest

from yuktara_ui.native.layout import LayoutNode
from yuktara_ui.native.runtime import NativeRuntime


class RecordingRenderer:
    def clear(self, color): pass
    def draw_rect(self, *args, **kwargs): pass
    def draw_text(self, *args, **kwargs): pass


def test_runtime_background_work_returns_results_on_main_ui_thread():
    runtime = NativeRuntime(lambda: LayoutNode("box"), RecordingRenderer(), 100, 80)
    owner_thread = threading.get_ident()
    delivered = threading.Event()
    received = []
    runtime.start()
    try:
        future = runtime.dispatchers.launch(
            lambda: threading.get_ident(),
            on_result=lambda worker_thread: (
                received.append((worker_thread, threading.get_ident())),
                delivered.set(),
            ),
            dispatcher="default",
        )
        worker_thread = future.result(timeout=3)
        assert worker_thread != owner_thread

        deadline = time.monotonic() + 3
        while not delivered.is_set() and time.monotonic() < deadline:
            runtime.process_pending()
            time.sleep(0.001)

        assert delivered.is_set()
        assert received == [(worker_thread, owner_thread)]
    finally:
        runtime.stop()


def test_main_dispatcher_runs_inline_on_ui_thread_and_queues_worker_callbacks():
    runtime = NativeRuntime(lambda: LayoutNode("box"), RecordingRenderer(), 100, 80)
    owner_thread = threading.get_ident()
    seen = []
    runtime.start()
    try:
        runtime.dispatchers.main.dispatch(lambda: seen.append(threading.get_ident()))
        assert seen == [owner_thread]

        future = runtime.dispatchers.io.submit(
            lambda: runtime.dispatchers.main.dispatch(
                lambda: seen.append(threading.get_ident())
            )
        )
        future.result(timeout=3)
        assert seen == [owner_thread]
        runtime.process_pending()
        assert seen == [owner_thread, owner_thread]
    finally:
        runtime.stop()


def test_background_dispatcher_rejects_unknown_dispatcher_and_inactive_runtime():
    runtime = NativeRuntime(lambda: LayoutNode("box"), RecordingRenderer(), 100, 80)
    with pytest.raises(RuntimeError, match="not active"):
        runtime.dispatchers.launch(lambda: 1, on_result=lambda _value: None)

    runtime.start()
    try:
        with pytest.raises(ValueError, match="dispatcher"):
            runtime.dispatchers.launch(
                lambda: 1, on_result=lambda _value: None, dispatcher="main"
            )
    finally:
        runtime.stop()


def test_runtime_dispatchers_can_be_reused_after_runtime_restart():
    runtime = NativeRuntime(lambda: LayoutNode("box"), RecordingRenderer(), 100, 80)
    runtime.start()
    runtime.stop()
    runtime.start()
    try:
        done = threading.Event()
        future = runtime.dispatchers.launch(
            lambda: 42, on_result=lambda value: done.set() if value == 42 else None
        )
        future.result(timeout=3)
        deadline = time.monotonic() + 3
        while not done.is_set() and time.monotonic() < deadline:
            runtime.process_pending()
            time.sleep(0.001)
        assert done.is_set()
    finally:
        runtime.stop()


def test_background_result_from_previous_runtime_lifecycle_is_discarded():
    runtime = NativeRuntime(lambda: LayoutNode("box"), RecordingRenderer(), 100, 80)
    release_work = threading.Event()
    work_started = threading.Event()
    delivered = []
    runtime.start()
    future = runtime.dispatchers.launch(
        lambda: (work_started.set(), release_work.wait(3), "stale")[-1],
        on_result=delivered.append,
    )
    assert work_started.wait(3)
    runtime.stop()
    runtime.start()
    try:
        release_work.set()
        future.result(timeout=3)
        time.sleep(0.01)
        runtime.process_pending()
        assert delivered == []
    finally:
        runtime.stop()


def test_background_errors_are_delivered_on_main_ui_thread():
    runtime = NativeRuntime(lambda: LayoutNode("box"), RecordingRenderer(), 100, 80)
    owner_thread = threading.get_ident()
    delivered = []
    runtime.start()
    try:
        future = runtime.dispatchers.launch(
            lambda: (_ for _ in ()).throw(ValueError("worker failure")),
            on_result=lambda _value: None,
            on_error=lambda error: delivered.append((str(error), threading.get_ident())),
        )
        with pytest.raises(ValueError, match="worker failure"):
            future.result(timeout=3)
        deadline = time.monotonic() + 3
        while not delivered and time.monotonic() < deadline:
            runtime.process_pending()
            time.sleep(0.001)
        assert delivered == [("worker failure", owner_thread)]
    finally:
        runtime.stop()


def test_worker_state_mutation_recomposes_only_on_the_main_ui_thread():
    from yuktara_ui.native.compose.state import composable, mutable_state_of

    state = mutable_state_of("before")
    compose_threads = []

    @composable
    def screen():
        compose_threads.append(threading.get_ident())
        return LayoutNode("text", text=state.value)

    owner_thread = threading.get_ident()
    runtime = NativeRuntime(screen, RecordingRenderer(), 100, 80)
    runtime.start()
    try:
        future = runtime.dispatchers.io.submit(
            lambda: setattr(state, "value", "after")
        )
        future.result(timeout=3)
        assert runtime.root.text == "before"
        runtime.process_pending()
        assert runtime.root.text == "after"
        assert compose_threads == [owner_thread, owner_thread]
    finally:
        runtime.stop()


def test_state_update_is_atomic_across_worker_threads():
    from concurrent.futures import ThreadPoolExecutor
    from yuktara_ui.native.reactivity import State

    state = State(0)
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [
            pool.submit(lambda: [state.update(lambda value: value + 1) for _ in range(100)])
            for _ in range(8)
        ]
        for future in futures:
            future.result(timeout=3)
    assert state.value == 800


def test_recompose_scope_rejects_composition_from_a_non_owner_thread():
    from concurrent.futures import ThreadPoolExecutor
    from yuktara_ui.native.compose.state import composable

    @composable
    def screen():
        return LayoutNode("box")

    scope = screen()._recompose_scope
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(scope.compose)
        with pytest.raises(RuntimeError, match="original UI thread"):
            future.result(timeout=3)
