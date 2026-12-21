"""Compose-style Activity and ViewModel lifecycle example."""
from compose import (
    Activity,
    SavedStateHandle,
    ViewModel,
    composable,
    mutable_state_of,
    saved_state_view_model,
)
from compose.dsl import UI


class CounterViewModel(ViewModel):
    def __init__(self, saved_state: SavedStateHandle) -> None:
        super().__init__()
        self.saved_state = saved_state
        self.count = mutable_state_of(saved_state.get("count", 0))
        self._count_subscription = self.count.subscribe(self._save_count)

    def _save_count(self, new_value: int, _old_value: int) -> None:
        self.saved_state["count"] = new_value

    def on_cleared(self) -> None:
        self._count_subscription.cancel()


@composable
def CounterScreen():
    counter = saved_state_view_model(CounterViewModel)

    def increment_count(_event) -> None:
        counter.count.update(lambda value: value + 1)

    UI.Column(
        UI.Text(f"Count: {counter.count.value}", role="headline"),
        UI.Button("Increment", on_click=increment_count),
        spacing=12,
    )


class CounterActivity(Activity):
    def __init__(self) -> None:
        super().__init__(title="Yuktara Counter")

    def on_create(self) -> None:
        self.set_content(CounterScreen)


if __name__ == "__main__":
    CounterActivity().run()
