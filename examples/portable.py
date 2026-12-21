"""One screen for desktop, browser, native Android and native iOS."""
from component import Button, Checkbox, NumberField, Switch, Text, TextField
from compose.application import run_app
from compose.mobile import BindText, Increment
from compose.composition_local import LocalTheme
from layout import Insets, LayoutNode


def screen():
    theme = LocalTheme.current
    result = Text("0", role="headline", theme=theme).build()
    greeting = Text("Hello", theme=theme).build()

    return LayoutNode.column(
        Text("Yuktara", role="headline", theme=theme).build(),
        Text("One Python screen across devices", theme=theme).build(),
        Button("Add one", icon="plus", on_click=Increment(result), theme=theme).build(),
        result,
        TextField(label="Your name", placeholder="Type here", width=280,
                  on_change=BindText(greeting, "Hello "), theme=theme).build(),
        greeting,
        NumberField(label="Amount", value="1.5", allow_negative=True, width=280, theme=theme).build(),
        Switch("Notifications", theme=theme).build(),
        Checkbox("Remember choice", theme=theme).build(),
        padding=Insets.all(20), spacing=16, background=theme.background,
    )


if __name__ == "__main__":
    run_app(screen, title="Yuktara · Portable", width=420, height=540)
