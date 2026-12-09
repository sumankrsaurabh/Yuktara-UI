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
- yuktara-platform: normalized input, display, window lifecycle, IME and platform capability contracts.
- yuktara-host-* adapters: native windowing, display/DPI, clipboard, IME and drag-and-drop services.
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

G0 is in progress and G1 has an executable baseline on `rust/migration-foundation`.

Implemented Rust crates:
- `yuktara-core`: logical geometry, scale conversion and stable node IDs.
- `yuktara-layout`: initial retained tree, logical sizing, row/column flow, alignment, spacing, padding and absolute positioning.
- `yuktara-renderer`: backend-neutral scene commands, resource IDs, frame metrics, capability reporting and renderer trait.
- `yuktara-renderer-cpu`: deterministic software rasterization for rectangles, rounded rectangles, strokes, lines, nested rectangular clips and registered images; scale-aware sRGBA framebuffer, alpha compositing, scene preflight validation, bounded clip nesting and explicit unsupported-operation errors.
- `yuktara-runtime`: thread-safe observable state, cancellable subscriptions, keyed scheduler, UI-thread ownership, Compose-style remember slots, stable-ID reconciliation, hit testing, focus traversal, pointer capture, capture/target/bubble callback dispatch, watched-state invalidation, frame build/layout/paint submission, resize and shutdown.
- `yuktara-platform`: normalized mouse/touch/stylus/keyboard/scroll/text/IME events, display scale and safe-area metrics, lifecycle events and explicit host capability flags.
- `yuktara-host-winit`: first desktop window host using stable winit 0.30.13, exposing a shareable native window handle and worker-thread redraw proxy, translating mouse, touch, keyboard, text, scroll, focus, resize, DPI and IME events.

The CI workflow now runs cargo check, unit tests and Clippy on Windows, Linux and macOS. The initial three-OS workspace matrix passed before the latest event-dispatch changes; the newest changes are being revalidated. Remaining runtime work includes full composition scopes/effects, animation clocks, text integration, mobile/browser adapters, stylus-specific data, clipboard/dialog/accessibility services, multi-window management and a complete application runner. The Rust layout crate is not yet behavior-equivalent to the Python layout engine. The CPU renderer is a first software backend, not a production-quality GPU/text renderer. The current winit host is a desktop prototype, not a production release. No full component port or platform parity is claimed.

See [Rust runtime milestone](rust-runtime.md) for the implemented contracts and current limitations. See [ADR 0003](adr/0003-text-stack.md) for the proposed text-engine integration and its validation requirements. The Python implementation remains untouched and is still the functional reference.


## Multi-platform product strategy

Yuktara UI is designed as one shared Rust framework with platform-specific host and rendering adapters. Platform targets are first-class architectural requirements, but release support is staged.

### Target matrix

| Target | Initial strategy | Important platform work |
|---|---|---|
| Windows | Native desktop host | Window lifecycle, DPI, input, IME, clipboard, accessibility, packaging |
| Linux | Native desktop host | Wayland and X11, fractional scaling, input methods, accessibility, packaging |
| macOS | Native desktop host | Retina backing scale, keyboard conventions, IME, accessibility, app packaging |
| Android | Native Rust library hosted by Android app shell | JNI/Kotlin bridge, Activity lifecycle, touch, density, IME, permissions, Android accessibility, APK/AAB |
| iOS | Native Rust library hosted by iOS app shell | Swift/Objective-C bridge, UIKit lifecycle, touch, safe areas, keyboard, accessibility, signing |
| Web | Rust compiled to WebAssembly | Browser canvas/WebGPU or WebGL adapter, DOM integration for accessibility and text input, pointer/touch/keyboard, browser lifecycle |

### Shared core versus platform adapters

Keep the component model, layout semantics, state/recomposition, themes, animation model, text model, accessibility semantics, and renderer scene representation platform-independent wherever possible.

Implement narrow platform adapters for:
- Window/surface lifecycle and resize.
- Display density, scale, refresh-rate and safe-area information.
- Pointer, touch, stylus, keyboard, gamepad and focus.
- Clipboard, drag-and-drop, file dialogs and permissions.
- Text input, input method editor (IME), selection and accessibility bridges.
- GPU surface creation, presentation and context/device loss.
- App lifecycle, backgrounding, suspension and restoration.

A platform adapter may expose capabilities. Components must adapt to capabilities rather than assume every platform supports desktop hover, window resizing, filesystem access, or unrestricted background execution.

### Rendering strategy

Do not promise one identical low-level GPU backend on every target. Define a Yuktara renderer interface and portable scene/display-list format. Desktop and Android can evaluate wgpu/Vulkan/Metal/DX12 paths; Apple platforms may use Metal; web can use WebGPU with a WebGL2 fallback where justified. Keep a CPU/software fallback for tests and unsupported devices. Select the concrete backend after prototype and compatibility testing.

### Android and iOS integration

The Rust engine should be embeddable as a native library. Android applications may use a small Kotlin host for Activity, permissions, lifecycle, input and platform services. iOS applications may use a small Swift host for UIKit lifecycle, signing, permissions and platform services. These shells are platform integration layers, not separate UI frameworks; the shared Yuktara component and layout implementation remains Rust.

### Web integration

Compile the shared Rust core to WASM. Browser-specific glue may be TypeScript/JavaScript for canvas/surface creation, DOM accessibility, clipboard, file pickers and IME. This does not introduce a browser engine into desktop or mobile native apps. The web target must be treated as a browser-hosted platform, not as a native desktop renderer running unchanged.

### Release sequencing

1. First production milestone: Windows, Linux and macOS.
2. Next: Android prototype and device-input/accessibility validation.
3. Then: Web/WASM prototype and browser compatibility.
4. Then: iOS prototype and App Store packaging/signing validation.
5. Embedded targets only after a concrete device/use case justifies them.

The core architecture must not block any of these targets. However, no platform is considered supported until it has CI builds, automated tests, physical-device/browser validation, accessibility verification, packaging, and documented limitations.
