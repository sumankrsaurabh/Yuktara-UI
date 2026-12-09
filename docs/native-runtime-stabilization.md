# Yuktara UI 3.2 — runtime and retained-tree stabilization

This release hardens the retained tree and desktop lifecycle without changing
widget construction APIs.

## Complete retained-node reconciliation

The reconciler now derives its declarative copy list from `LayoutNode` dataclass
fields. New visual, accessibility, grid and callback fields are therefore
included automatically. Derived layout state is not copied. A reused node keeps
live accessibility focus and scroll offsets, and its cached text layout is
invalidated so the next measure pass rebuilds geometry from the updated text and
style configuration. The dispatcher retains identity across rebuilds; detached
nodes are removed from pointer capture, hover, touch-scroll and focus-history
collections.

Nodes that are removed from the tree are also pruned from pointer capture,
hover and touch-scroll state. A still-live dispatcher is updated to the new root,
so keyboard focus and active pointer capture survive compatible state-driven
rebuilds.

## UI-thread scheduling

A standalone `Scheduler` remains synchronous by default. When a
`NativeRuntime` starts, it binds its scheduler to the current UI thread. State
changes from that thread continue to rebuild synchronously. State changes from
worker threads are queued and must be applied on the UI thread with
`runtime.process_pending()`.

The runtime host calls `process_pending()` during its event loop. Applications
that own a custom event loop should do the same on each UI frame. State-bound
`apply` callbacks are also marshalled through the scheduler, so they do not run
on a worker thread before the component rebuild. Pending callbacks from a
cancelled binding are ignored after unmount. Calling `flush()`, rendering,
dispatching input, resizing or stopping from a non-owner thread raises
`RuntimeError` rather than invoking SDL/Skia on the wrong thread.

## Logical and backing-pixel sizes

Layout and pointer coordinates use logical window pixels. `SDL3Window.get_sizes()`
returns `(logical_size, pixel_size)` using `SDL_GetWindowSize` and
`SDL_GetWindowSizeInPixels`. `NativeRuntime` tracks both sizes and computes
independent X/Y scale factors. `RenderSize` carries an optional vertical scale
for surfaces where the pixel ratios differ slightly.

SDL touch positions and deltas arrive normalized by SDL3. The runtime converts
them to logical coordinates before hit-testing and dispatch. Mouse coordinates
remain in logical window pixels. `WINDOW_RESIZED` changes logical dimensions;
`WINDOW_PIXEL_SIZE_CHANGED` updates the backing surface dimensions.

## Connected SDL3 host

`SDL3Window.run_runtime(runtime, frame_provider)` provides a common lifecycle:

1. Open the SDL3 window and query logical and pixel dimensions.
2. Resize the runtime backing surface and mount the component tree.
3. Poll and decode SDL3 events, dispatching them to the runtime.
4. Flush queued cross-thread state changes and advance animation/overlay time.
5. Ask `frame_provider(runtime)` for an RGBA `PixelFrame` and present it.
6. Stop the runtime and close SDL3 resources on the opening thread.

The frame provider keeps pixel extraction injectable. For `SkiaRenderer`, use
`renderer_frame(renderer, skia_module=skia)` from
`yuktara_ui.native.platform.skia_bridge`.

```python
from yuktara_ui.native import NativeRuntime, RenderSize, SkiaRenderer
from yuktara_ui.native.platform import SDL3Window
from yuktara_ui.native.platform.skia_bridge import renderer_frame

renderer = SkiaRenderer(RenderSize(1100, 720))
skia = renderer._module()  # initialize the configured Skia binding
runtime = NativeRuntime(build_ui, renderer, 1100, 720)
window = SDL3Window("Yuktara UI", 1100, 720)
window.run_runtime(
    runtime,
    lambda app: renderer_frame(renderer, skia_module=skia),
)
```

## Current boundaries

This milestone has backend-injected regression coverage for lifecycle and event
routing. It does not certify real window creation, input, display scaling,
clipboard, file dialogs, font shaping or image decoding on every target OS.
The presentation path remains CPU-raster Skia uploaded to an SDL streaming
texture. GPU surfaces, native screen-reader bridges and mobile platform backends
remain future work. The 3.2 regression suite validates the backend-injected
lifecycle and coordinate contracts; it is not a substitute for real desktop
smoke tests on each supported OS and display-scaling configuration.


## Window resize and display-scale lifecycle

Use `SDL3Window.run_runtime(runtime, frame_provider)` as the standard desktop
host loop. It synchronizes logical UI size and backing pixel size at startup,
on window resize, on pixel-size changes, and when a window moves to a display
with a different content scale.

The framework uses device-independent UI units for layout, pointer hit testing
and component dimensions. The Skia surface uses the backing pixel dimensions.
The SDL host converts mouse coordinates and IME candidate-window rectangles
between the native window coordinate space and UI units. Touch input remains
normalized until NativeRuntime scales it against the current UI viewport.

Manual event loops must process window lifecycle events, not just dispatch
pointer and keyboard events. Prefer the standard host loop; if a custom host is
required, call `window.get_sizes()` / `window.sync_runtime_size(runtime)`
when window metrics change, pass events through `runtime.handle_event(event)`,
and advance time and process pending work on the UI thread.


The initial `SDL3Window(width, height)` request is interpreted in UI units.
On Windows/X11-style physical window coordinate systems, the host multiplies
the initial native window size by its UI coordinate scale. On macOS/Wayland
logical point systems the scale factor is normally 1. Moving the window to
another monitor causes a fresh size/pixel-density/display-scale query.


On Debian/Ubuntu systems, the automatic SDL3 source-build prerequisites include
`libxtst-dev` (XTest headers) in addition to the X11/Wayland, audio, graphics,
CMake and compiler development packages. Equivalent package names are included
for the supported Fedora, Arch, openSUSE and Alpine bootstrap paths.

## Active display metrics and refresh-synchronized presentation

`SDL3Window.get_display_metrics()` reports the monitor currently hosting
the window: display ID, current mode dimensions, pixel density and refresh rate
(including SDL's precise numerator/denominator when supplied). The values are
refreshed after display migration and scale-change events. Refresh rate is
diagnostic metadata; applications must not hard-code a 60 Hz timer or use it
as a substitute for the renderer's presentation clock.

`SDL3Window` requests renderer VSync by default (`vsync=1`). SDL3 synchronizes
presentation with vertical refresh where the selected backend supports it, so
60, 90, 120, 144 Hz and other supported display rates are handled by the
graphics backend rather than by a fixed sleep interval. Use `vsync=-1` to
request adaptive VSync, `vsync=0` to disable it, or a positive integer for
every-N-refresh synchronization. Unsupported requests fall back to
unsynchronized presentation; inspect `window.actual_vsync` to see the applied
setting. When VSync is active, the host does not add a redundant 1 ms sleep
after presenting.

## Quality and resize invariants

- Layout and hit testing remain in logical UI units.
- Skia raster dimensions are recreated from the actual SDL backing-pixel size,
  with independent X/Y scales. The framework does not enlarge a previous
  screenshot to fake a higher-resolution render.
- A window resize triggers a new layout pass and a newly sized Skia surface.
  A display-scale or monitor migration re-queries logical size, backing pixels,
  display density, display scale and active display metrics.
- SDL texture presentation uses aspect-fit letterboxing by default. It never
  stretches a frame to a different aspect ratio. The frame should already be
  rendered at the current window's backing-pixel dimensions; letterboxing is a
  safety behavior for transient or custom frame-provider mismatches.
- The current renderer remains CPU-raster Skia. VSync improves presentation
  pacing; it does not turn the renderer into a GPU renderer or guarantee a
  particular frame rate when rendering takes longer than the refresh interval.

Example:

```python
window = SDL3Window("Yuktara UI", 1280, 800, vsync=1)
window.run_runtime(runtime, frame_provider)
print(window.display_metrics)
print("Applied VSync:", window.actual_vsync)
```
