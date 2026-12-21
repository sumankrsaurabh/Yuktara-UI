# Implementation roadmap

This roadmap is dependency ordered and incremental. It does not authorize source changes during the audit.

## Phase 1 — critical bugs and foundational architecture

**Tasks:** establish clean baseline and deterministic dev environment; choose canonical entry points; resolve the two `Component` names; define composition identity, invalid-child errors, effect ownership, thread affinity, and supported platforms.

**Dependencies:** current inventory only.

**Outcome:** stable contracts that can be migrated without a rewrite.

**Completion criteria:** AUD-001 through AUD-005 pass; compatibility tests protect old imports; no new catalog surface.

## Phase 2 — core component and layout architecture

**Tasks:** split `LayoutNode` ownership; define measure-result/placeable-style custom layout; standardize slots, modifiers, keys, sizing, alignment, and child errors; promote foundational components and mark catalog shells provisional.

**Dependencies:** Phase 1.

**Outcome:** predictable composition and layout with a smaller stable core.

**Completion criteria:** primitives and one external-style custom component pass layout, lifecycle, semantics, and API conformance.

## Phase 3 — theme and design-system consistency

**Tasks:** inventory visual values; create one token schema/provider; adapt legacy theme APIs; define component recipes and light/dark/high-contrast states; establish text scale, fallback, and RTL policy.

**Dependencies:** Phase 2.

**Outcome:** centralized Yuktara visual identity.

**Completion criteria:** one owner per token, state snapshots, contrast checks, and no undocumented foundational literals.

## Phase 4 — state, events, and interaction systems

**Tasks:** implement smallest-scope invalidation; formalize effects/cancellation; define event propagation, pointer capture, focus, keyboard, IME, overlays, ViewModel lifecycle, and semantics-to-platform boundaries.

**Dependencies:** Phases 1–3.

**Outcome:** predictable interaction and lifecycle behavior.

**Completion criteria:** leaf recomposition isolation, cross-thread tests, overlay/focus/IME behavior, and documented accessibility status.

## Phase 5 — performance and rendering optimization

**Tasks:** add invalidation classes; cache measurement/paint safely; add dirty regions and capability negotiation; optimize lazy lists/grids; instrument frame time, allocations, node count, and input latency.

**Dependencies:** stable node/state/event contracts.

**Outcome:** measured scaling.

**Completion criteria:** thresholds exist for weather, gallery, form, list, and chart workloads; no-op and real backends are separate.

## Phase 6 — developer experience, documentation, and testing

**Tasks:** publish canonical quick start; generate API reference; classify stable/provisional/legacy symbols; add fake-backend snapshots, goldens, property tests, native smoke, example smoke, and CI lint/type/coverage gates.

**Dependencies:** Phases 1–5.

**Outcome:** contributors and application developers can learn, extend, and debug confidently.

**Completion criteria:** weather example is an executable documented scenario; all test layers run from a clean checkout.

## Phase 7 — advanced capabilities and production readiness

**Tasks:** inspector/devtools, advanced gestures, richer GPU/render caching, platform accessibility providers, profiling UI, extension packaging, and device certification.

**Dependencies:** all prior phases and measured workloads.

**Outcome:** mature tooling and platform confidence.

**Completion criteria:** release checklist covers support matrix, accessibility, performance budgets, migration, errors, and optional native dependencies.

## Gates

1. Architecture: one state, component, node, theme, and public-entry ownership model.
2. Correctness: deterministic unit/property/lifecycle/layout behavior.
3. Native: launch, render, input, resize, accessibility boundary, shutdown per platform.
4. Performance: measured budgets for representative workloads.
5. Release: clean reproducible build, docs, examples, migration policy, and support matrix.

