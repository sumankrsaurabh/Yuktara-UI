# Native technology stack and architecture decisions

Yuktara UI is a Python-first native framework. It does not render through a
browser, WebView, Qt, or HTML/CSS. This page maps recommended libraries to the
existing implementation and records the selected architecture.

## Architecture map

| Layer | Current implementation | Decision and status |
|---|---|---|
| Public API and components | `native/widgets/`, `compose/`, `reactivity/` | Keep framework policy in Python; implemented |
| Window and events | `native/platform/sdl3.py`, `sdl3_events.py` | SDL3 remains the platform owner. Current host uses the C ABI through ctypes; PySDL3 is optional for evaluating a typed binding |
| Rendering API | `native/rendering/backend.py`, `tree_painter.py` | Backend-neutral `RenderBackend` protocol; implemented |
| 2D renderer | `native/rendering/renderer.py` | Skia CPU raster backend remains the reliable fallback; implemented |
| GPU | SDL streaming-texture presentation by default | Experimental SDL-owned OpenGL + Skia framebuffer backend; CPU remains the default |
| Future GPU | None | Evaluate SDL3 GPU after Stage A; wgpu remains an isolated alternative prototype |
| Layout | `native/layout/engine.py` | Keep the custom Python measure/arrange engine; use Yoga as a reference, not a dependency |
| Text | `native/text/`, `native/core/typography.py` | HarfBuzz and Skia shaping/measurement; FreeType integration and complex bidi/fallback need further validation |
| Images and SVG | `SkiaRenderer.draw_image()` and `draw_svg()` | Existing Skia paths; Pillow processing and resvg integration are not yet exposed |
| Animation and state | `native/animations.py`, `compose/`, `reactivity/` | Keep framework-owned systems; implemented |
| Native acceleration | Python core | Use nanobind selectively, only for profiled hot paths with Python fallbacks |
| Platform scope | Desktop runtime | Windows, Linux and macOS first; mobile/embedded require separate decisions and validation |

## Final decisions

1. **GPU architecture:** OpenGL + Skia is the initial GPU implementation
   target. SDL3 owns the window and OpenGL context; CPU Skia remains the
   default and fallback. An opt-in experimental path wraps SDL's default
   framebuffer with Skia. It still requires Windows/Linux/macOS and driver
   validation before it can be treated as production-ready. SDL3 GPU is a
   future evaluation, not a parallel primary backend.
2. **Alternative GPU:** wgpu is an isolated comparison prototype, not a
   dependency of the default/full stack and not enabled beside OpenGL.
3. **Native performance:** preserve the Python public API and implement core
   policy in Python. Add nanobind extensions only where profiling proves a
   bottleneck; retain a tested Python implementation.
4. **Platforms:** production target is desktop Windows, Linux and macOS.
   Android, iOS and embedded platforms are explicitly out of current scope.

The rendering boundary is the `RenderBackend` protocol. It defines the common
immediate drawing contract and exposes `RendererCapabilities`; optional
operations are discovered independently so a backend can provide a useful
subset. `SkiaRenderer` reports `skia-cpu` by default and changes to
`skia-opengl` only after a Skia GPU context and framebuffer surface are created.
Its `hardware_accelerated` flag follows the active GL renderer, not merely the
presence of an OpenGL context.

`python -m yuktara_ui doctor` reports the active renderer and checks optional
integration packages. A successful dependency check is not a GPU capability
check; the OpenGL + Skia path remains experimental.

## Optional dependency groups

Install the selected toolchain with:

```bash
python -m pip install "yuktara-ui[full]"
```

Extras are `native`, `platform`, `gpu` (Skia dependency for the OpenGL backend),
`gpu-sdl3` (future SDL3 GPU evaluation), `gpu-wgpu` (separate alternative),
`layout`, `imaging`, `shaping`, `svg`,
`content`, `dev`, `native-dev`, `profiling`, and `gallery`.
`[full]` contains the current runtime stack and baseline developer tools, not
alternative backends or native-build tools. The `[gpu]` extra pins Skia for
the experimental OpenGL path; Kiwi, NumPy, FontTools,
Mistune, nanobind, cibuildwheel, and wgpu are separately selected extras.
Installing an extra makes packages available; it does not change the active
renderer, window host, layout engine or component behavior.

Skia remains the default font rasterizer. `freetype-py`, Kiwi, NumPy, FontTools,
Pillow, resvg-py and Mistune are optional and must not be imported by the core
runtime unless an adapter explicitly needs them. PySDL3 is an evaluation
option; the current ctypes host remains authoritative until the binding matches
its required lifecycle and event behavior.

## Production gates

- Validate SDL3-owned OpenGL context and Skia GPU rendering on Windows, Linux
  and macOS; verify framebuffer wrapping, synchronization, resize, presentation
  and device loss. Retain headless CPU raster tests.
- Evaluate SDL3 GPU only after Stage A; compare an isolated wgpu prototype
  only if a concrete requirement remains unmet.
- Add backend conformance and deterministic pixel tests before shipping a
  second renderer.
- Validate complex shaping, fallback fonts, mixed-direction text and editing
  with representative scripts and bundled fonts.
- Add explicit tests before adopting Kiwi, resvg-py, Markdown, or pixel-array
  adapters in core widgets.
- Profile frame-time and memory on reference machines. Use nanobind only for
  measured hot paths; build supported wheels with cibuildwheel.
- Do not infer platform support, accessibility compliance or acceleration from
  dependency installation alone.
