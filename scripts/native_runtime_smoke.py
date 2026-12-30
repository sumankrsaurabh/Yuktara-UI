"""Short real-window smoke test for the SDL3 + Skia runtime.

Run under a desktop session or a virtual X11 display after:
    yuktara-ui setup
"""
from yuktara.theme import dp
from yuktara.ui import Modifier

import ctypes
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from yuktara.ui import Button
from components.containers import column
from components.display import Label
from components.text_input import NumberField
from compose.runtime import NativeRuntime
from integrations import SDL3Window
from integrations import sdl3_events as sdl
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
    changes = []
    root = column(
        Label("Yuktara UI native runtime smoke test"),
        Label("SDL3 window + Skia CPU raster presentation"),
        NumberField("1.5", label="Amount", modifier=Modifier().width(dp(360)), on_change=changes.append),
        Button(lambda: None, "Rendered successfully"),
        spacing=14,
        padding=24,
    )
    runtime = NativeRuntime(lambda: root, renderer, width, height)
    text = ctypes.create_string_buffer(b"2.75")

    def exercise_input(stage):
        if stage != "resume" or changes:
            return
        window.start_text_input()
        push = window._bind("SDL_PushEvent", ctypes.c_bool, [ctypes.c_void_p])
        for event in (
            sdl._Keyboard(type=sdl.SDL_EVENT_KEY_DOWN, key=9, down=True),
            sdl._Keyboard(type=sdl.SDL_EVENT_KEY_DOWN, key=ord("a"), mod=64, down=True),
            sdl._TextInput(type=sdl.SDL_EVENT_TEXT_INPUT, text=ctypes.addressof(text)),
        ):
            buffer = ctypes.create_string_buffer(bytes(event), sdl.SDL_EVENT_SIZE)
            if not push(buffer):
                raise RuntimeError("SDL rejected a smoke test input event")

    window.run_runtime(
        runtime,
        lambda _app: renderer_frame(renderer, skia_module=skia),
        max_frames=3,
        on_lifecycle=exercise_input,
    )
    if changes != ["2.75"]:
        raise AssertionError(f"Unexpected numeric edits: {changes}")
    print("SDL3 + Skia native runtime smoke test passed.")


if __name__ == "__main__":
    main()
