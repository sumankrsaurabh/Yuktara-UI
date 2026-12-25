from compose import Activity, SavedStateHandle, composable, saved_state_view_model
from yuktara.ui import Button, Column, Text
from yuktara.ui.lifecycle import ViewModel


class CounterViewModel(ViewModel):
    def __init__(self, state: SavedStateHandle) -> None:
        super().__init__()
        self.count = state.mutable_state("count", 0)

    def increment(self) -> None:
        self.count.value += 1


@composable
def CounterScreen():
    vm = saved_state_view_model(CounterViewModel)

    with Column(spacing=12):
        Text(f"Count: {vm.count.value}", role="headline")
        Button("Increment", on_click=lambda _e: vm.increment())


class CounterActivity(Activity):
    title = "Yuktara Counter"

    def on_create(self) -> None:
        self.set_content(CounterScreen)


if __name__ == "__main__":
    CounterActivity().run()