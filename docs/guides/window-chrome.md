# Custom window chrome

`AppWindow` can create borderless windows so an application can
use the full client area for its own title bar and controls. Keep the window
resizable (the default) to retain native edge resizing; SDL hit testing supplies
resize zones for borderless windows when the active SDL video backend supports
them.

```python
from yuktara.ui import Button, Column, Spacer, Text
from yuktara.ui.material3 import TopAppBar
from compose.composition_local import LocalWindow
from yuktara.ui.window import AppWindow, set_content


def screen():
    window = LocalWindow.current
    title_bar = TopAppBar(
        "Yuktara workspace",
        draggable=True,
        actions=(
            Button("Minimize", on_click=lambda _event=None: window.minimize()),
            Button("Maximize", on_click=lambda _event=None: window.toggle_maximize()),
            Button("Close", on_click=lambda _event=None: window.request_close()),
        ),
    )
    return Column(
        children=(title_bar, Text("Workspace content"), Spacer(flex=1)),
    ).build()


window = AppWindow(
    title="Yuktara workspace",
    borderless=True,
    resizable=True,
    min_width=640,
    min_height=400,
    window_corner_radius=12,
)
set_content(window, screen)
window.run()
```

For a complete dashboard example with a draggable app bar, component-based
window controls, a navigation rail, and content, run
`python examples/borderless_design.py`. Controls sit on the leading side on
macOS and on the trailing side on Windows and Linux, with component variants
selected per platform.

`TopAppBar` remains opt-in for dragging (`draggable=True`), so its action controls
continue to receive clicks without moving the window. `LocalWindow.current`
provides native operations such as `start_window_drag`, `minimize`,
`toggle_maximize`, and `request_close` while composing a native application.

`window_corner_radius=None` leaves the platform default unchanged. macOS applies
the requested radius to the native content view; Windows uses its native rounded
or square corner preference, so it cannot represent every numeric radius.
Platforms without a native window-corner API retain their system behavior.