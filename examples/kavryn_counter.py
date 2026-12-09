"""Minimal Kavryn app: plain Python functions and a native window."""
from kavryn import Button, Column, Composable, KavrynTheme, Text, remember_state, run_app


@Composable
def Counter():
    count = remember_state(0)
    return Column(
        Text(f"Count: {count.value}", "title"),
        Button(
            "Increment",
            lambda _event: count.update(lambda value: value + 1),
        ),
        spacing=12,
        padding=24,
    )


if __name__ == "__main__":
    run_app(Counter, title="Kavryn Counter", theme=KavrynTheme())
