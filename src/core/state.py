"""Reactive tree and coalesced redraw state."""
from __future__ import annotations

from dataclasses import dataclass, field
from threading import RLock

from reactivity import Scheduler, State, derived_state_of, reconcile

__all__ = ["DirtyFlags", "Scheduler", "State", "derived_state_of", "reconcile"]


@dataclass(slots=True)
class DirtyFlags:
    """Thread-safe coalesced layout and paint invalidation flags."""

    needs_layout: bool = False
    needs_paint: bool = False
    _lock: RLock = field(default_factory=RLock, init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        if not isinstance(self.needs_layout, bool):
            raise TypeError("needs_layout must be a boolean")
        if not isinstance(self.needs_paint, bool):
            raise TypeError("needs_paint must be a boolean")

    @property
    def has_pending(self) -> bool:
        """Return True if either a layout or paint pass is pending."""
        with self._lock:
            return self.needs_layout or self.needs_paint

    def invalidate(self, *, layout: bool = False) -> None:
        """Mark the tree dirty for paint and optionally layout."""
        if not isinstance(layout, bool):
            raise TypeError("layout must be a boolean")
        with self._lock:
            self.needs_layout = self.needs_layout or layout
            self.needs_paint = True

    def consume(self) -> tuple[bool, bool]:
        """Atomically return and clear ``(needs_layout, needs_paint)``."""
        with self._lock:
            pending = (self.needs_layout, self.needs_paint)
            self.needs_layout = False
            self.needs_paint = False
            return pending