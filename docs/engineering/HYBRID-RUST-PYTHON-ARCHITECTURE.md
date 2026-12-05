# Hybrid Runtime Architecture: Rust + Python

**Status:** Proposed architecture decision (ADR)  
**Target:** Yuktara UI 3.3 and later  
**Decision:** Keep Python as the public application and component language. Introduce Rust incrementally behind private, versioned native interfaces.  
**Priority:** Balanced memory safety, runtime integrity, performance, developer experience and maintainability.

## 1. Executive decision

Yuktara UI will use a hybrid architecture:

- **Python is the product-facing language.** Application developers and most library contributors continue to write Python.
- **Rust is the native runtime implementation language.** It is the preferred language for new low-level code where ownership, concurrency, predictable performance or memory safety matter.
- **SDL3 remains the window, input and platform integration layer.**
- **Skia remains the drawing engine during migration.** The existing Skia integration is retained until a Rust-side alternative proves compatibility and a measurable benefit.
- **The public Python API remains stable.** Native implementation details must not leak into normal application code.

This is an incremental migration, not a rewrite. Existing Python implementations remain the reference and fallback until each replacement passes correctness, compatibility, packaging and benchmark gates.

## 2. Goals and non-goals

### Goals

1. Reduce memory-safety risks in low-level runtime code.
2. Make thread ownership and UI mutation rules explicit and enforceable.
3. Improve performance only where profiling identifies a real bottleneck.
4. Preserve a straightforward Python API and a low-friction contributor workflow.
5. Support Windows, Linux and macOS with reproducible native builds.
6. Keep optional features optional; a basic Python installation should not unexpectedly require a Rust toolchain.
7. Make native failures diagnosable and prevent a native crash from being treated as an ordinary Python exception.

### Non-goals

- Rewriting every Python module in Rust.
- Replacing SDL3 or Skia merely to use Rust.
- Exposing Rust types as the public component API.
- Moving arbitrary user Python callbacks to worker threads.
- Promising that Rust eliminates all bugs, vulnerabilities or crashes.
- Changing public behavior without compatibility tests and migration notes.

## 3. Target architecture

```text
Application code and user extensions
              |
              v
Stable Python public API
  components / modifiers / themes / callbacks
              |
              v
Python integration and compatibility layer
  validation / adapters / lifecycle / Python callbacks
              |
       private native boundary
       PyO3 + narrow data types
              |
              v
Rust runtime core
  geometry / constraints / layout kernels
  immutable frame data / command queues
  scheduling primitives / validated state operations
              |
        explicit backend boundary
          /             \
         v               v
Existing Skia         SDL3 platform layer
integration           window / input / event pump
         \               /
          v             v
       retained tree painter and frame output
```

This is a logical target, not a claim that all boxes already exist in Rust. During early phases, the Python implementation remains authoritative for each subsystem.

### Responsibility boundaries

| Layer | Owns | Must not own |
|---|---|---|
| Public Python API | User-facing declarations, ergonomic defaults, Python callbacks | Raw GPU handles or unsafe native pointers |
| Python adapter | Conversion, validation, compatibility, exception translation | Duplicated layout or rendering algorithms |
| Rust core | Memory-safe algorithms, explicit ownership, bounded queues, CPU-side runtime work | Arbitrary Python object access from worker threads |
| Layout | Measurement and arrangement in logical units | Skia calls, SDL window operations |
| Painter | Draw order, clipping and traversal policy | Platform event pumping |
| Skia backend | Text and graphics operations, backend resources | Widget semantics |
| SDL3 platform | Windows, input events, display and lifecycle integration | Component layout policy |

The actual module placement must follow the repository's current package structure. Do not move modules solely to make the tree match this diagram.

## 4. Language and binding choices

### Rust

Use stable Rust for the native core. Keep unsafe Rust isolated in small, reviewed modules with documented invariants. Prefer safe standard-library types and established crates; do not add dependencies without reviewing maintenance, license, platform and security posture.

### Python binding

Use **PyO3** as the leading binding candidate for Rust-to-Python integration. Validate it with a small proof of concept before committing to it as a package-wide dependency.

The repository currently declares Python 3.10+ and has an optional `native-dev` extra containing nanobind and cibuildwheel. That existing setup is not proof of an established Rust binding. Do not silently repurpose or remove it. Compare PyO3 with the current packaging and compatibility requirements, then document the selected path.

### Data crossing the boundary

Prefer simple, owned values:

- integers and floating-point values with documented units;
- enums represented by stable integer or string values;
- immutable snapshots and compact arrays;
- explicit result/error structures;
- opaque handles only when lifetime and ownership are fully specified.

Avoid passing arbitrary Python objects into Rust worker threads. Avoid returning borrowed pointers into Rust-owned memory. Never expose raw GPU or platform pointers through the public Python API.

### Exceptions and errors

Translate expected native errors into documented Python exceptions at the adapter boundary. Include actionable context without leaking sensitive data. Do not catch and silently discard panics, memory corruption or process-level failures. A Rust panic must not cross the FFI boundary; use a deliberate panic strategy and convert recoverable panics only where the binding contract safely supports it.

## 5. Threading and lifecycle contract

The SDL event pump, window lifecycle, UI tree mutation and frame submission must have one clearly identified owner thread: the **UI thread**.

1. Python application callbacks and UI state mutations run on the UI thread unless a specific API explicitly documents otherwise.
2. Background work performs I/O or CPU work on bounded worker pools.
3. Worker results return as owned messages or immutable snapshots and are applied on the UI thread.
4. Rust worker threads must not call Python or retain Python references.
5. The Python GIL must be released only around Rust operations that do not access Python objects.
6. Renderer and GPU resources are created, used and destroyed on the thread/context required by their backend.
7. Shutdown closes dispatchers, rejects new work, invalidates stale task generations, drains or cancels queued work according to a documented policy, and releases graphics resources before the platform context is destroyed.
8. No widget should create its own unmanaged thread or timer.

The existing dispatcher implementation is the starting behavioral contract. Its semantics must be covered by tests before changing its implementation.

## 6. State, composition and layout migration boundaries

### Keep Python initially

Keep component declarations, user callbacks and composition entry points in Python during the first migration stages. These are highly coupled to Python callables, debugging and developer ergonomics. Moving them early would increase FFI complexity without a demonstrated performance benefit.

### Candidate Rust responsibilities

Evaluate these in order, one subsystem at a time:

1. Pure geometry and numeric kernels with clear inputs and outputs.
2. Constraint resolution and layout hot paths, if profiling shows they dominate frame time.
3. Event normalization and bounded internal queues, if event throughput or correctness warrants it.
4. Immutable frame snapshots and selected retained-tree operations, only after ownership semantics are stable.
5. State storage or scheduling primitives only if they can preserve observable Python behavior and lifecycle semantics.

Do not migrate a subsystem merely because it appears in this list. Each is a candidate, not a commitment.

### Layout invariants

- Layout calculations use logical pixels.
- Physical-pixel conversion occurs at the platform/rendering boundary.
- Constraints, percentage dimensions, intrinsic sizing, baseline behavior, rounding and overflow behavior must match the Python reference.
- Deterministic output is required for identical inputs.
- No backend-specific drawing calls enter the layout engine.

## 7. Graphics strategy: keep Skia and SDL3 stable first

The current project describes itself as a Python UI framework using SDL3 and Skia, with optional Python packages for these integrations. Preserve that working path while introducing Rust.

For the first Rust milestones:
- Rust computes CPU-side data and returns owned draw/layout results.
- Existing Skia drawing remains in place.
- SDL3 window creation and event pumping remain behind the current platform boundary.
- No duplicate GPU context or competing resource owner is introduced.

A future evaluation may compare the current Skia integration with `skia-safe` or another native path. That comparison must include text shaping, fonts, images, SVG, clipping, effects, high-DPI behavior, GPU context creation, device loss, resource destruction and all supported operating systems. Do not mix Python Skia and Rust Skia resource ownership without an explicit interoperability design.

## 8. Compatibility policy

The Python API is the compatibility contract.

- Preserve public imports, function signatures, defaults, exceptions and documented behavior.
- Keep existing constructors and modifiers working.
- Use adapters or private feature switches to select Python versus Rust implementations.
- Do not expose a Rust implementation choice to ordinary application developers.
- If a native extension is unavailable or unsupported, use the Python implementation when safe and practical.
- If fallback would conceal data corruption or a native runtime integrity failure, fail clearly instead of silently continuing.
- Deprecate public APIs through a documented period; do not remove them in the same change that introduces a replacement.
- Maintain compatibility tests for examples, component gallery and representative third-party-style application code.

Use a private runtime capability report for diagnostics, such as native module availability, version, enabled backend and fallback reason. Do not make unstable internal capability names public API.

## 9. Migration plan and exit gates

### Phase 0 — Baseline and architecture audit

**Deliverables**
- Inventory public APIs and supported Python/platform versions.
- Map runtime call paths, thread ownership and resource lifetimes.
- Identify current Python/native dependencies and packaging constraints.
- Add benchmark fixtures before optimizing.
- Capture current correctness, startup, memory and frame-time baselines.

**Exit gate**
- Reproducible baseline data on supported operating systems.
- Tests cover public API behavior, layout edge cases, dispatcher lifecycle and renderer contracts.
- No subsystem is selected for migration based only on intuition.

### Phase 1 — Rust toolchain and FFI proof of concept

**Deliverables**
- A small private Rust crate with pinned toolchain policy.
- One minimal PyO3 extension proof of concept, if the binding comparison selects PyO3.
- Wheel build proof for Windows, Linux and macOS.
- Explicit error conversion and thread-boundary demonstration.
- CI checks for formatting, linting, Rust tests and Python integration tests.

**Exit gate**
- Installable test wheels on all target platforms.
- Python 3.10+ compatibility verified or a documented version adjustment proposed.
- No mandatory Rust compiler required for end users installing prebuilt wheels.
- Native extension absence has a tested and documented fallback.

### Phase 2 — First production Rust kernel

**Candidate:** a pure, backend-independent geometry or numeric kernel selected by profiling.

**Deliverables**
- Python reference implementation retained.
- Rust implementation behind a private adapter.
- Differential/property tests comparing both implementations.
- Boundary, invalid-input and fuzz tests.
- Benchmark report including conversion overhead.

**Exit gate**
- Exact or explicitly tolerance-bounded parity.
- No public API changes.
- Measured end-to-end improvement, not just an isolated Rust microbenchmark.
- No unacceptable startup, memory or package-size regression.

### Phase 3 — Layout and runtime hot paths

Migrate only the measured hot path, potentially constraint resolution or selected measurement/arrangement operations.

**Deliverables**
- Differential layout tests for rows, columns, grids, wrapping, percentages, min/max constraints, baselines, adaptive variants and absolute positioning.
- Determinism and high-DPI tests.
- UI-thread and shutdown race tests.
- Performance and memory comparison on representative component-gallery screens.

**Exit gate**
- All layout invariants pass.
- No visible geometry regressions in screenshot/pixel tests within defined tolerances.
- Improvement meets the benchmark policy below.

### Phase 4 — Event and state infrastructure

Consider event normalization, bounded queues and selected state primitives only after the UI-thread contract is stable.

**Exit gate**
- Event ordering, cancellation, focus, pointer capture and keyboard/IME behavior remain compatible.
- Stale background results cannot mutate a disposed runtime.
- Stress tests show bounded memory and predictable shutdown.

### Phase 5 — Renderer evaluation (optional)

Compare keeping the existing Skia binding with a Rust-native Skia integration. This is a separate decision and must not block the Rust runtime core.

**Exit gate**
- Feature parity and visual fidelity across supported platforms.
- GPU resource ownership and lifecycle verified.
- No unacceptable regressions in startup, memory, rendering latency or packaging.
- Explicit architecture decision approved before replacing the existing renderer.

## 10. Benchmark policy — mandatory before replacement

Every candidate migration must be measured against the same baseline commit, machine class, OS, Python version, build mode and workload.

### Required workloads

- Cold application import and startup.
- Warm startup and first frame.
- Component-gallery initial layout and render.
- Repeated layout with unchanged inputs.
- State update and recomposition.
- Pointer and keyboard event throughput.
- Text measurement and shaping.
- Image-heavy and effect-heavy screens.
- Resize and high-DPI transitions.
- Idle and active memory use.
- Shutdown with pending background tasks.

### Required metrics

- p50, p95 and p99 operation/frame latency.
- Frame-time distribution and missed-frame rate.
- CPU time and peak/steady-state memory.
- Startup time and installed wheel size.
- FFI conversion and allocation overhead.
- Build time and CI complexity.
- Crash, hang and correctness rates.

Use repeated runs, warmups and confidence intervals. Record hardware and software environment. Avoid comparing different machines or debug builds against release builds.

### Decision thresholds

These are proposed engineering gates, not measured results:

- A performance-driven replacement should generally deliver at least **15% end-to-end improvement** in its target workload, with no material regression in other critical workloads.
- A critical regression greater than **5%** in startup, memory, frame latency or another agreed metric blocks rollout until explained and accepted.
- A memory-safety-driven replacement may proceed without a 15% speed gain only when it materially removes a documented high-risk unsafe boundary and stays within the agreed performance budget.
- Microbenchmark wins do not count if the full application path does not improve.
- If the result is inconclusive, keep the Python implementation.

The team may tighten or revise thresholds after Phase 0 establishes realistic baselines. Any revision must be recorded before evaluating the candidate, not changed afterward to justify a preferred result.

## 11. Security and runtime-integrity controls

- Keep unsafe Rust isolated; require code-owner review for unsafe blocks and FFI changes.
- Document the safety invariant beside each unsafe block.
- Use checked arithmetic and validate lengths, indices, dimensions and allocation sizes at boundaries.
- Bound worker pools and queues; define backpressure and cancellation behavior.
- Never trust serialized or Python-provided lengths when allocating native buffers.
- Avoid holding locks while invoking callbacks or crossing into Python.
- Audit dependencies, licenses and advisories; pin and update through reviewed changes.
- Generate reproducible release artifacts and retain build provenance.
- Run fuzz/property tests for parsers, geometry and FFI input conversion.
- Use platform-appropriate sanitizers and native crash diagnostics in CI where available.
- Treat GPU and SDL handles as thread/context-bound resources with explicit destruction order.
- Keep user data and exception messages out of diagnostic logs unless explicitly safe.

Rust prevents many classes of memory errors in safe code, but it does not eliminate logic flaws, deadlocks, denial of service, dependency vulnerabilities or bugs in unsafe code and foreign libraries.

## 12. Packaging and release model

- Publish prebuilt wheels for supported OS/architecture/Python combinations.
- Keep source builds documented for contributors.
- Separate runtime dependencies from development/build dependencies.
- Keep Rust toolchain and crate versions reproducible through lockfiles and CI policy.
- Test clean installation in isolated environments without a Rust compiler.
- Test the pure-Python fallback path independently.
- Do not claim a platform is supported until its native wheel and runtime tests pass.
- Include native extension version and build metadata in diagnostics.

## 13. Repository rollout and review rules

Use small pull requests with one migration concern each:

1. Baseline tests and benchmarks.
2. Rust workspace and toolchain/CI setup.
3. Binding proof of concept.
4. One pure kernel behind a private adapter.
5. Differential tests and benchmark evidence.
6. A later subsystem only after the previous gate passes.

Every migration PR must include:
- Problem statement and profiling evidence.
- Before/after benchmark report.
- API compatibility statement.
- Python fallback behavior.
- Supported platform/build matrix.
- Tests executed and results.
- Security/unsafe-code review notes.
- Rollback instructions.

Do not combine a broad documentation cleanup, a renderer rewrite and a runtime-language migration into one PR.

## 14. Immediate next actions

1. Complete the existing employee engineering handbook and architecture documentation.
2. Add a dedicated benchmark baseline suite without changing runtime behavior.
3. Audit public API surfaces, dispatcher lifecycle, renderer contracts and packaging.
4. Create a standalone Rust FFI proof-of-concept branch; do not add it to the default runtime yet.
5. Compare PyO3 packaging and compatibility against the current Python 3.10+ support.
6. Review results and approve Phase 1 only after the proof of concept builds on all target platforms.

## 15. Decision summary

**Adopt:** Python-first public API + private Rust runtime core.

**Retain initially:** existing Python composition, SDL3 platform integration and Skia renderer.

**Migrate first:** only a profiled, pure CPU-side kernel with low FFI complexity.

**Require:** differential correctness tests, platform wheel validation, security review and end-to-end benchmarks.

**Do not do:** full rewrite, public API breakage, unmeasured replacement or silent fallback after native integrity failures.
