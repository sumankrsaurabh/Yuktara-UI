"""Short real-window smoke test for the SDL3 + Skia runtime.

Run under a desktop session or a virtual X11 display after:
    yuktara-ui setup
"""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from component import Button, Label, TextField, column
from compose.runtime import NativeRuntime
from integrations import SDL3Window
from integrations import renderer_frame
from rendering import RenderSize, SkiaRenderer


def main() -> None:
    width, height = 640, 420
    renderer = SkiaRenderer(RenderSize(width, height))
    window = SDL3Window(
        "Yuktara UI — Native integration smoke",
        width,
        height,
        resizable=False,
    )
    skia = renderer._module()
    root = column(
        Label("Yuktara UI native runtime smoke test"),
        Label("SDL3 window + Skia CPU raster presentation"),
        TextField("", placeholder="IME-capable native text field", width=360, clipboard=window, text_input=window),
        Button("Rendered successfully"),
        spacing=14,
        padding=24,
    )
    runtime = NativeRuntime(lambda: root, renderer, width, height)
    window.run_runtime(
        runtime,
        lambda _app: renderer_frame(renderer, skia_module=skia),
        max_frames=3,
    )
    print("SDL3 + Skia native runtime smoke test passed.")


if __name__ == "__main__":
    main()
