"""A compact screen that can be compiled to native mobile controls."""
import component as ui
from yuktara.ui import Arrangement
from components.text_input import NumberField
from compose.application import run_app
from compose.mobile import BindText, Increment


def screen():
    count = ui.Text("0")
    greeting = ui.Text("Hello")
    name = ui.TextField(
        value="Hello",
        label="Your name",
        on_value_change=BindText(greeting, "Hello "),
    )
    children = (
        count,
        ui.Button(Increment(count, 1), "Increment"),
        greeting,
        name,
        ui.Switch(label="Notifications", checked=True),
        ui.Checkbox(label="Remember me", checked=True),
        NumberField(value="0", allow_negative=True).build(),
    )
    return ui.Column(*children, verticalArrangement=Arrangement.spacedBy("12dp"))


if __name__ == "__main__":
    run_app(screen, title="Portable sample")