"""Compose-style main/UI and background dispatchers for a native runtime."""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from os import cpu_count
from threading import RLock, get_ident
from typing import TypeVar

T = TypeVar("T")

MAX_PENDING_DISPATCHES = 4096
MAX_WORKERS_LIMIT = 64


def _raise_if_errors(message: str, errors: list[Exception]) -> None:
    if not errors:
        return
    if len(errors) == 1:
        raise errors[0]
    raise ExceptionGroup(message, errors)


class MainDispatcher:
    """Thread-safe dispatcher to the runtime's window-owning (main/UI) thread."""

    def __init__(
        self,
        scheduler,
        is_active: Callable[[], bool],
        *,
        max_pending: int = MAX_PENDING_DISPATCHES,
    ) -> None:
        if not callable(is_active):
            raise TypeError("is_active must be callable")
        if isinstance(max_pending, bool) or not isinstance(max_pending, int) or max_pending <= 0:
            raise ValueError("max_pending must be a positive integer")
        self._scheduler = scheduler
        self._is_active = is_active
        self._max_pending = max_pending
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
            if len(self._pending_keys) >= self._max_pending:
                raise RuntimeError(
                    f"main/UI dispatcher pending queue limit ({self._max_pending}) reached"
                )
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
        errors: list[Exception] = []
        for key in keys:
            try:
                self._scheduler.cancel(key)
            except Exception as exc:
                errors.append(exc)
        _raise_if_errors("errors occurred while cancelling main dispatcher tasks", errors)

    def reopen(self) -> None:
        with self._lock:
            self._closed = False


class BackgroundDispatcher:
    """Thread-safe bounded worker pool for I/O or CPU work; never mutates the UI tree."""

    def __init__(self, name: str, max_workers: int) -> None:
        if not isinstance(name, str) or not name.strip() or "\x00" in name:
            raise ValueError("dispatcher name must be a non-empty string without null bytes")
        if (
            isinstance(max_workers, bool)
            or not isinstance(max_workers, int)
            or not 1 <= max_workers <= MAX_WORKERS_LIMIT
        ):
            raise ValueError(f"max_workers must be between 1 and {MAX_WORKERS_LIMIT}")
        self._name = name
        self._max_workers = max_workers
        self._lock = RLock()
        self._executor: ThreadPoolExecutor | None = None
        self._closed = False

    def _get_executor(self) -> ThreadPoolExecutor:
        with self._lock:
            if self._closed:
                raise RuntimeError(f"background dispatcher {self._name!r} is closed")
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
        with self._lock:
            if self._closed:
                return
            self._closed = True
            executor = self._executor
            self._executor = None
        if executor is not None:
            executor.shutdown(wait=False, cancel_futures=True)


class RuntimeDispatchers:
    """Dispatchers scoped to one NativeRuntime lifecycle."""

    def __init__(self, scheduler, is_active: Callable[[], bool]) -> None:
        if not callable(is_active):
            raise TypeError("is_active must be callable")
        self._lock = RLock()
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
        if not callable(work) or not callable(on_result):
            raise TypeError("work and on_result must be callable")
        if on_error is not None and not callable(on_error):
            raise TypeError("on_error must be callable or None")
        if dispatcher not in {"io", "default"}:
            raise ValueError("dispatcher must be 'io' or 'default'")

        with self._lock:
            if self._closed or not self._is_active():
                raise RuntimeError("runtime dispatchers are not active")
            pool = self.io if dispatcher == "io" else self.default
            main = self.main
            generation = self._generation

        future = pool.submit(work)

        def completed(done: Future[T]) -> None:
            with self._lock:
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
                        main.dispatch(lambda err=error: on_error(err))
                    except RuntimeError:
                        return
                else:
                    def raise_error(err=error) -> None:
                        raise err

                    try:
                        main.dispatch(raise_error)
                    except RuntimeError:
                        return
            else:
                try:
                    main.dispatch(lambda res=result: on_result(res))
                except RuntimeError:
                    # Runtime shutdown raced with task completion; discard stale UI work.
                    return

        future.add_done_callback(completed)
        return future

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
            self._generation += 1
            main = self.main
            io_pool = self.io
            default_pool = self.default

        errors: list[Exception] = []
        for component in (main, io_pool, default_pool):
            try:
                component.close()
            except Exception as exc:
                errors.append(exc)
        _raise_if_errors("errors occurred while closing runtime dispatchers", errors)

    def reopen(self) -> None:
        with self._lock:
            if not self._closed:
                return
            self.io = BackgroundDispatcher("yuktara-io", 8)
            self.default = BackgroundDispatcher(
                "yuktara-default", max(1, min(32, cpu_count() or 1))
            )
            self.main.reopen()
            self._closed = False