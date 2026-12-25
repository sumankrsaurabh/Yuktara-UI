"""Deterministic invalidation scheduler with batching and UI-thread affinity."""
from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from threading import RLock, get_ident


class Scheduler:
    """Coalesce invalidations and optionally marshal them to an owner thread.

    The default scheduler remains synchronous for small standalone components.
    A native runtime binds its scheduler to the thread that owns the window;
    invalidations from other threads are queued until ``flush`` is called on
    that owner thread. This keeps SDL, graphics and retained-tree mutation on one
    predictable UI thread.
    """

    def __init__(
        self,
        *,
        on_wake: Callable[[], None] | None = None,
        max_flush_passes: int = 100,
    ) -> None:
        if on_wake is not None and not callable(on_wake):
            raise TypeError("on_wake must be callable")
        if isinstance(max_flush_passes, bool) or not isinstance(max_flush_passes, int):
            raise TypeError("max_flush_passes must be an int")
        if max_flush_passes < 1:
            raise ValueError("max_flush_passes must be at least 1")
        self._pending: dict[object, Callable[[], None]] = {}
        self._batch_depth = 0
        self._flushing = False
        self._lock = RLock()
        self._owner_thread_id: int | None = None
        self._on_wake = on_wake
        self._max_flush_passes = max_flush_passes

    @property
    def owner_thread_id(self) -> int | None:
        with self._lock:
            return self._owner_thread_id

    def bind_owner_thread(self, thread_id: int | None = None) -> None:
        """Bind flushes to one thread; repeated binding must use the same ID."""
        if thread_id is None:
            resolved = get_ident()
        elif isinstance(thread_id, bool) or not isinstance(thread_id, int):
            raise TypeError("thread_id must be an int or None")
        else:
            resolved = thread_id
        with self._lock:
            if self._owner_thread_id is not None and self._owner_thread_id != resolved:
                raise RuntimeError("scheduler is already bound to another thread")
            self._owner_thread_id = resolved

    def _is_owner_thread(self) -> bool:
        return self._owner_thread_id is None or get_ident() == self._owner_thread_id

    def schedule(self, key: object, callback: Callable[[], None]) -> None:
        if not callable(callback):
            raise TypeError("scheduled callback must be callable")
        try:
            hash(key)
        except TypeError as exc:
            raise TypeError("scheduler key must be hashable") from exc

        wake_needed = False
        should_flush = False
        with self._lock:
            was_empty = not self._pending
            self._pending[key] = callback
            on_owner = self._is_owner_thread()
            should_flush = self._batch_depth == 0 and not self._flushing and on_owner
            if not on_owner and was_empty and self._on_wake is not None:
                wake_needed = True

        if wake_needed and self._on_wake is not None:
            self._on_wake()
        elif should_flush:
            self.flush()

    def cancel(self, key: object) -> bool:
        """Remove a pending callback by key if it has not yet been drained."""
        try:
            hash(key)
        except TypeError as exc:
            raise TypeError("scheduler key must be hashable") from exc
        with self._lock:
            return self._pending.pop(key, None) is not None

    @contextmanager
    def batch(self) -> Iterator[None]:
        with self._lock:
            self._batch_depth += 1
        try:
            yield
        finally:
            with self._lock:
                self._batch_depth -= 1
                should_flush = (
                    self._batch_depth == 0
                    and not self._flushing
                    and bool(self._pending)
                    and self._is_owner_thread()
                )
            if should_flush:
                self.flush()

    def flush(self) -> int:
        with self._lock:
            if not self._is_owner_thread():
                raise RuntimeError("scheduler callbacks must be flushed on the owner thread")
            if self._flushing or self._batch_depth:
                return 0
            self._flushing = True

        count = 0
        passes = 0
        try:
            while True:
                with self._lock:
                    if not self._pending:
                        break
                    passes += 1
                    if passes > self._max_flush_passes:
                        raise RuntimeError(
                            f"scheduler exceeded {self._max_flush_passes} flush passes; "
                            "check for an infinite invalidation loop"
                        )
                    pending = tuple(self._pending.items())
                    self._pending.clear()
                for index, (_key, callback) in enumerate(pending):
                    try:
                        callback()
                    except Exception:
                        # A failing callback must not discard unrelated work
                        # that was in the same drained batch. Preserve newer
                        # callbacks already queued under the same key.
                        with self._lock:
                            for pending_key, pending_callback in pending[index + 1:]:
                                self._pending.setdefault(pending_key, pending_callback)
                        raise
                    count += 1
        finally:
            with self._lock:
                self._flushing = False
        return count

    @property
    def pending_count(self) -> int:
        with self._lock:
            return len(self._pending)


__all__ = ["Scheduler"]