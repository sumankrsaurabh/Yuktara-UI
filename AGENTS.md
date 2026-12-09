# Yuktara UI — AI Agent Engineering Guide

> **Canonical instructions for GitHub Copilot, Antigravity, and other coding agents.**
> Read this file before changing code. Then read the current architecture and milestone documents linked below.
>
> Repository: `sumankrsaurabh/Yuktara-UI`  
> Active Rust migration branch: `rust/migration-foundation`  
> Product owner: Yuktara Technologies

## 1. Mission

Build Yuktara UI as a production-grade, Rust-first, cross-platform UI framework.

The end-state framework must provide:
- A declarative, ergonomic Rust application/component API.
- A shared runtime, layout system, component model, design system, text system, animation system and accessibility semantics.
- High-quality GPU rendering with a deterministic CPU/software fallback.
- Native desktop support on Windows, Linux (X11 and Wayland) and macOS.
- Mobile support on Android and iOS, and a WebAssembly/Web target.
- Responsive layouts, correct high-DPI/multi-monitor behavior, high-refresh animation, keyboard/touch/stylus input, IME, clipboard and accessibility.
- A strong developer experience: component gallery, live preview, inspector, diagnostics, examples, tests and reliable packaging.

**Rust is the framework and application implementation language.** Thin Kotlin/Java, Swift/Objective-C and JavaScript/TypeScript host bridges may be used where the operating system or browser requires them. Such bridges must remain narrow platform integration layers; do not move components, layout policy, composition, state management or application business logic out of Rust.

## 2. First read these documents

Before implementation, inspect the current versions of:

1. `README.md` — user-facing project entry point.
2. `ARCHITECTURE.md` — current architecture overview.
3. `DEVELOPMENT_LOG.md` — implemented features and known limitations.
4. `docs/rust-migration-plan.md` — migration goals, gates and current status.
5. `docs/rust-runtime.md` — runtime contracts and limitations.
6. `docs/adr/0002-platform-and-renderer-selection.md` — platform host and renderer decisions.
7. `docs/adr/0003-text-stack.md` — proposed text engine; not yet a completed integration.
8. The relevant crate source, tests and Cargo manifests for the task.

Do not treat an old design note, release note, proposal, ADR, issue, or TODO as proof that a feature is implemented. Confirm behavior in current source and tests.

## 3. Current Rust workspace

The active workspace is defined in the root `Cargo.toml`.

| Crate | Responsibility | Must not own |
|---|---|---|
| `yuktara-core` | Shared IDs, geometry, dimensions, units and foundational value types | OS APIs, GPU APIs, widgets |
| `yuktara-layout` | Retained layout nodes, measurement, arrangement, sizing, positioning and hit testing | Window creation, drawing backend, application policy |
| `yuktara-renderer` | Backend-neutral scene/display-list, resources, frame metrics, capabilities and renderer trait | Event loop, OS window, component state |
| `yuktara-renderer-cpu` | Deterministic software rasterization and reference output | Platform event loop, public widget API |
| `yuktara-runtime` | Composition, reconciliation, state, scheduler, event routing/dispatch, focus and frame orchestration | Direct dependency on a particular OS host or GPU |
| `yuktara-platform` | Normalized input, display, lifecycle, IME and capability contracts | Concrete OS calls, window or GPU implementation |
| `yuktara-host-winit` | First desktop host; adapts winit events/window lifecycle to Yuktara contracts | Shared runtime policy, widget/layout implementation |

### Target architecture (add modules only when implementation is ready)

The intended modular direction is:

```text
yuktara-ui/
├── Cargo.toml
├── README.md
├── ARCHITECTURE.md
├── DEVELOPMENT_LOG.md
├── AGENTS.md
├── crates/
│   ├── yuktara-core/
│   ├── yuktara-layout/
│   ├── yuktara-runtime/
│   ├── yuktara-platform/
│   ├── yuktara-host-winit/       # desktop adapter
│   ├── yuktara-host-android/     # future Android bridge
│   ├── yuktara-host-ios/         # future iOS bridge
│   ├── yuktara-host-web/         # future browser/WASM bridge
│   ├── yuktara-renderer/         # backend-neutral contract
│   ├── yuktara-renderer-cpu/
│   ├── yuktara-renderer-wgpu/    # future GPU adapter; not yet a workspace guarantee
│   ├── yuktara-text/             # future shaping, paragraphs, fonts and editing
│   ├── yuktara-animation/        # future clock, easing, springs and transitions
│   ├── yuktara-theme/            # future tokens, palettes and typography roles
│   ├── yuktara-accessibility/    # future semantic tree and native adapters
│   ├── yuktara-components/       # future complete component catalogue
│   ├── yuktara-icons/            # future icon registry/assets
│   ├── yuktara-preview/          # future preview tooling
│   ├── yuktara-devtools/         # future inspector and diagnostics
│   └── yuktara/                  # future public facade/application runner
├── examples/
├── tests/
├── benches/
└── docs/
    ├── adr/
    └── releases/
```

This is a **target architecture, not a claim that every listed crate exists**. Do not create empty placeholder crates just to match this diagram. Add a crate when there is a real contract, implementation, tests and a clear owner.

## 4. Non-negotiable architecture rules

### 4.1 Dependency direction

Use a one-way dependency graph. Lower-level contracts must not depend on higher-level implementation crates.

Expected direction:

```text
                 yuktara (public facade)
                         |
                  components / devtools
                         |
                       runtime
                    /    |     \
                layout  text  animation
                    \    |     /
                     core + theme
                         |
             platform contracts / renderer contracts
                    /                 \
            host adapters         renderer adapters
                                  /           \
                                CPU           GPU
```

The exact Cargo edges may differ where a clean interface requires it, but avoid cycles. In particular:
- `yuktara-core` must stay small and platform-independent.
- `yuktara-runtime` must not import winit, SDL, wgpu, Skia or OS-specific types.
- `yuktara-platform` contains Yuktara-owned contracts, not native implementation.
- `yuktara-renderer` contains backend-neutral draw commands and resources.
- A host provides a native window/surface; a renderer creates/presents graphics on it. Keep these replaceable independently.
- Components describe behavior and produce layout/scene output; they do not call native drawing APIs directly.

### 4.2 Platform independence

- Keep layout and pointer coordinates in logical pixels (DIP/points).
- Convert to physical pixels at surface/raster boundaries only.
- A display scale change must update layout metrics and backing-surface size; never stretch a stale framebuffer to fake correct DPI.
- Do not assume hover, resizable windows, filesystem access, clipboard, background execution, or a desktop keyboard exists on every platform.
- Model platform features with explicit capability contracts and graceful fallbacks.
- Support Linux X11 and Wayland; do not treat one as proof of the other.
- Keep Android/iOS lifecycle, safe areas, density, touch, IME and accessibility in scope from the beginning.

### 4.3 Rendering

- The scene/display-list is backend-neutral and ordered.
- Keep a deterministic CPU renderer for headless tests and fallback.
- GPU rendering is a separate adapter. Do not couple GPU device types to components or runtime.
- Report capabilities explicitly. Never silently ignore unsupported operations or render incorrect approximations without a documented fallback.
- Validate untrusted or malformed scene/resource input before mutating the framebuffer or submitting work.
- Bound memory allocations, dimensions, clip nesting, caches and resource lifetimes.
- Define alpha/color-space semantics consistently. Do not mix linear and sRGB values without explicit conversion.
- Surface/device loss, resize, suspend/resume and presentation errors must have explicit handling.

### 4.4 Layout and retained tree

- Preserve stable node identity and deterministic reconciliation.
- Keep measurement and arrangement separate.
- Respect min/max constraints, intrinsic sizing, padding, spacing, alignment, clipping and z-order.
- Implement scroll, overlay, grid, wrapping, absolute positioning and responsive behavior with explicit tests.
- Hit testing must agree with rendered geometry, clipping and stacking order.
- Do not replace existing layout semantics with a dependency unless parity tests demonstrate equivalence.

### 4.5 Runtime, state and events

- UI tree mutation and rendering are owned by the UI thread.
- Worker-thread updates must schedule/coalesce work; they must not mutate UI nodes or renderer state directly.
- Avoid holding state locks while invoking subscribers or user callbacks.
- Subscriptions, event handlers, tasks and effects need explicit cancellation/disposal lifetimes.
- Stable keys/IDs are required for retained state; positional identity alone is not sufficient for conditional/reordered content in the final composition API.
- Event routing must define capture, target and bubble phases, propagation cancellation, default prevention, pointer capture and focus behavior.
- Keyboard navigation and focus traversal must be testable without a real window.
- Text input and IME composition are not the same as key events; preserve both pathways.

### 4.6 Text and internationalization

Text is a core framework subsystem, not a renderer-only feature.

Required validation includes:
- English/Latin, Hindi/Devanagari conjuncts and matras, Arabic bidirectional mixed text, combining marks and emoji.
- Font fallback, missing-glyph reporting, ligatures and variable font selection.
- Paragraph wrapping, line breaking, alignment, selection, caret movement and hit testing.
- IME preedit/commit, copy/paste and platform text input.
- Logical-pixel layout and scale-aware glyph caches.

Read ADR 0003 before selecting/integrating an engine. It is a proposal and must be validated against the actual workspace MSRV, target support, licensing and APIs. Do not expose a third-party text engine's internal types in the public Yuktara API.

### 4.7 Accessibility

Accessibility is a release requirement, not a decorative enhancement.
- Every interactive component needs semantic role, label/value/state, focusability and actions as appropriate.
- Keep semantic tree identity aligned with retained UI node identity.
- Map platform accessibility actions back into the same runtime event/action model.
- Test keyboard-only use, focus visibility, reduced motion, contrast and screen-reader navigation.
- Do not claim native accessibility is complete until verified with actual platform APIs and assistive technology.

## 5. Dependency policy

No dependency is mandatory because it appears in the Python implementation or an old document. Evaluate every dependency for:
1. Current stable version and API maturity.
2. License and transitive dependency licenses.
3. MSRV compatibility with the workspace.
4. Windows, Linux, macOS, Android, iOS and Web/WASM support as applicable.
5. Build footprint, compile time, binary size and runtime performance.
6. Maintenance health, security advisories and upgrade path.
7. Whether it can be isolated behind a Yuktara-owned adapter.

Current important compatibility notes:
- Root workspace declares Rust 1.86.
- ADR 0002 notes wgpu 31 requires Rust 1.87; do not add it without deliberately changing and testing the workspace MSRV or selecting a compatible release.
- ADR 0003 notes cosmic-text 0.19 requires Rust 1.89; do not integrate it under the current MSRV without a deliberate upgrade.
- winit 0.30 is the current first desktop host prototype; keep winit types inside `yuktara-host-winit`.
- Keep SDL3, Skia, Vello, Taffy, Parley and other candidates behind evaluation/adapter boundaries until there is a documented decision and passing integration tests.

When changing a dependency, update the relevant Cargo manifest/lockfile, ADR, platform CI and license inventory. Never make a major dependency or MSRV upgrade silently.

## 6. Rust implementation standards

- Follow the workspace edition and lint configuration.
- Keep `unsafe_code = forbid`; do not weaken it to work around an implementation issue.
- Document public types and methods. Public APIs should have examples where useful.
- Prefer explicit error enums and `Result`; do not panic for recoverable user/platform input.
- Avoid `unwrap()` and `expect()` in production paths. In tests, use them when they improve clarity.
- Avoid unnecessary allocations in frame/layout/input hot paths; measure before optimizing.
- Avoid global mutable state and hidden singletons.
- Keep modules focused and APIs small.
- Use typed IDs rather than raw integers where identity domains differ.
- Avoid boolean parameter soup; use named option/config structs for complex APIs.
- Do not use platform-specific cfg branches throughout shared logic; isolate them in adapters.
- Add tests for every behavior change, including failure and boundary cases.
- Update docs and examples when public behavior changes.

## 7. How to implement a task

For every task, follow this sequence:

1. **Orient:** check current branch, working tree and recent commits. Never assume the branch or file content from a previous prompt is unchanged.
2. **Read:** inspect relevant crate source, tests, manifests and architecture docs.
3. **Define:** state the intended behavior, ownership boundary, public API impact and failure modes before broad changes.
4. **Plan small:** prefer a vertical slice with one owner crate, tests and docs over sweeping rewrites.
5. **Implement:** make the smallest coherent change. Preserve existing public behavior unless a deliberate migration is documented.
6. **Test:** run focused tests first, then workspace checks.
7. **Review:** inspect the final diff for API leakage, dependency cycles, platform assumptions, unsafe code, unbounded allocation and missing tests.
8. **Document:** update the relevant docs/ADR and known limitations.
9. **Verify:** report exact commands and outcomes. Separate local test results from CI results.
10. **Handoff:** summarize files changed, behavior added, tests run, known gaps and the next dependency.

Do not claim a feature is production-ready merely because it compiles. Production readiness requires behavior tests, platform integration, performance, accessibility, failure handling, documentation and release packaging appropriate to the feature.

## 8. Required verification

Run from the repository root:

```bash
cargo fmt --all -- --check
cargo check --workspace --all-targets
cargo test --workspace --all-targets
cargo clippy --workspace --all-targets
```

If formatting currently fails due to pre-existing files, identify whether the changed files are formatted and report the baseline failure; do not silently reformat the entire historical codebase.

For host/renderer changes, also run relevant platform-specific checks and manual validation:
- Windows: window creation, scaling, keyboard, IME, resize and close.
- Linux: X11 and Wayland, fractional scaling, input method and focus.
- macOS: Retina scale, keyboard conventions, IME and app lifecycle.
- Mobile: lifecycle suspend/resume, safe areas, touch, density, IME and accessibility.
- Web: browser lifecycle, pointer/touch/keyboard, text input and accessibility DOM bridge.

The CI matrix should cover Windows, Linux and macOS for shared Rust code. Add mobile/WASM compile jobs when those adapters exist. Physical-device testing is still required for platform APIs that hosted CI cannot faithfully validate.

## 9. Migration and branch safety

- The Python implementation on `main` is the historical functional reference until parity and cutover approval.
- Do not delete, rewrite or mass-format the Python implementation as part of Rust migration.
- Do not merge `rust/migration-foundation` into `main` without explicit owner approval and a documented parity review.
- Do not force-push, rewrite shared history, delete branches, or make destructive repository changes without explicit approval.
- Do not publish packages/releases, change licensing, incur paid services or make external commitments without approval.
- Keep migration work isolated to the Rust branch unless the owner directs otherwise.

## 10. Current gaps — do not misrepresent them

The Rust branch is an incremental foundation, not yet a complete replacement for the Python framework. Confirm the latest source/CI before describing status. Known remaining work includes:
- Full parity with the Python layout engine and complete component catalogue.
- Production GPU renderer and robust surface/device recovery.
- Complete declarative public API and keyed composition scopes/effects.
- Full animation clock/gesture/transition system.
- Text shaping, font management, paragraph layout, glyph caching/rasterization and editor interactions.
- Native accessibility bridges and end-to-end assistive-technology validation.
- Clipboard, dialogs, file drop, multi-window support and complete platform services.
- Android, iOS and Web host adapters and real device/browser validation.
- Component gallery, live preview, hot reload, inspector and final application runner.
- Benchmarks, packaging, release automation and migration/cutover gates.

Do not create placeholder implementations that return success while doing nothing. If a feature is not supported, return an explicit capability/error and document the limitation.

## 11. Definition of done

A change is complete only when:
- It lives in the correct crate and respects dependency direction.
- Public contracts are documented and platform-neutral where intended.
- Tests cover success, errors, boundary conditions and relevant platform behavior.
- Workspace check/test/Clippy and applicable CI pass, or failures are clearly recorded.
- No unrelated files or legacy implementation were changed.
- Documentation and architecture status are accurate.
- The final report says what is implemented, what is not, and what remains.

**Default engineering principle:** build Yuktara-owned abstractions around stable, testable contracts; use third-party libraries as replaceable implementation details; preserve cross-platform behavior and verify it rather than assuming it.
