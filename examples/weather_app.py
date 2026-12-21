"""Dynamic weather dashboard built with Yuktara's declarative UI API.

Run with::

    python examples/weather_app.py

The data is deterministic and local so the example works without network
access. Refresh, unit, and city changes demonstrate state-driven recomposition.
"""
from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from component import Badge, Banner, Card, Icon, MetricCard, ScrollView
from compose.activity import ComponentActivity
from compose.dsl import UI
from compose.lifecycle import ViewModel
from compose.state import State, composable, mutable_state_of
from compose.viewmodel import view_model
from core.theme import NativeTheme
from layout import Insets


_CITIES = (
    ("San Francisco", "California", 24, 26, 18, "Partly cloudy", "cloud-sun"),
    ("Seattle", "Washington", 17, 20, 12, "Light rain", "cloud-rain"),
    ("Austin", "Texas", 31, 35, 23, "Sunny", "sun"),
)


class WeatherViewModel(ViewModel):
    """Activity-scoped weather state for the declarative screen."""

    def __init__(self) -> None:
        super().__init__()
        self.refresh_count: State[int] = mutable_state_of(0)
        self.unit: State[str] = mutable_state_of("C")
        self.city_index: State[int] = mutable_state_of(0)

    def refresh(self) -> None:
        self.refresh_count.update(lambda value: value + 1)

    def toggle_unit(self) -> None:
        self.unit.value = "F" if self.unit.value == "C" else "C"

    def next_city(self) -> None:
        self.city_index.update(lambda value: (value + 1) % len(_CITIES))


def _temperature(celsius: int, unit: str) -> str:
    value = celsius if unit == "C" else round(celsius * 9 / 5 + 32)
    return f"{value}°{unit}"


def _forecast_card(
    theme: NativeTheme,
    label: str,
    condition: str,
    temperature: str,
    rain_chance: str,
) -> Card:
    return Card(
        child=UI.Column(
            UI.Text(label, role="caption", color=theme.muted, weight="medium", theme=theme),
            Icon(condition, size=34, label=condition, theme=theme),
            UI.Text(temperature, role="title-small", weight="semibold", theme=theme),
            UI.Text(rain_chance, role="caption", color=theme.info, theme=theme),
            spacing=theme.space_2,
            theme=theme,
        ),
        padding=Insets.symmetric(horizontal=theme.space_2, vertical=theme.space_2),
        theme=theme,
    )


@composable
def WeatherScreen(
    theme: NativeTheme | None = None,
    model: WeatherViewModel | None = None,
):
    """Compose the weather screen from remembered local state."""
    active_theme = theme or NativeTheme.light()
    model = model or view_model(WeatherViewModel)

    city, region, base_temp, high, low, condition, icon = _CITIES[model.city_index.value]
    tick = model.refresh_count.value

    def refresh(_event=None) -> None:
        model.refresh()

    def toggle_unit(_event=None) -> None:
        model.toggle_unit()

    def next_city(_event=None) -> None:
        model.next_city()

    temp = _temperature(base_temp + tick % 2, model.unit.value)
    feels_like = _temperature(base_temp + 1 + tick % 2, model.unit.value)
    high_text = _temperature(high, model.unit.value)
    low_text = _temperature(low, model.unit.value)

    hero = UI.Surface(
        UI.Row(
            UI.Column(
                UI.Text(f"{city.upper()}, {region.upper()}", role="overline", color=0xE8FFFFFF, weight="semibold", theme=active_theme),
                UI.Text("Sunday, December 13", color=0xE8FFFFFF, theme=active_theme),
                UI.Row(
                    UI.Text(temp, role="display-large", color=0xFFFFFFFF, weight="medium", theme=active_theme),
                    UI.Column(
                        UI.Text(condition, role="title-medium", color=0xFFFFFFFF, weight="semibold", theme=active_theme),
                        UI.Text(f"Feels like {feels_like}", color=0xE8FFFFFF, theme=active_theme),
                        spacing=active_theme.space_1,
                        theme=active_theme,
                    ),
                    spacing=active_theme.space_3,
                    theme=active_theme,
                ),
                UI.Row(
                    UI.Text(f"H {high_text}", role="label", color=0xFFFFFFFF, weight="semibold", theme=active_theme),
                    UI.Text(f"L {low_text}", role="label", color=0xD8FFFFFF, theme=active_theme),
                    spacing=active_theme.space_3,
                    theme=active_theme,
                ),
                UI.Text(f"Local sample forecast · Refresh {tick + 1}", role="caption", color=0xD8FFFFFF, theme=active_theme),
                spacing=active_theme.space_2,
                theme=active_theme,
            ),
            Icon(icon, size=148, color=0xFFFFFFFF, label=condition, theme=active_theme),
            spacing=active_theme.space_4,
            theme=active_theme,
        ),
        color=active_theme.primary,
        padding=Insets.symmetric(horizontal=active_theme.space_6, vertical=active_theme.space_5),
        radius=active_theme.radius_large,
        theme=active_theme,
    )

    hourly_conditions = ("cloud-sun", "sun", "sun", "cloud-sun", "cloud", "cloud-rain")
    hourly = UI.Row(
        *[
            _forecast_card(
                active_theme,
                "Now" if index == 0 else f"{index + 10} AM",
                hourly_conditions[index],
                _temperature(base_temp + index % 3, model.unit.value),
                f"{index * 7}%",
            )
            for index in range(len(hourly_conditions))
        ],
        spacing=active_theme.space_2,
        theme=active_theme,
    )

    weekly = UI.Column(
        *[
            UI.Row(
                UI.Text(day, role="label", weight="semibold", theme=active_theme),
                Icon(day_icon, size=28, label=day_condition, theme=active_theme),
                UI.Text(day_condition, role="body-small", color=active_theme.muted, theme=active_theme),
                UI.Spacer(weight=1, theme=active_theme),
                UI.Text(f"{_temperature(day_high, model.unit.value)} / {_temperature(day_low, model.unit.value)}", role="label", theme=active_theme),
                spacing=active_theme.space_3,
                theme=active_theme,
            )
            for day, day_condition, day_icon, day_high, day_low in (
                ("Today", condition, icon, high, low),
                ("Monday", "Sunny", "sun", high + 1, low - 1),
                ("Tuesday", "Cloudy", "cloud", high - 1, low),
                ("Wednesday", "Light rain", "cloud-rain", high - 3, low - 1),
            )
        ],
        spacing=active_theme.space_2,
        theme=active_theme,
    )

    header = UI.Row(
        UI.Column(
            UI.Text("YUKTARA WEATHER", role="overline", color=active_theme.primary, weight="bold", theme=active_theme),
            UI.Text("Your day, at a glance", role="title-large", weight="semibold", theme=active_theme),
            spacing=2,
            theme=active_theme,
        ),
        UI.Spacer(weight=1, theme=active_theme),
        Badge(f"{city.upper()} · DEMO", variant="info", theme=active_theme),
        UI.Button("Refresh", variant="outline", icon="refresh-cw", on_click=refresh, theme=active_theme),
        UI.Button(f"°{model.unit.value}", variant="ghost", on_click=toggle_unit, theme=active_theme),
        UI.Button("Next city", variant="ghost", on_click=next_city, theme=active_theme),
        spacing=active_theme.space_3,
        theme=active_theme,
    )

    metrics = UI.Row(
        MetricCard("Humidity", f"{68 + tick}%", subtitle="Comfortable", theme=active_theme),
        MetricCard("Wind", f"{12 + model.city_index.value * 3} km/h", subtitle="Light breeze", theme=active_theme),
        MetricCard("UV index", f"{4 + tick % 2} / 10", delta="Moderate", delta_variant="warning", theme=active_theme),
        MetricCard("Visibility", "10 km", subtitle="Clear horizon", theme=active_theme),
        spacing=active_theme.space_3,
        theme=active_theme,
    )

    content = UI.Column(
        hero,
        metrics,
        Card(title="Hourly forecast", child=hourly, padding=Insets.all(active_theme.space_4), theme=active_theme),
        Card(title="Next 4 days", child=weekly, padding=Insets.all(active_theme.space_4), theme=active_theme),
        Banner("No active weather alerts", subtitle=f"Conditions are calm across {city}.", variant="success", icon="circle-check", theme=active_theme),
        spacing=active_theme.space_4,
        theme=active_theme,
    )
    scroll = ScrollView(child=content, axis="vertical", theme=active_theme).build()
    scroll.weight = 1
    app = UI.Column(header, scroll, spacing=active_theme.space_2, theme=active_theme)
    app.accessibility_role = "main"
    app.accessibility_label = "Yuktara Weather"
    return UI.Surface(
        app,
        color=active_theme.background,
        padding=Insets.symmetric(horizontal=active_theme.space_6, vertical=active_theme.space_4),
        theme=active_theme,
    )


def build_weather_app(theme: NativeTheme | None = None):
    """Return a standalone root for headless previews and tests."""
    return WeatherScreen(theme, model=WeatherViewModel())


class WeatherActivity(ComponentActivity):
    """Desktop activity that owns the weather ViewModel and composition."""

    def __init__(self) -> None:
        super().__init__(
            title="Yuktara Weather",
            theme=NativeTheme.light(),
            borderless=False,
            title_bar_mode="mica",
            title_bar_dark=False,
        )

    def build(self):
        return WeatherScreen(self.app.theme)


def main() -> None:
    WeatherActivity().run()


if __name__ == "__main__":
    main()
