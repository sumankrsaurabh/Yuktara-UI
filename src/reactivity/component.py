"""Lifecycle-aware component wrapper around a native LayoutNode."""
from __future__ import annotations

from collections.abc import Callable
from threading import RLock

from .reconcile import ReconcileResult, reconcile
from .scheduler import Scheduler
from .state import State, Subscription


def _raise_if_errors(message: str, errors: list[Exception]) -> None:
    if not errors:
        return
    if len(errors) == 1:
        raise errors[0]
    raise ExceptionGroup(message, errors)


class ComponentInstance:
    """Owns a layout node and subscriptions used to keep it current.

    `build` may return a LayoutNode. State bindings should use `bind_state`
    so a changed value schedules one component rebuild.
    """

    def __init__(
        self,
        build: Callable[[], object],
        *,
        scheduler: Scheduler | None = None,
        on_invalidate: Callable[[ComponentInstance], None] | None = None,
        on_rebuild: Callable[[ComponentInstance], None] | None = None,
    ) -> None:
        if not callable(build):
            raise TypeError("build must be callable")
        if on_invalidate is not None and not callable(on_invalidate):
            raise TypeError("on_invalidate must be callable")
        if on_rebuild is not None and not callable(on_rebuild):
            raise TypeError("on_rebuild must be callable")

        self._lock = RLock()
        self._build_fn = build
        self.scheduler = scheduler or Scheduler()
        self.on_invalidate = on_invalidate
        self.on_rebuild = on_rebuild
        self.node = None
        self.mounted = False
        self.dirty = True
        self._subscriptions: list[Subscription] = []
        self._binding_deactivators: list[Callable[[], None]] = []
        self.build_count = 0
        self.last_reconcile: ReconcileResult | None = None

    def mount(self):
        with self._lock:
            if self.mounted:
                return self.node
            self.mounted = True
        try:
            self.rebuild()
        except Exception:
            with self._lock:
                self.mounted = False
                self.dirty = True
            raise
        return self.node

    def bind_state(
        self,
        state: State,
        apply: Callable[[object, object], None] | None = None,
    ) -> Subscription:
        if not isinstance(state, State):
            raise TypeError("bind_state expects a State instance")
        if apply is not None and not callable(apply):
            raise TypeError("apply must be callable")

        active = [True]

        def changed(new: object, old: object) -> None:
            if not active[0]:
                return

            def apply_and_invalidate() -> None:
                # State subscribers may run on worker threads. Keep user-supplied
                # apply callbacks on the scheduler's owner thread alongside the
                # retained-tree rebuild they trigger.
                if not active[0]:
                    return
                if apply is not None:
                    apply(new, old)
                self.invalidate()

            # Coalesce by (component, state) so rapid bursts cannot grow the
            # scheduler queue without bound while still applying the update.
            self.scheduler.schedule((self, state), apply_and_invalidate)

        subscription = state.subscribe(changed)
        with self._lock:
            self._subscriptions.append(subscription)
            self._binding_deactivators.append(lambda: active.__setitem__(0, False))
        return subscription

    def invalidate(self) -> None:
        notify = False
        with self._lock:
            was_dirty = self.dirty
            self.dirty = True
            if not self.mounted:
                return
            notify = not was_dirty and self.on_invalidate is not None
        if notify and self.on_invalidate is not None:
            self.on_invalidate(self)
        self.scheduler.schedule(self, self._scheduled_rebuild)

    def _scheduled_rebuild(self) -> None:
        with self._lock:
            should_rebuild = self.mounted and self.dirty
        if should_rebuild:
            self.rebuild()

    def rebuild(self):
        with self._lock:
            if not self.mounted:
                return None
            previous_node = self.node
        candidate = self._build_fn()
        result = reconcile(previous_node, candidate)
        with self._lock:
            if not self.mounted:
                return None
            self.last_reconcile = result
            self.node = result.root
            self.dirty = False
            self.build_count += 1
            on_rebuild = self.on_rebuild
        if on_rebuild is not None:
            on_rebuild(self)
        return self.node

    def unmount(self) -> None:
        with self._lock:
            if not self.mounted and not self._subscriptions and not self._binding_deactivators:
                return
            self.mounted = False
            deactivators = list(self._binding_deactivators)
            subscriptions = list(self._subscriptions)
            self._binding_deactivators.clear()
            self._subscriptions.clear()
            self.node = None
            self.dirty = True

        errors: list[Exception] = []
        cancel_scheduled = getattr(self.scheduler, "cancel", None)
        if callable(cancel_scheduled):
            try:
                cancel_scheduled(self)
            except Exception as exc:
                errors.append(exc)

        for deactivate in deactivators:
            try:
                deactivate()
            except Exception as exc:
                errors.append(exc)

        for subscription in subscriptions:
            try:
                subscription.cancel()
            except Exception as exc:
                errors.append(exc)

        _raise_if_errors("errors occurred while unmounting ComponentInstance", errors)


__all__ = ["ComponentInstance"]