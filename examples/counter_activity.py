from yuktara.ui import Arrangement
from yuktara.app import Activity
from yuktara.lifecycle import SavedStateHandle, ViewModel, saved_state_view_model
from yuktara.state import composable
from yuktara.ui import Button, Column, Text


class CounterViewModel(ViewModel):
    def __init__(self, state: SavedStateHandle) -> None:
        super().__init__()
        self.count = state.mutable_state("count", 0)

    def increment(self) -> None:
        self.count.value += 1


@composable
def CounterScreen():
    vm = saved_state_view_model(CounterViewModel)

    with Column(verticalArrangement=Arrangement.spacedBy("12dp")):
        Text(f"Count: {vm.count.value}", role="headline")
        Button(vm.increment, "Increment")


class CounterActivity(Activity):
    title = "Yuktara Counter"

    def on_create(self) -> None:
        self.set_content(CounterScreen)


if __name__ == "__main__":
    CounterActivity().run()