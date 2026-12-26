"""A compact screen that can be compiled to native mobile controls."""
import component as ui
from components.text_input import NumberField
from compose.application import run_app
from compose.mobile import BindText, Increment
from layout import LayoutNode


def screen():
    count = ui.Text("0").build()
    greeting = ui.Text("Hello").build()
    name = ui.TextField(
        value="Hello",
        label="Your name",
        on_change=BindText(greeting, "Hello "),
    ).build()
    children = (
        count,
        ui.Button("Increment", on_click=Increment(count, 1)).build(),
        greeting,
        name,
        ui.Switch(label="Notifications", checked=True).build(),
        ui.Checkbox(label="Remember me", checked=True).build(),
        NumberField(value="0", allow_negative=True).build(),
    )
    return LayoutNode.column(*children, spacing=12)


if __name__ == "__main__":
    run_app(screen, title="Portable sample")