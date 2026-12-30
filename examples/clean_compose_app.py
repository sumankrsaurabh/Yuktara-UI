"""Canonical Compose-style Clean Architecture example using only yuktara.* APIs.

Layers:
1. State (immutable ``UiState`` dataclass)
2. ViewModel (``UiViewModel`` owning state & intents, no UI imports)
3. UI (stateless ``@composable`` function taking ``state`` and callbacks)
4. App entry (``Activity``)

Run with: python examples/clean_compose_app.py
"""
from __future__ import annotations

from dataclasses import dataclass

from yuktara.app import Activity
from yuktara.lifecycle import SavedStateHandle, saved_state_view_model
from yuktara.architecture import UiState, UiViewModel
from yuktara.state import composable
from yuktara.ui import Alignment, Arrangement, Button, Column, Modifier, Row, Text


# 1. Immutable UI State
@dataclass(frozen=True, slots=True)
class CounterState(UiState):
    count: int = 0
    step: int = 1


# 2. ViewModel (business logic & state transitions, zero widget imports)
class CounterViewModel(UiViewModel[CounterState]):
    def __init__(self, handle: SavedStateHandle) -> None:
        super().__init__(CounterState())
        self.bind_saved_state(
            handle, "counter",
            save=lambda state: {"count": state.count, "step": state.step},
            restore=lambda data: CounterState(**data),
        )

    def increment(self) -> None:
        self.update_state(lambda s: s.copy(count=s.count + s.step))

    def decrement(self) -> None:
        self.update_state(lambda s: s.copy(count=s.count - s.step))

    def reset(self) -> None:
        self.set_state(CounterState())


# 3. Stateless Composable UI (Unidirectional Data Flow)
@composable
def CounterContent(
    state: CounterState,
    on_increment,
    on_decrement,
    on_reset,
):
    return Column(
        Text("Yuktara Clean Compose", role="headline", size="24sp"),
        Text(f"Count: {state.count}", role="title"),
        Row(
            Button(on_decrement, "-1"),
            Button(on_increment, "+1"),
            Button(on_reset, "Reset"),
            horizontalArrangement=Arrangement.spacedBy("8dp", Arrangement.Center),
            verticalAlignment=Alignment.CenterVertically,
            modifier=Modifier().fillMaxWidth(),
        ),
        verticalArrangement=Arrangement.spacedBy("12dp", Arrangement.Center),
        horizontalAlignment=Alignment.CenterHorizontally,
        modifier=Modifier().padding("24dp"),
    )


# 4. Stateful Screen Wrapper connecting ViewModel -> Stateless UI
@composable
def CounterScreen():
    vm = saved_state_view_model(CounterViewModel)
    return CounterContent(
        state=vm.ui_state.value,
        on_increment=vm.increment,
        on_decrement=vm.decrement,
        on_reset=vm.reset,
    )


def main() -> None:
    Activity(CounterScreen, title="Yuktara Clean Compose", width=480, height=260).run()


if __name__ == "__main__":
    main()
