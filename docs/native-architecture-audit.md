# Native architecture audit

**Audit date:** 2026-11-29
**Scope:** repository implementation and release readiness for the stated
Yuktara UI 1.0 direction. This is an evidence-based baseline, not a claim that the
target architecture is already implemented.

## Executive assessment

The repository is a substantial experimental native UI framework, not yet a
production-ready GPU-first platform. Its Python component, reactive state,
animation, custom layout, SDL3 hosting, Skia raster drawing, text measurement,
and headless tests are real implementations. An opt-in SDL-owned OpenGL +
Skia framebuffer backend is now implemented and exercised on the development
Windows machine; cross-platform driver certification, dirty-region rendering,
native accessibility providers, and the complete production release matrix
remain open.

The codebase and distribution are named **Yuktara UI** (`yuktara_ui`,
`yuktara-ui`); this is the permanent project branding.

## Current architecture

| Area | Observed implementation | Assessment |
|---|---|---|
| Public API | Python widgets, composition API, retained `LayoutNode` tree | Existing API should remain stable |
| Runtime/state | UI-thread runtime, observable state, scheduler, recomposition and interaction dispatch | Functional foundation; define lifecycle and threading contracts for 1.0 |
| Animation | Internal easing, spring and decay manager plus frame-stepped composition clock | Correct direction; needs repeatable performance baselines |
| Platform | SDL3 loaded through ctypes; CPU windows use SDL renderer/streaming texture, GPU windows own an SDL OpenGL context | PySDL3 is not required by the active host |
| Renderer | `SkiaRenderer` uses CPU raster by default and can wrap the SDL OpenGL default framebuffer | Experimental OpenGL + Skia path is opt-in via `renderer_backend="opengl"`; CPU fallback remains default |
| Layout | Python measure/arrange engine with flex rows/columns, wrapping, grids, constraints and adaptive sizing | Keep as the framework engine; Yoga is a reference, Kiwi is not the selected core |
| Typography | Skia measurement/fallback; optional HarfBuzz shaping with explicit font files | Useful implementation; current bidi/run grouping is not full UAX #9 and needs complex-script validation |
| Images/SVG | Skia image decoding/caching and Skia SVG DOM rendering | Existing rendering works; Pillow/resvg adapters are not integrated |
| Design system | Token JSON and generator, theme, component catalog and gallery examples | Foundations are in progress; token adoption is not complete across all components |
| Accessibility | Backend-neutral semantic tree, focus and keyboard behavior | No UI Automation, NSAccessibility, AT-SPI or screen-reader bridge |
| Tests/CI | Pytest suite; CI test matrix for Windows, Linux, macOS and Python 3.10–3.15; Linux/Xvfb native smoke workflow | Strong unit baseline; live integration is Linux-only and no physical-device matrix |
| Packaging | Setuptools wheel; CI builds/installs a Linux wheel | No cibuildwheel matrix or verified native wheel distribution strategy |

## Release risks and blockers

### P0 — OpenGL + Skia GPU path needs cross-platform hardening

The default SDL host still creates an SDL renderer and presents CPU-produced
RGBA frames through a streaming texture. The opt-in OpenGL path creates an SDL
OpenGL context, wraps the default framebuffer with Skia, submits GPU work and
swaps buffers. Its hardware-acceleration capability follows the GL driver's
reported renderer, distinguishing known software rasterizers. This path has passed a three-frame
development-machine smoke test; it is not yet a cross-platform guarantee.

**Gate:** run the OpenGL + Skia smoke workflow on Linux/Xvfb and validate
physical Windows and macOS devices, framebuffer formats, synchronization,
resize, high-DPI behavior, context loss and resource cleanup. Keep CPU raster
and headless tests operational. Evaluate SDL3 GPU only after this Stage A
comparison.

### P0 — Accessibility semantics do not reach operating systems

The framework constructs semantic snapshots, but the snapshots are not
published to OS accessibility APIs. There is no screen-reader action routing
or live-region announcement bridge. This blocks an accessibility-complete
production claim and is separate from visual widget accessibility tests.

**Gate:** select a bridge strategy, implement role/name/state/action mapping,
and test Narrator/UI Automation, VoiceOver/NSAccessibility and Orca/AT-SPI on
their supported desktop environments.

### P1 — Invalidated renders still measure and paint the full tree

The SDL event loop presents only when the runtime render generation changes,
and window-exposed events explicitly request a redraw. This avoids repainting
and swapping an unchanged window on every event-poll iteration. When an
invalidation occurs, `NativeRuntime.render()` still measures the root, lays
out overlays, clears/paints the application tree, then paints overlays. There
is no dirty-region or subtree paint path yet.

**Gate:** record representative frame-time and allocation baselines first.
Then add dirty-subtree tracking and/or damage-region painting only where the
benchmarks show a benefit; compare output against full repaint goldens.

### P1 — Unicode and font behavior need production validation

HarfBuzz is optional and requires explicit matching font files; the current
direction handling groups directional runs and documents that it is not full
UAX #9. GDEF caret behavior, some line-break rules and IME cases remain
incomplete. Skia already supplies font rasterization; a separate FreeType
integration should have a defined role rather than duplicate font ownership.

**Gate:** test English and Hindi/Devanagari, Arabic mixed with numbers, emoji,
fallback fonts, selection, caret placement and IME composition using shipped
font resources and supported operating systems.

### P1 — Cross-platform release confidence is incomplete

Unit tests run on three hosted OS families, while the real-window integration
workflow runs Linux/Xvfb only. The package workflow builds and installs a
Linux wheel; it does not yet verify Windows/macOS wheels, SDL loading, GPU
drivers, display scaling across monitors, or native accessibility.

**Gate:** use cibuildwheel for supported wheel targets, add native smoke
coverage per desktop OS, and publish an explicit tested OS/Python/architecture
matrix. Treat physical GPU and assistive-technology checks as release gates.

## Technical debt and standards gaps

- The render protocol is an immediate drawing contract; it does not yet
  separate draw-command recording, resource lifetime, frame submission or
  GPU synchronization.
- No benchmark suite currently establishes the 60 Hz frame-time target,
  startup cost, memory growth, or regression thresholds. Runtime nanosecond
  diagnostics exist but are not a benchmark gate.
- The CI coverage job reports coverage but has no configured minimum threshold.
- Layout remains custom and intentionally lacks some advanced CSS/flex/grid
  behaviors; do not make CSS compatibility a release promise.
- Optional extras are integration tools, not evidence that a package is wired
  into runtime behavior. PySDL3, OpenGL bindings, Kiwi, Pillow, resvg-py,
  nanobind and cibuildwheel need explicit adapters or build workflows before
  they are described as active subsystems.
- Tracy integration is not present. Start with Python profiling and frame
  diagnostics; add a Tracy bridge only if cross-language/GPU timelines become
  necessary.
- Gallery, high-contrast mode, reduced-motion integration and component state
  coverage need a documented completeness matrix.

## CTO decisions and execution order

1. **Foundation:** preserve the existing public API; publish backend and
   lifecycle contracts; capture baseline tests, wheel behavior and performance
   diagnostics.
2. **Rendering Stage A:** harden the opt-in SDL3 + OpenGL + Skia GPU backend
   behind the renderer boundary. Do not make it the default until the
   three-desktop-OS gates above pass.
3. **Engine quality:** measure full-tree layout/paint cost, then target dirty
   invalidation, resource disposal, resize/DPI stability and profiling gates.
4. **Text and accessibility:** complete multilingual and IME validation and
   build real OS accessibility providers; these are production gates, not
   optional polish.
5. **Distribution:** configure reproducible cibuildwheel builds, test
   installation from built artifacts and maintain an explicit support matrix.
6. **Stage B:** compare SDL3 GPU only after Stage A is measurable. Keep wgpu as
   a separately justified alternative, not a second default backend.

## Verification snapshot

The initial architecture audit had **807 passing tests**. The GPU milestone
adds a three-frame OpenGL + Skia smoke test, including framebuffer snapshot
readback. Idle event-loop iterations now skip drawing/presentation and
window-exposed events request a fresh render. The full suite now has **812
passing tests**. The GPU smoke passed on the current Windows development
machine; the separate Linux/Xvfb CI job is configured but has not been run
from this workspace. This does not certify macOS, broader physical-device
behavior or OS accessibility providers.
