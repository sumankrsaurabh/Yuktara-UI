"""Composable navigation with destination-scoped ViewModels and saved state."""
from yuktara.ui import Arrangement
from yuktara.app import Activity
from yuktara.lifecycle import SavedStateHandle, ViewModel, saved_state_view_model, view_model
from yuktara.navigation import NavBackStackEntry, NavHost, current_nav_controller, remember_nav_controller
from yuktara.state import composable
from yuktara.ui import Button, Column, Text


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

    def open_details() -> None:
        model.open_count += 1
        controller.navigate(
            "details",
            arguments={"item_id": 42, "opened_from_home": True},
        )

    return Column(
        content=(
            Text(f"Home · opened {model.open_count} detail screens", role="headline"),
            Button(open_details, "Open details"),
        ),
        verticalArrangement=Arrangement.spacedBy("12dp"),
    )


@composable
def DetailsScreen(entry: NavBackStackEntry):
    controller = current_nav_controller()
    model = saved_state_view_model(DetailViewModel)
    return Column(
        content=(
            Text(f"Details for item {entry.arguments['item_id']}", role="headline"),
            Text(f"Saved note: {model.note.value}"),
            Button(lambda: setattr(
                model.note, "value", "Remembered for this destination"
            ), "Save note"),
            Button(controller.pop_back_stack, "Back"),
        ),
        verticalArrangement=Arrangement.spacedBy("12dp"),
    )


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
