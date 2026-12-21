# Rendering and runtime

`run_app()` is the high-level entry point. `DesktopApp` owns the desktop window
and renderer host; `NativeRuntime` owns the retained tree, layout, input
dispatch, and lifecycle. SDL3 integration stays under `integrations`; Skia is
the default painter backend.

`RenderBackend` defines the drawing operations used by the tree painter.
Optional `TextMeasurerProvider` and `ResizableRenderBackend` protocols expose
renderer-matched measurement and resize support without requiring every
backend to implement them. Runtime construction accepts an explicit text
measurer for deterministic or custom layout.

The CPU renderer is the default. The OpenGL/Skia GPU path is opt-in and
experimental. Native integration behavior, IME, clipboard, and operating
system accessibility require platform-specific validation; semantic roles and
labels on layout nodes alone do not create native accessibility providers.
