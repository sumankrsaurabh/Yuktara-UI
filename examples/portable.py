"""One screen for desktop, browser, native Android and native iOS."""
from yuktara.ui import Button, Column, Text
from yuktara.ui.material3 import Checkbox, ScrollField, Switch, TextField
from compose.application import run_app
from compose.mobile import BindText, Increment
from compose.composition_local import LocalTheme


def screen():
    theme = LocalTheme.current
    result = Text("0", role="headline", theme=theme).build()
    greeting = Text("Hello", theme=theme).build()

    return Column(
        children=(
            Text("Yuktara", role="headline", theme=theme),
            Text("One Python screen across devices", theme=theme),
            Button("Add one", icon="plus", on_click=Increment(result), theme=theme),
            result,
            TextField(
                label="Your name",
                placeholder="Type here",
                width=280,
                on_change=BindText(greeting, "Hello "),
                theme=theme,
            ),
            greeting,
            ScrollField(
                value=1.5,
                mode="input",
                label="Amount",
                minimum=-100,
                maximum=100,
                theme=theme,
            ),
            Switch("Notifications", theme=theme),
            Checkbox("Remember choice", theme=theme),
        ),
        spacing=16,
        theme=theme,
    ).build()


if __name__ == "__main__":
    run_app(screen, title="Yuktara · Portable", width=420, height=540)
