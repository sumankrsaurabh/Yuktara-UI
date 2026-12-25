"""Composable navigation with destination-scoped ViewModels and saved state."""
from yuktara.ui import Button, Column, Text
from compose import (
    Activity,
    NavBackStackEntry,
    NavHost,
    SavedStateHandle,
    composable,
    current_nav_controller,
    remember_nav_controller,
    saved_state_view_model,
    view_model,
)
from yuktara.ui.lifecycle import ViewModel


class HomeViewModel(ViewModel):
    def __init__(self) -> None:
        super().__init__()
        self.open_count = 0


class DetailViewModel(ViewModel):
    def __init__(self, saved_state: SavedStateHandle) -> None:
        super().__init__()
        self.note = saved_state.get_state("note", "")


@composable
def HomeScreen(_entry: NavBackStackEntry):
    controller = current_nav_controller()
    model = view_model(HomeViewModel)

    def open_details(_event) -> None:
        model.open_count += 1
        controller.navigate(
            "details",
            arguments={"item_id": 42, "opened_from_home": True},
        )

    return Column(
        children=(
            Text(f"Home · opened {model.open_count} detail screens", role="headline"),
            Button("Open details", on_click=open_details),
        ),
        spacing=12,
    ).build()


@composable
def DetailsScreen(entry: NavBackStackEntry):
    controller = current_nav_controller()
    model = saved_state_view_model(DetailViewModel)
    return Column(
        children=(
            Text(f"Details for item {entry.arguments['item_id']}", role="headline"),
            Text(f"Saved note: {model.note.value}"),
            Button("Save note", on_click=lambda _event: setattr(
                model.note, "value", "Remembered for this destination"
            )),
            Button("Back", on_click=lambda _event: controller.pop_back_stack()),
        ),
        spacing=12,
    ).build()


@composable
def AppRoot():
    controller = remember_nav_controller("home", key="main")
    return NavHost(
        controller,
        {"home": HomeScreen, "details": DetailsScreen},
    )


class NavigationActivity(Activity):
    def __init__(self) -> None:
        super().__init__(title="Yuktara Navigation")

    def on_create(self) -> None:
        self.set_content(AppRoot)


if __name__ == "__main__":
    NavigationActivity().run()
