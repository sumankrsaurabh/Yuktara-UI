# Yuktara Framework 2.0 — Repository Audit

> **Implementation update (2026-12-14):** This file records the Phase 0
> baseline. Since that audit, nested composition scopes, derived state, scope
> effects, Activity/ViewModel, navigation/saved-state, component-wide modifier
> application, renderer measurement/resize capabilities, and public API guides
> have been added. Consult [`docs/README.md`](README.md) and the
> [public API plan](architecture/PUBLIC_API_PLAN.md) for current contracts and
> remaining migration work.

**Audit date:** 2026-12-13  
**Audited package version:** `3.3.0.dev0`  
**Scope:** Current working tree, architecture-critical paths, public API surfaces,
test/documentation setup, examples, and available benchmark tooling.

This is a Phase 0 architecture audit, not a line-by-line correctness review of
all component implementations. The worktree was already dirty at audit start;
benchmark results below describe that worktree, not a clean commit. No framework
implementation files were changed for this audit.

## Executive summary

Yuktara already has substantial framework infrastructure and should be evolved
incrementally, not rewritten. The retained layout engine, native runtime,
reactive state primitives, modifier chain, semantic model, design tokens, and
Skia/SDL3 integration provide a useful base. The current architecture is
closer to a retained-mode native UI toolkit with partial Compose-inspired
composition than to the complete declarative/reactive framework described in
the 2.0 specification.

The first blocker was reproducibility: at audit start this checkout had no
`tests/` tree, no tracked `.github/workflows/` files, and no tracked subsystem
documentation. The initial `python -m pytest -q` therefore exited with code 5.
This work has since added a twelve-test pure-Python regression baseline and a
three-platform CI workflow; these establish a starting point, not
comprehensive 2.0 coverage.
Historical test and CI results in `DEVELOPMENT_LOG.md` remain unreproducible
from this checkout. README links have been reconciled; the development
register's historical references to absent guides and examples are identified
in its current-status note.

The recommended approach is to extend the initial test/CI baseline, settle the
public API and ownership boundaries, then deepen composition/state/lifecycle
support. Preserve the existing Skia renderer and layout engine unless measured
tests identify a specific reason to replace an internal contract.

## Repository inventory

- 101 Python source files across `component`, `compose`, `core`, `dependencies`,
  `integrations`, `layout`, `reactivity`, `rendering`, `text`, and `themes`.
- Four checked-in examples and six benchmark/smoke/profile scripts.
- Package metadata targets Python 3.10+ and version `3.3.0.dev0`; Skia and SDL3
  are optional application dependencies.
- `ARCHITECTURE.md` documents the current package ownership and runtime path.
- `DEVELOPMENT_LOG.md` records historical features, test counts, and CI runs,
  but many referenced paths are not present in the current tree. This audit is
  the first documentation file added during this task.
- The implementation register now records the current Source Sans 3 default;
  earlier Inter-first text is retained only as a superseded historical note.
- This work adds twelve pure-Python tests under `tests/unit/`,
  `.github/workflows/ci.yml`, the Phase 1 API/ownership audit, ADRs, and a
  compatibility plan. No docs index or implementation-level migration guide
  is tracked yet.
- The worktree contains unrelated pre-existing modifications and untracked
  files; keep them intact and establish a clean baseline before release work.

## Current architecture and fit to the specification

| Area | Present in source | Gap / assessment |
|---|---|---|
| Composition | At audit time, `reactivity.state` had `RecomposeScope`, `remember`, `composable`, and dirty-scope flushing; `compose.dsl` added an object API. | Current implementation retains nested scopes by call site/key, disposes removed scopes, and provides side, disposable, and launched effects. Snapshot transactions and `remember_updated_state` remain absent. |
| Reactive state | Thread-safe `State`, equality policy, `update`, subscriptions, scheduler batching, and UI-thread marshalling existed at audit time. | Current API also exports `MutableState` as an alias and dependency-tracked `DerivedState`. There is no multi-state snapshot transaction contract. |
| Component lifecycle | `reactivity.Component` owns build/reconcile/mount/unmount and state subscriptions. Public widget classes inherit `component._component_base.Component`, which currently owns only theme/key/modifier configuration. | Two distinct `Component` concepts have different lifecycle responsibilities. Runtime uses the `reactivity` wrapper; widget classes do not automatically participate in that lifecycle. Define one ownership model and provide compatibility adapters. |
| Modifier | `compose.Modifier` is an immutable ordered chain with sizing, spacing, drawing, interaction, and semantics operations. | `align` is implemented and all component subclass builds apply their modifier at the outer node. Offset/transforms and generic pointer input remain absent; operation ordering still needs conformance coverage. |
| Layout | Backend-neutral `Constraints`, `Size`, `Rect`, measure/arrange engine, percentage and min/max sizes, row/column, weighted/wrapped layouts, baseline alignment, grids/spans, responsive variants, absolute positioning, and scrolling are implemented. | There are no explicit `Measurable`, `MeasureResult`, or `Placeable` contracts, and no separately modeled placement phase. Keep the existing engine; add formal contracts only where they improve component/layout extensibility. |
| Rendering | `RenderBackend` protocol, retained-tree painter, Skia CPU raster backend, image/SVG/text/gradient/blur drawing, and an opt-in GPU path existed at audit time. | Text measurement and resize use optional renderer capability protocols. Rendering still traverses the tree per rendered frame; fine-grained render invalidation is not implemented. |
| Components | A broad component library exists with theme, modifier, and semantic integration. There is also a generic `CatalogComponent` factory for catalog entries. | Catalog exports are not necessarily specialized components. The four identical `StepProgress`, `DownloadProgress`, and `UploadProgress` definitions were consolidated in Phase 1; generated shell names and role behavior are inventoried in `docs/architecture/PHASE_1_AUDIT.md`. |
| Theme/design system | `NativeTheme` is immutable and includes semantic light/dark/high-contrast roles, palettes, typography, spacing, shape, elevation, motion tokens, and composition-local access. | A second `themes.Theme`/global `set_theme` system remains alongside `core.theme.NativeTheme`. System appearance resolution currently takes an explicit `system_dark` value; automatic OS theme observation is not evident. Choose one canonical model and adapt the other. |
| Accessibility | `LayoutNode` carries semantics; `core.accessibility` builds immutable semantic snapshots; dispatcher supports focus and keyboard navigation. | Native Windows UIA, macOS NSAccessibility, and Linux AT-SPI providers are not present. The development register explicitly lists these as unfinished; screen-reader behavior is not certified. |
| Animation/effects | Host-clock animation manager supports tween, spring, decay, cancellation, and reduced motion; `animate_float_as_state` and a frame clock exist. | No lifecycle-aware composition effects, effect key/restart semantics, or async-scope cancellation API. |
| Developer experience | `run_app`, `DesktopApp`, `NativeRuntime`, an object-oriented `Composable` API, adaptive preview harness, and CLI setup exist. | Multiple entry points have different abstractions; there is no composition/layout inspector or component-preview application in this checkout. |
| Testing/docs/CI | Pytest, Ruff, mypy, build tooling, and benchmark scripts are configured as development dependencies. Pure-Python tests and cross-platform CI form a starting baseline. | Native Skia/SDL3 integration, accessibility providers, rendering goldens, and broad catalog/component conformance still need dedicated coverage. Current public guides are indexed in `docs/README.md`. |

### Package boundaries

The package split in `ARCHITECTURE.md` is a good starting point and generally
matches the proposed framework structure. Backend-neutral layout/state models,
component implementations, renderer adapters, and SDL3 integration already
have separate owners. No package restructuring is justified before the public
contracts and lifecycle boundaries are tested.

Important boundaries to resolve:

1. `component._component_base.Component` versus `reactivity.Component`.
2. `core.theme.NativeTheme` versus `themes.theme.Theme` and global theme state.
3. Root-builder/`DesktopApp` APIs versus `Composable`/`@composable` APIs.
4. `NativeRuntime`'s concrete Skia branches versus the `RenderBackend`
   abstraction.
5. Specialized components versus generated `CatalogComponent` shells.

## Verification baseline

### Tests and CI

At audit start, `python -m pytest -q` reported no files in the configured test
path and exited with code 5. After adding the initial regression baseline,
`python -m pytest -q tests/unit` passes all twelve tests; `python -m compileall -q src tests`
and focused Ruff checks also pass. A wheel builds successfully when invoked
outside the repository root, because the existing root `build/` directory
shadows Python's `build` module. The new CI workflow covers Python 3.10–3.15 on
Ubuntu, macOS, and Windows; it has not yet run on GitHub. Historical
counts and CI jobs in `DEVELOPMENT_LOG.md` remain unverifiable from this
checkout.

### Preliminary performance measurements

Benchmarks were run on CPython 3.15.2, Windows 11, AMD64, Intel64 Family 6 Model
94, 4 reported CPUs. Values are medians, milliseconds; these short runs establish
a local reference only, not performance targets.

**Layout benchmark** (`benchmark_native.py`, 10 measured iterations, 2 warmups;
measure + arrange only):

| Rows | Nodes | Median layout |
|---:|---:|---:|
| 25 | 76 | 2.25 ms |
| 100 | 301 | 10.60 ms |
| 500 | 1,501 | 60.04 ms |

**Runtime benchmark** (`benchmark_native_runtime.py`, refreshed 2026-12-13;
5 measured iterations, 1 warmup; no-op renderer, excludes Skia rasterization
and SDL presentation):

| Rows | Nodes | Static render | State update/recompose | Resize | Scope recompositions | Component reconciliations |
|---:|---:|---:|---:|---:|---:|---:|
| 25 | 77 | 3.25 ms | 7.73 ms | 3.49 ms | 6 | 0 |
| 100 | 302 | 13.76 ms | 32.77 ms | 13.95 ms | 6 | 0 |
| 250 | 752 | 35.41 ms | 86.39 ms | 33.71 ms | 6 | 0 |

The benchmark previously labeled `NativeRuntime.reconcile_count` as total
recompositions. That counter tracks `reactivity.Component` rebuilds, not
`RecomposeScope` flushes. P0 now tracks scope recompositions separately and
reports component reconciliations under their own field. Each case reports six
scope recompositions because it includes one warmup and five measured updates.
Record machine, Python version, workload, iterations, and renderer mode with
any future comparison.

## Prioritized implementation backlog

The sequence below preserves the current framework while reducing migration
risk. Complete each phase with focused tests before proceeding.

### P0 — Make the baseline reproducible

- [x] Add a twelve-test pure-Python suite for state, layout, modifiers, button
  semantics, runtime recomposition, public imports, and compatibility, plus CI
  for Ubuntu/macOS/Windows and Python 3.10–3.15.
- [ ] Expand coverage to other component behavior and add a separate native
  SDL3/Skia integration lane.
- [x] Reconcile README links and add a current-status note to
  `DEVELOPMENT_LOG.md`; historical references to absent guides are identified.
- [ ] Add a docs index when there are enough current guides to index.
- [x] Correct the runtime benchmark counter and refresh its baseline; do not
  optimize from the superseded preliminary figures.

### P1 — Freeze ownership and public API contracts

- [x] Specify canonical `Component`, theme, runtime entry point, composable
  identity, and content-slot conventions in the Phase 1 audit/API spec and ADRs.
- [x] Record compatibility adapters and migration constraints without
  renaming or removing existing imports.
- [x] Consolidate repeated progress classes and inventory generated shells.
- Decide how the 2.0 architecture relates to the current `3.3.0.dev0` package
  version before changing version metadata.

### P2 — Complete composition, state, and lifecycle

- Define composition identity and nested call-site/key behavior; preserve scopes
  across parent recompositions and dispose removed scopes/slots deterministically.
- Add `MutableState`, derived state, snapshot semantics, and background update
  rules on top of existing `State` and scheduler behavior.
- Add lifecycle effects with documented commit/restart/dispose timing and
  cancellation tests.
- Prove local invalidation behavior and avoid unnecessary full recomposition.

### P3 — Stabilize Modifier and layout contracts

- Add modifier conformance tests for immutability, ordering, layout, drawing,
  semantics, and interaction.
- Implement requested operations only with defined engine behavior; prioritize
  align/offset and input/scroll integration, then transforms/graphics layers.
- Formalize reusable measurement/placement contracts if component authors need
  custom layouts; do not replace the proven measure/arrange implementation.

### P4 — Integrate rendering, animation, and semantics

- Remove unnecessary concrete-renderer assumptions from runtime through
  capability-based interfaces.
- Establish dirty/invalidation boundaries and compare against the measured
  baseline before adding caching.
- Connect lifecycle cancellation to animations and asynchronous work.
- Add platform accessibility providers only behind tested adapters, with the
  semantic tree remaining backend-neutral.

### P5 — Migrate components and complete developer experience

- Migrate representative foundation/layout/interactive components to the
  agreed API, then proceed by dependency order.
- Add component, interaction, accessibility, rendering-golden, and compatibility
  tests with docs/examples for each migrated family.
- Build previews/inspection tools after composition identity and semantics
  contracts stabilize.
- Finish with cross-platform validation, package/wheel checks, migration guide,
  and a release decision.

## Decisions intentionally deferred

- No full rewrite, renderer replacement, dependency addition, package-version
  change, or mass component migration is justified by this audit alone.
- No performance target is set until benchmark workloads and supported hardware
  are agreed.
- Historical CI/test results should not be discarded, but need their source
  workflows and tests restored before they serve as current release evidence.
