"""Compose-style main/UI and background dispatchers for a native runtime."""

from __future__ import annotations

from concurrent.futures import Future, ThreadPoolExecutor
from os import cpu_count
from threading import RLock, get_ident
from typing import Callable, TypeVar

T = TypeVar("T")


class MainDispatcher:
    """Dispatch callbacks to the runtime's window-owning (main/UI) thread."""

    def __init__(self, scheduler, is_active: Callable[[], bool]) -> None:
        self._scheduler = scheduler
        self._is_active = is_active
        self._lock = RLock()
        self._pending_keys: set[object] = set()
        self._closed = False

    @property
    def thread_id(self) -> int | None:
        return self._scheduler.owner_thread_id

    @property
    def is_dispatch_thread(self) -> bool:
        owner = self.thread_id
        return owner is not None and owner == get_ident()

    def assert_dispatch_thread(self) -> None:
        if not self.is_dispatch_thread:
            raise RuntimeError("operation must run on the main/UI thread")

    def dispatch(self, callback: Callable[[], T]) -> None:
        """Run immediately on main, otherwise enqueue for the next UI pump."""
        if not callable(callback):
            raise TypeError("callback must be callable")
        if self.is_dispatch_thread:
            with self._lock:
                if self._closed or not self._is_active():
                    raise RuntimeError("main/UI dispatcher is not active")
            callback()
            return

        key = object()

        def deliver() -> None:
            with self._lock:
                self._pending_keys.discard(key)
                closed = self._closed
            if not closed and self._is_active():
                callback()

        with self._lock:
            if self._closed or not self._is_active():
                raise RuntimeError("main/UI dispatcher is not active")
            self._pending_keys.add(key)
            try:
                self._scheduler.schedule(key, deliver)
            except Exception:
                self._pending_keys.discard(key)
                raise

    def close(self) -> None:
        with self._lock:
            self._closed = True
            keys = tuple(self._pending_keys)
            self._pending_keys.clear()
        for key in keys:
            self._scheduler.cancel(key)

    def reopen(self) -> None:
        with self._lock:
            self._closed = False


class BackgroundDispatcher:
    """Bounded worker pool for I/O or CPU work; never mutates the UI tree."""

    def __init__(self, name: str, max_workers: int) -> None:
        self._name = name
        self._max_workers = max_workers
        self._executor: ThreadPoolExecutor | None = None

    def _get_executor(self) -> ThreadPoolExecutor:
        if self._executor is None:
            self._executor = ThreadPoolExecutor(
                max_workers=self._max_workers,
                thread_name_prefix=self._name,
            )
        return self._executor

    def submit(self, work: Callable[..., T], /, *args, **kwargs) -> Future[T]:
        if not callable(work):
            raise TypeError("work must be callable")
        return self._get_executor().submit(work, *args, **kwargs)

    def close(self) -> None:
        if self._executor is not None:
            self._executor.shutdown(wait=False, cancel_futures=True)
            self._executor = None


class RuntimeDispatchers:
    """Dispatchers scoped to one NativeRuntime lifecycle."""

    def __init__(self, scheduler, is_active: Callable[[], bool]) -> None:
        self.main = MainDispatcher(scheduler, is_active)
        self.io = BackgroundDispatcher("yuktara-io", 8)
        self.default = BackgroundDispatcher(
            "yuktara-default", max(1, min(32, cpu_count() or 1))
        )
        self._is_active = is_active
        self._closed = False
        self._generation = 0

    def launch(
        self,
        work: Callable[[], T],
        *,
        on_result: Callable[[T], object],
        dispatcher: str = "io",
        on_error: Callable[[BaseException], object] | None = None,
    ) -> Future[T]:
        """Run work off-thread and deliver its result/error on the main thread."""
        if self._closed or not self._is_active():
            raise RuntimeError("runtime dispatchers are not active")
        if not callable(work) or not callable(on_result):
            raise TypeError("work and on_result must be callable")
        if on_error is not None and not callable(on_error):
            raise TypeError("on_error must be callable or None")
        if dispatcher not in {"io", "default"}:
            raise ValueError("dispatcher must be 'io' or 'default'")
        pool = self.io if dispatcher == "io" else self.default
        generation = self._generation
        future = pool.submit(work)

        def completed(done: Future[T]) -> None:
            if (
                self._closed
                or generation != self._generation
                or not self._is_active()
            ):
                return
            try:
                result = done.result()
            except BaseException as error:
                if on_error is not None:
                    try:
                        self.main.dispatch(lambda error=error: on_error(error))
                    except RuntimeError:
                        return
                else:
                    def raise_error(error=error):
                        raise error
                    try:
                        self.main.dispatch(raise_error)
                    except RuntimeError:
                        return
            else:
                try:
                    self.main.dispatch(lambda result=result: on_result(result))
                except RuntimeError:
                    # Runtime shutdown raced with task completion; discard stale UI work.
                    return

        future.add_done_callback(completed)
        return future

    def close(self) -> None:
        self._closed = True
        self._generation += 1
        self.main.close()
        self.io.close()
        self.default.close()

    def reopen(self) -> None:
        if not self._closed:
            return
        self.io = BackgroundDispatcher("yuktara-io", 8)
        self.default = BackgroundDispatcher(
            "yuktara-default", max(1, min(32, cpu_count() or 1))
        )
        self.main.reopen()
        self._closed = False
