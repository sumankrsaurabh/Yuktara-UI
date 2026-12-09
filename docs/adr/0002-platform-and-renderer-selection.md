# ADR 0002: Platform host and renderer selection

- Status: Accepted for the first desktop prototype; renderer remains open
- Date: 2026-12-09
- Scope: Rust migration branch only

## Context

Yuktara UI targets Windows, Linux, macOS first, with Android, iOS and Web planned. The shared runtime must not depend on a single window system or GPU API. The platform crate therefore owns normalized logical input and display contracts, while concrete hosts adapt native APIs into those contracts.

## Decision

### Window and event loop

Use **winit 0.30.13** as the first desktop-host prototype, behind a Yuktara-owned adapter. The initial `yuktara-host-winit` crate now creates a desktop window, exposes an `Arc<Window>` for renderer surface creation, and translates mouse, touch, keyboard, scroll, modifier, focus, resize, DPI and IME events into Yuktara-owned contracts. It is the current stable 0.30 release in the upstream documentation. Do not adopt winit 0.31 beta in the production path yet.

Keep SDL3 as a comparison candidate, not a required dependency. The current Rust SDL3 bindings are usable and expose SDL3, but their own docs report incomplete documentation coverage and ongoing migration work. Re-evaluate after a focused prototype measures IME, clipboard, drag/drop, multi-window lifecycle, high-DPI, Android/iOS/Web support and packaging.

### Rendering

Keep the renderer trait and scene representation independent of winit and SDL. The first executable backend is now `yuktara-renderer-cpu`, a deterministic software rasterizer for primitive geometry, rectangular clips and registered RGBA images. It establishes a headless reference path, not a final production renderer. Evaluate wgpu as the primary GPU abstraction because it is a safe Rust API with native Vulkan/Metal/D3D12/OpenGL backends and WebGPU/WebGL2 support on wasm.

Do not add wgpu to the shared core or platform contracts. Text shaping/rasterization remains unsupported in the CPU backend and must be supplied by the upcoming text subsystem. Add it only in a renderer adapter crate after validating the API, surface lifecycle, device-loss handling, software fallback, target support and build footprint.

The latest wgpu 31.0.1 documentation reports an MSRV of Rust 1.87, while this workspace currently declares Rust 1.86. Therefore, before adopting wgpu 31, either deliberately raise the workspace MSRV to 1.87 or select and validate a compatible earlier wgpu release. Do not silently create an MSRV mismatch.

### Cross-platform strategy

- Shared input, display and lifecycle contracts remain in `yuktara-platform`.
- The first concrete host is desktop winit.
- Mobile and Web adapters must implement the same contracts but may use platform-specific lifecycle and surface integration.
- Rendering remains a separate backend adapter; windowing and rendering can be independently replaced.
- A CPU renderer remains a required deterministic test/fallback path.

## Consequences

Positive:
- Runtime and components remain independent of windowing libraries.
- The first host uses a stable Rust-native API and avoids adopting an SDL3 binding whose documentation/migration work is still ongoing.
- Android, iOS and Web can reuse normalized runtime input contracts.
- GPU selection does not dictate windowing selection.

Trade-offs:
- Yuktara must maintain adapters and test platform-specific behavior itself.
- winit is intentionally low-level; clipboard, dialogs, accessibility and other services need separate adapters.
- A renderer prototype and a window-host prototype are required before final dependency lock-in.

## References

- winit 0.30.13: https://docs.rs/crate/winit/0.30.13
- winit event-loop model: https://docs.rs/winit/0.30.13/winit/event_loop/
- SDL3 Rust bindings: https://docs.rs/crate/sdl3/0.23.0
- wgpu 31.0.1: https://docs.rs/crate/wgpu/31.0.1
- wgpu cross-platform backends: https://wgpu.rs/doc/wgpu/

## Revisit when

Revisit after the first native window prototype runs on Windows and Linux, and after a separate Web/mobile feasibility build. Record startup time, binary size, event fidelity, IME behavior, surface recovery, multi-monitor DPI correctness and CI reliability.
