"""Small public-API app for exercising desktop Rust/Skia rendering.

Run with: python examples/rust_public_api_demo.py
"""

from yuktara.app import AppWindow, LocalWindow, set_content
from yuktara.state import composable, remember_state
from yuktara.ui import Button, Column, Row, Text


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
        content=(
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
                lambda: clicks.update(lambda value: value + 1), "Increment",
            ),
            Text("Window state test"),
            Row(
                content=(
                    Button(call_window("resize", 720, 420), "720 x 420"),
                    Button(call_window("resize", 960, 600), "960 x 600"),
                    Button(call_window("minimize"), "Minimize"),
                    Button(call_window("toggle_maximize"), "Maximize"),
                    Button(call_window("toggle_fullscreen"), "Fullscreen"),
                ),
            ),
        ),
    )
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
