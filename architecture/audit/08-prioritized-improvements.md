# Prioritized improvements

The register below is the implementation backlog. Every entry includes issue ID, severity, affected files, current behavior, risk, solution, dependencies, acceptance criteria, and testing requirements.

## P0

### AUD-001 — P0 — non-reproducible validation baseline

- **Affected files:** [pyproject.toml](../../pyproject.toml), [requirements-dev.txt](../../requirements-dev.txt), [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), tests, current worktree.
- **Current behavior:** local pytest was unavailable and the tree was dirty before audit.
- **Why problematic:** release conclusions cannot be tied to a known source/dependency baseline.
- **Recommended solution:** deterministic bootstrap, clean-tree gate, locked validation record.
- **Dependencies:** CI ownership and release policy.
- **Acceptance criteria:** clean checkout produces a recorded green artifact.
- **Testing requirements:** compile, unit, lint/type, and smoke tests from fresh environment.

## P1

### AUD-002 — P1 — coarse nested invalidation
- **Affected files:** [reactivity/state.py](../../src/reactivity/state.py), [reactivity/component.py](../../src/reactivity/component.py).
- **Current behavior:** child invalidation bubbles to parent.
- **Why problematic:** unnecessary subtree work and weaker declarative behavior.
- **Recommended solution:** smallest-scope invalidation with explicit dependency graph.
- **Dependencies:** composition identity/effect contract.
- **Acceptance criteria:** unaffected siblings do not execute on leaf updates.
- **Testing requirements:** recomposition counters and keyed-tree tests.

### AUD-003 — P1 — duplicate `Component` abstractions
- **Affected files:** [component/_component_base.py](../../src/component/_component_base.py), [reactivity/component.py](../../src/reactivity/component.py).
- **Current behavior:** widget and lifecycle classes share a public name.
- **Why problematic:** ownership and typing ambiguity.
- **Recommended solution:** canonical public name plus explicit lifecycle/widget names and adapters.
- **Dependencies:** API migration policy.
- **Acceptance criteria:** canonical imports and docs are unambiguous.
- **Testing requirements:** import/type/lifecycle compatibility tests.

### AUD-004 — P1 — `LayoutNode` god object
- **Affected files:** [layout/node.py](../../src/layout/node.py), [reactivity/reconcile.py](../../src/reactivity/reconcile.py).
- **Current behavior:** declarative, runtime, derived, semantics, animation, and render data share one mutable object.
- **Why problematic:** unclear ownership and cache boundaries.
- **Recommended solution:** split configuration, layout result, runtime state, semantics, and render cache.
- **Dependencies:** compatibility adapter and reconciliation tests.
- **Acceptance criteria:** derived fields cannot be authored; retention rules are explicit.
- **Testing requirements:** reconciliation, cache, lifecycle, and memory tests.

### AUD-005 — P1 — silent invalid child coercion
- **Affected files:** [component/display.py](../../src/component/display.py).
- **Current behavior:** unsupported values become `Text(str(value))`.
- **Why problematic:** composition errors render as accidental text.
- **Recommended solution:** deterministic invalid-child error with composition path.
- **Dependencies:** compatibility decision.
- **Acceptance criteria:** only supported node/content types are accepted.
- **Testing requirements:** invalid-child and diagnostic tests.

### AUD-006 — P1 — competing theme/token owners
- **Affected files:** [core/theme.py](../../src/core/theme.py), [themes/theme.py](../../src/themes/theme.py), [core/design_rules.py](../../src/core/design_rules.py).
- **Current behavior:** immutable theme, legacy global theme, and overlapping rules coexist.
- **Why problematic:** inconsistent visual state and density.
- **Recommended solution:** one token schema/provider with legacy adapters.
- **Dependencies:** token inventory and compatibility matrix.
- **Acceptance criteria:** one precedence chain and one owner per metric.
- **Testing requirements:** theme inheritance, recipes, and token validation.

### AUD-007 — P1 — catalog breadth exceeds verified contracts
- **Affected files:** [component/_catalog.py](../../src/component/_catalog.py), [component/__init__.py](../../src/component/__init__.py), catalog modules.
- **Current behavior:** dynamic role shells and aliases expose many names.
- **Why problematic:** API promises exceed tested behavior.
- **Recommended solution:** mark provisional APIs and promote contract-tested primitives.
- **Dependencies:** component conformance suite.
- **Acceptance criteria:** stable components have layout/state/semantics/token contracts.
- **Testing requirements:** API inventory and conformance tests.

### AUD-008 — P1 — native and accessibility confidence gap
- **Affected files:** [integrations](../../src/integrations), [rendering](../../src/rendering), CI.
- **Current behavior:** normalized input and semantics exist, but native providers and native smoke coverage are not evidenced.
- **Why problematic:** primary platform obligations can fail while unit tests pass.
- **Recommended solution:** define provider boundaries and add platform smoke/accessibility checks.
- **Dependencies:** backend and semantics contracts.
- **Acceptance criteria:** supported-platform status is proven or explicitly limited.
- **Testing requirements:** launch/render/input/focus/close/DPI/accessibility tests.

### AUD-009 — P1 — unstructured effect/thread ownership
- **Affected files:** [reactivity/state.py](../../src/reactivity/state.py), lifecycle/runtime modules.
- **Current behavior:** daemon effect threads and mutation-thread derived recomputation are possible.
- **Why problematic:** cancellation, exceptions, and UI-thread safety are unclear.
- **Recommended solution:** owner-scoped structured task runner and explicit dispatcher.
- **Dependencies:** lifecycle/scheduler contract.
- **Acceptance criteria:** every effect cancels on disposal and UI writes run on owner thread.
- **Testing requirements:** cross-thread, cancellation, shutdown, exception, leak tests.

## P2

### AUD-010 — P2 — no dirty-region/layout invalidation model
- **Affected files:** [layout/engine.py](../../src/layout/engine.py), [rendering/tree_painter.py](../../src/rendering/tree_painter.py), [compose/runtime.py](../../src/compose/runtime.py).
- **Current behavior:** retained tree exists but full-work avoidance is not demonstrated.
- **Why problematic:** poor scaling for large trees.
- **Recommended solution:** classify invalidation and cache measure/paint results.
- **Dependencies:** AUD-004 and AUD-002.
- **Acceptance criteria:** counters show bounded work for local updates.
- **Testing requirements:** deterministic performance counters.

### AUD-011 — P2 — dynamic backend capabilities
- **Affected files:** [rendering/backend.py](../../src/rendering/backend.py), [rendering/tree_painter.py](../../src/rendering/tree_painter.py).
- **Current behavior:** optional methods are discovered dynamically.
- **Why problematic:** late or silent feature failures.
- **Recommended solution:** negotiated capability object and diagnostics.
- **Dependencies:** backend inventory.
- **Acceptance criteria:** fallback status is explicit before first frame.
- **Testing requirements:** fake backend matrix.

### AUD-012 — P2 — weak custom layout/extension contract
- **Affected files:** [layout/node.py](../../src/layout/node.py), [layout/engine.py](../../src/layout/engine.py), component base.
- **Current behavior:** extension is possible but internals are the practical path.
- **Why problematic:** third-party code can bypass framework guarantees.
- **Recommended solution:** stable measurable/layout/semantics/modifier/backend interfaces.
- **Dependencies:** node split.
- **Acceptance criteria:** external-style component uses public extension points only.
- **Testing requirements:** external sample package in CI.

### AUD-013 — P2 — missing visual/property/integration coverage
- **Affected files:** [tests](../../tests), CI.
- **Current behavior:** focused unit tests, no evident golden/native/property/performance gate.
- **Why problematic:** visual and combinatorial regressions are unobserved.
- **Recommended solution:** layered test pyramid and performance thresholds.
- **Dependencies:** deterministic backend and token recipes.
- **Acceptance criteria:** foundational components have state, golden, semantics, and integration coverage.
- **Testing requirements:** contract, property, golden, native, and leak tests.

## P3

### AUD-014 — P3 — docs, API status, and inspector maturity
- **Affected files:** [README.md](../../README.md), [docs](../../docs), package exports.
- **Current behavior:** useful docs exist, but canonical paths, stable/provisional status, and inspector tooling are incomplete.
- **Why problematic:** adoption and maintenance costs remain high.
- **Recommended solution:** versioned API reference, executable examples, deprecation policy, debug inspector.
- **Dependencies:** preceding contracts.
- **Acceptance criteria:** a new developer can build, debug, theme, test, and extend from docs.
- **Testing requirements:** documentation examples execute in CI.

