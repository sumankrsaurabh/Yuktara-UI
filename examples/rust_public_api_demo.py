"""Small public-API app for exercising desktop Rust/Skia rendering.

Run with: python examples/rust_public_api_demo.py
"""

from compose.state import composable
from compose.composition_local import LocalWindow
from yuktara.ui import Button, Column, Row, Text
from yuktara.ui.lifecycle import remember_state
from yuktara.ui.window import AppWindow, set_content


@composable
def Demo():
    clicks = remember_state(0)
    viewport = remember_state((720, 420))
    window = LocalWindow.current

    def call_window(method_name, *args):
        def activate(_event=None):
            method = getattr(window, method_name, None)
            if callable(method):
                method(*args)
        return activate

    root = Column(
        children=(
            Text("Yuktara Rust renderer", role="headline"),
            Text(
                "Desktop SDL uses the Rust Skia renderer. "
                "Unicode samples: e\u0301  |  👩‍💻  |  🇺🇸  |  각"
            ),
            Text(f"Button clicks: {clicks.value}"),
            Text(
                f"Viewport: {viewport.value[0]} x {viewport.value[1]} "
                "(drag a window edge to test live resize)"
            ),
            Button(
                "Increment",
                on_click=lambda _event: clicks.update(lambda value: value + 1),
            ),
            Text("Window state test"),
            Row(
                children=(
                    Button("720 x 420", on_click=call_window("resize", 720, 420)),
                    Button("960 x 600", on_click=call_window("resize", 960, 600)),
                    Button("Minimize", on_click=call_window("minimize")),
                    Button("Maximize", on_click=call_window("toggle_maximize")),
                    Button("Fullscreen", on_click=call_window("toggle_fullscreen")),
                ),
            ).build(),
        ),
    ).build()
    root.on_viewport_resize = lambda width, height: viewport.update(
        lambda _size: (round(width), round(height))
    )
    return root


def main():
    window = AppWindow(title="Yuktara Rust public API demo", width=720, height=420)
    # Set to "opengl" to exercise the Rust Ganesh/GPU renderer.
    # window.renderer_backend = "opengl"
    set_content(window, Demo)
    window.run()


if __name__ == "__main__":
    main()
