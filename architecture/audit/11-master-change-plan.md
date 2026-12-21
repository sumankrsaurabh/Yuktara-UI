# Yuktara UI master change plan

## Purpose

This is the implementation plan derived from the audit documents in this directory. It is planning-only; it does not authorize or perform source changes. The plan preserves Yuktara's Python/native identity and evolves the existing retained-tree architecture incrementally.

## Target architecture

```text
Application / Activity
        |
Composition host + owner-scoped state/effects
        |
Immutable component configuration + explicit slots
        |
Reconciled UI tree: config | layout result | runtime state | semantics | paint cache
        |
Measure / place / draw contracts
        |
Theme tokens + component recipes
        |
Backend capability contract -> Skia/SDL/platform adapters
```

The target is not a rewrite. Existing APIs remain available through adapters during migration and are removed only after compatibility, documentation, and example gates pass.

## Rules for the implementation

1. Establish contracts before adding components.
2. Keep compatibility shims at package boundaries, not inside every component.
3. Every architectural change must add a focused regression test before optimization.
4. Do not expand the catalog until a component conformance suite exists.
5. Keep composition, layout, paint, semantics, and runtime invalidation distinct.
6. Treat native behavior as a first-class test target, not an optional manual check.
7. Record measured performance; do not infer it from architecture.

## Work packages

### WP-00 — release baseline and repository hygiene

**Goal:** make results reproducible before changing behavior.

**Affected areas:** [pyproject.toml](../../pyproject.toml), [requirements-dev.txt](../../requirements-dev.txt), [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), [tests](../../tests).

**Changes:**

- Define the supported Python/OS matrix and one supported development bootstrap.
- Ensure the development environment can run pytest, compile checks, lint, and type checks from a clean checkout.
- Add a clean-tree/reproducibility check to release validation.
- Separate unit, fake-backend integration, native smoke, visual, and performance jobs.
- Capture dependency and commit identity in CI artifacts.

**Exit criteria:** a clean checkout can reproduce the validation commands; failures identify environment versus product defects.

**Dependencies:** none. This is the first work package.

### WP-01 — public API and ownership map

**Goal:** remove ambiguity without breaking current applications.

**Affected areas:** [component/_component_base.py](../../src/component/_component_base.py), [reactivity/component.py](../../src/reactivity/component.py), package `__init__.py` files, [compose/application.py](../../src/compose/application.py), [compose/activity.py](../../src/compose/activity.py), [README.md](../../README.md).

**Changes:**

- Choose the canonical app entry point and canonical composition DSL.
- Rename or explicitly qualify the widget configuration component versus lifecycle component internally and publicly.
- Replace star-import ownership with explicit public exports in stages.
- Classify symbols as stable, provisional, or legacy.
- Add deprecation warnings only at compatibility boundaries and document removal policy.

**Exit criteria:** every public symbol has one canonical import, one owner, and one stability status; existing compatibility tests remain green.

**Dependencies:** WP-00.

### WP-02 — composition identity and local invalidation

**Goal:** make declarative updates predictable and fine-grained.

**Affected areas:** [reactivity/state.py](../../src/reactivity/state.py), [reactivity/component.py](../../src/reactivity/component.py), [reactivity/reconcile.py](../../src/reactivity/reconcile.py), [compose/dsl.py](../../src/compose/dsl.py).

**Changes:**

- Define identity from parent scope, call site, explicit key, and slot position.
- Queue the smallest invalidated scope instead of automatically bubbling to the root/parent.
- Preserve state across keyed reorder and dispose removed scopes deterministically.
- Reject duplicate keys with a composition path in the error.
- Make conditional and repeated composition behavior explicit and tested.
- Separate state invalidation from layout and paint invalidation.

**Exit criteria:** a leaf update does not execute unaffected siblings; keyed reorder preserves state; removal disposes effects exactly once.

**Dependencies:** WP-01.

### WP-03 — structured effects, threading, and lifecycle ownership

**Goal:** make asynchronous state safe for Activity/ViewModel applications.

**Affected areas:** [reactivity/state.py](../../src/reactivity/state.py), [compose/lifecycle.py](../../src/compose/lifecycle.py), [compose/activity.py](../../src/compose/activity.py), [compose/viewmodel.py](../../src/compose/viewmodel.py), scheduler/runtime modules.

**Changes:**

- Introduce owner-scoped effect/task ownership.
- Define cancellation on scope disposal, Activity stop, navigation entry removal, and application shutdown.
- Dispatch UI mutations to the runtime owner thread.
- Report effect exceptions through the runtime diagnostics channel.
- Verify derived-state recomputation and subscription callbacks obey thread rules.

**Exit criteria:** no orphaned effect threads after disposal; cross-thread updates are deterministic; shutdown waits for or cancels owned work.

**Dependencies:** WP-02 and lifecycle contract.

### WP-04 — node and layout model split

**Goal:** remove mixed ownership from `LayoutNode` and formalize extensible layout.

**Affected areas:** [layout/node.py](../../src/layout/node.py), [layout/engine.py](../../src/layout/engine.py), [reactivity/reconcile.py](../../src/reactivity/reconcile.py), layout modules.

**Changes:**

- Define separate records for declarative configuration, measured/placed geometry, runtime interaction state, semantics, and paint cache.
- Preserve a compatibility view while internal callers migrate.
- Introduce explicit constraints, measurable, measure result, placeable, and placement contracts.
- Define ownership for scrolling, focus, text cursor, animation, and accessibility state.
- Add custom layout extension examples using public APIs only.

**Exit criteria:** derived geometry cannot be authored as configuration; custom layouts do not require private implementation details; reconciliation retention rules are tested.

**Dependencies:** WP-01 and WP-02.

### WP-05 — component contract and primitive stabilization

**Goal:** make component APIs consistent before catalog expansion.

**Affected areas:** [component](../../src/component), [compose/dsl.py](../../src/compose/dsl.py), modifiers, semantics, layout.

**Changes:**

- Define a common contract for key, modifier, theme, enabled/focusable state, semantics, slots, callbacks, and controlled state.
- Standardize `content`, `children`, and slot lambda behavior.
- Make invalid child values fail with actionable diagnostics instead of implicit stringification.
- Stabilize foundational primitives: text, icon, box, row, column, stack, surface, button, input, selection, scroll/lazy, overlay.
- Mark generic catalog shells provisional; do not promote them without behavior contracts.
- Consolidate duplicate list, carousel, progress, navigation, and field aliases through adapters.

**Exit criteria:** representative components from every family pass the same API/layout/state/semantics contract suite.

**Dependencies:** WP-04, WP-06 for tokens.

### WP-06 — unified theme and design-token system

**Goal:** establish one source of truth for Yuktara visual identity.

**Affected areas:** [core/theme.py](../../src/core/theme.py), [core/design_rules.py](../../src/core/design_rules.py), [themes/theme.py](../../src/themes/theme.py), generated tokens, [core/typography.py](../../src/core/typography.py), components.

**Changes:**

- Inventory colors, typography, spacing, radii, borders, elevation, control metrics, and motion values.
- Define primitive tokens, semantic roles, component recipes, and density/platform transforms.
- Make `NativeTheme`/`LocalTheme` canonical; adapt legacy global theme APIs.
- Make `LayoutRules` consume token-derived values rather than duplicate them.
- Define light, dark, high-contrast, reduced-motion, text-scale, fallback-font, and RTL behavior.
- Require foundational components to consume recipes for all visual states.

**Exit criteria:** one owner per public metric; light/dark/high-contrast snapshots pass; token validation detects duplicates and undocumented literals.

**Dependencies:** WP-01 and WP-05 contract definition.

### WP-07 — event, focus, overlay, and accessibility model

**Goal:** make interaction behavior consistent across components and platforms.

**Affected areas:** [integrations/dispatcher.py](../../src/integrations/dispatcher.py), [integrations/events.py](../../src/integrations/events.py), [core/accessibility.py](../../src/core/accessibility.py), overlays, navigation, text input.

**Changes:**

- Specify event capture, target, bubble, cancellation, and pointer-capture rules.
- Unify focus traversal, keyboard activation, escape handling, modal focus trapping, and restoration.
- Define IME, clipboard, text selection, and native window event contracts.
- Turn semantic nodes into a documented platform accessibility provider boundary.
- Add explicit support status for UIA, NSAccessibility, and AT-SPI.

**Exit criteria:** buttons, fields, lists, dialogs, navigation, and overlays have deterministic pointer/keyboard/focus/semantics behavior.

**Dependencies:** WP-05 and WP-06.

### WP-08 — renderer capabilities and invalidation performance

**Goal:** optimize only after correctness and ownership are stable.

**Affected areas:** [compose/runtime.py](../../src/compose/runtime.py), [layout/engine.py](../../src/layout/engine.py), [rendering/tree_painter.py](../../src/rendering/tree_painter.py), [rendering/backend.py](../../src/rendering/backend.py), lazy components.

**Changes:**

- Add explicit backend capability negotiation and fallback diagnostics.
- Classify invalidations as composition, layout, paint, or semantics.
- Cache measurements and paint records where correctness permits.
- Add dirty-region and clip-aware rendering.
- Measure lazy list/grid virtualization, image loading, text, chart, and overlay workloads.
- Add counters for recomposition, measure, arrange, paint, allocations, frame time, latency, and retained nodes.

**Exit criteria:** representative workloads meet documented budgets; unchanged subtrees avoid unnecessary work; fallback behavior is visible and tested.

**Dependencies:** WP-02, WP-04, WP-07.

### WP-09 — testing, examples, and developer tooling

**Goal:** make framework behavior discoverable and regression-resistant.

**Affected areas:** [tests](../../tests), [examples](../../examples), CI, [README.md](../../README.md), [docs](../../docs).

**Changes:**

- Add composition, reconciliation, layout, component conformance, semantics, lifecycle, and effect tests.
- Add property tests for constraints, keys, modifiers, equality, and event propagation.
- Add deterministic fake-backend snapshots and reviewed raster goldens.
- Add native launch/render/input/resize/close smoke tests per supported platform.
- Make the weather example an executable end-to-end acceptance workload.
- Add API reference generation, debug tree/inspector output, recomposition counters, and layout-bound diagnostics.

**Exit criteria:** all documented examples execute in CI; foundational components have unit, semantic, visual, and integration coverage; developers can diagnose composition/layout/render issues.

**Dependencies:** WP-00 through WP-08, progressively adopted.

### WP-10 — production readiness

**Goal:** certify the framework for a declared support matrix.

**Affected areas:** release process, CI, packaging, platform integrations, documentation.

**Changes:**

- Define supported Python versions, OS versions, render backends, DPI modes, accessibility providers, and optional feature support.
- Establish crash/error reporting policy, deprecation windows, migration guides, and security review for native dependency installation.
- Run soak, memory, performance, accessibility, and shutdown tests.
- Publish release checklist and compatibility guarantees.

**Exit criteria:** architecture, correctness, native, performance, accessibility, documentation, and reproducibility gates all pass for the declared matrix.

**Dependencies:** all prior work packages.

## Dependency graph

```text
WP-00
  -> WP-01
      -> WP-02 -> WP-03
      -> WP-04
          -> WP-05 -> WP-06 -> WP-07
              -> WP-08
WP-00 + all stabilized contracts -> WP-09 -> WP-10
```

## Suggested delivery increments

### Increment A — contract freeze

Deliver WP-00 and WP-01. No new component APIs. Publish canonical imports, stability labels, and compatibility rules.

### Increment B — reliable declarative core

Deliver WP-02 through WP-04. Prove keys, local invalidation, effect disposal, node ownership, and custom layout with focused tests.

### Increment C — usable design system

Deliver WP-05 and WP-06. Stabilize primitives and make theme/token recipes authoritative.

### Increment D — production interactions

Deliver WP-07. Use forms, overlays, navigation, and the weather workload as acceptance scenarios.

### Increment E — measured runtime

Deliver WP-08 and introduce performance budgets only after baseline counters exist.

### Increment F — release confidence

Deliver WP-09 and WP-10, including native/accessibility certification for the declared support matrix.

## Definition of done for any work package

- Public behavior and ownership are documented.
- Existing compatibility behavior is either preserved or has a migration note.
- Focused tests cover the new invariant.
- Error and lifecycle behavior are specified.
- Performance impact is measured when the package touches composition, layout, rendering, or state.
- No new public surface is added without a stable import, documentation entry, and conformance test.

