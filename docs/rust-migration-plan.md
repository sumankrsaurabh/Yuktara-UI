# Yuktara UI — Rust-native migration plan

**Status:** Foundation branch. Implementation is incremental and is not yet a replacement runtime.

## Objective

Move the framework runtime, public application API, components, tooling, tests, and packaging to Rust. The final application runtime must not require Python, a browser engine, WebView, or a Python interpreter. Preserve the current Python implementation as a historical reference until Rust reaches feature and visual parity.

## Repository baseline

The current main branch is Python-first (3.3.0.dev0) and contains a retained layout tree, measure/arrange layout, reactive state, composition/runtime, animation, a large component catalogue, semantic accessibility metadata, design tokens, SDL3 hosting, Skia CPU rendering, and an experimental SDL-owned OpenGL + Skia renderer. The migration must preserve these behaviors and test expectations rather than merely porting class names.

## Technology decision policy

No library is mandatory because it is already used by the Python implementation. Dependencies are adapters behind Yuktara-owned traits and contracts. Benchmark representative workloads before finalizing any backend.

| Concern | First evaluation | Alternatives / notes |
|---|---|---|
| Window and event loop | winit | SDL3 if its lifecycle or multimedia facilities materially improve our needs |
| GPU abstraction | wgpu | SDL3 GPU; keep renderer independent of the host |
| 2D drawing | Vello GPU | Vello CPU as software fallback; Skia and tiny-skia as comparison/adapters |
| Layout | Taffy | Retain custom algorithms where Taffy cannot reproduce current semantics |
| Text shaping/layout | cosmic-text | Evaluate Parley for advanced paragraph layout and editing |
| Font discovery | fontdb via text stack | Platform fallback adapter where needed |
| SVG | resvg | Isolated vector-resource adapter |
| Raster images | image | Platform decoders only where they add meaningful value |
| Accessibility | AccessKit | Platform adapters and action routing are release requirements |
| Diagnostics | tracing | Framework-owned frame/layout instrumentation |
| Serialization | serde | Only for stable public data/config formats |

### Renderer maturity rule

Do not make the compute-centric Vello renderer the only production renderer at the start. Its GPU-compute design has a higher hardware requirement and remains experimental. Evaluate Vello GPU for broad GPU compatibility and Vello CPU for deterministic software rendering. Keep Skia as a serious comparison option, especially for advanced effects, SVG, image filters, and text integration. Renderer capabilities must be explicit; unsupported operations must return a capability/error path, never silently render incorrectly.

### Windowing rule

Start with a winit spike because it is a Rust-native low-level window/input foundation with desktop platform coverage. Compare SDL3 against the exact requirements: multi-window lifecycle, IME/text input, clipboard, drag-and-drop, controllers/audio if needed, high-DPI, display changes, and event-loop ownership. Do not depend on both in the core runtime.

## Target Cargo workspace

- yuktara-core: IDs, geometry, colors, units, shared contracts.
- yuktara-layout: retained layout tree, measurement, arrangement, hit testing; Taffy adapter.
- yuktara-runtime: lifecycle, reconciliation, state, scheduler, event routing.
- yuktara-platform: windowing, display/DPI, input, clipboard, IME, drag-and-drop.
- yuktara-renderer: renderer contracts, scene recording, resources, CPU/GPU backends.
- yuktara-text: shaping, paragraphs, font fallback, selection, caret, IME.
- yuktara-animation: clocks, easing, springs, transitions, gestures.
- yuktara-theme: tokens, palettes, typography roles, shape/elevation.
- yuktara-accessibility: semantic tree, focus, actions, AccessKit adapters.
- yuktara-components: all current components and composition primitives.
- yuktara-icons: icon registry and vector assets.
- yuktara-preview and yuktara-devtools: live preview, inspector, hot reload, diagnostics.
- yuktara: final public facade and application runner.

## Migration rules

1. Freeze a behavior inventory from current docs, design tokens, component catalogue, public exports, and tests.
2. Port backend-neutral contracts first. Do not mix windowing, rendering, layout, and widget policy.
3. Keep logical coordinates separate from physical pixels. DPI changes must trigger correct re-layout and backing-surface resize without stretching.
4. Use deterministic headless tests for geometry, layout, state, event routing, theme resolution, and animation.
5. Create pixel-golden tests for renderer output and interaction-state snapshots.
6. Preserve documented component states, keyboard behavior, focus rules, pointer capture, scroll, overlays, text editing, and accessibility actions.
7. Validate English, Hindi/Devanagari, Arabic mixed-direction text, fallback fonts, emoji, IME composition, selection, and caret movement.
8. Add Windows, Linux (X11 and Wayland), and macOS CI/build coverage. Physical-device checks remain necessary for GPU, DPI, IME, clipboard, accessibility, and display hot-plug.
9. Keep old Python source untouched during migration. Do not remove Python packaging or change main until Rust parity gates pass and a separate cutover is approved.
10. Pin dependency versions only after compile, license, platform, and feature audits. Track upstream maturity and avoid experimental APIs in mandatory paths.

## Delivery gates

- G0 — Foundation: workspace, core primitives, license inventory, architecture decision record.
- G1 — Runtime skeleton: platform-independent tree, state/update loop, deterministic tests.
- G2 — Layout parity: flex/row/column/stack/grid/scroll/absolute/responsive/adaptive behavior.
- G3 — Rendering: CPU fallback, GPU backend, text/images/SVG/clipping/layers/effects.
- G4 — Platform: windows, multi-monitor DPI, input, keyboard, IME, clipboard, accessibility.
- G5 — Components: full catalogue and interaction/visual parity.
- G6 — Developer experience: component gallery, preview, hot reload, inspector, docs.
- G7 — Release: native packaging, CI matrix, benchmarks, security/license audit, migration/cutover.

## Current status

Only G0 has started on rust/migration-foundation. The initial core geometry crate is intentionally small and dependency-free. No renderer, window host, or feature parity is claimed yet.
