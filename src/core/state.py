"""Reactive tree and coalesced redraw state."""
from dataclasses import dataclass
from reactivity import State, Scheduler, reconcile, derived_state_of

__all__ = ["State", "Scheduler", "reconcile", "derived_state_of", "DirtyFlags"]


@dataclass(slots=True)
class DirtyFlags:
    needs_layout: bool = False
    needs_paint: bool = False

    def invalidate(self, *, layout=False):
        self.needs_layout |= layout
        self.needs_paint = True

    def consume(self):
        pending = self.needs_layout, self.needs_paint
        self.needs_layout = self.needs_paint = False
        return pending
