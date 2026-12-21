# Performance audit

## Current pipeline

`NativeRuntime` composes and reconciles a retained tree, invokes [layout/engine.py](../../src/layout/engine.py) for measure/arrange, then calls [rendering/tree_painter.py](../../src/rendering/tree_painter.py) to recursively paint through [rendering/backend.py](../../src/rendering/backend.py). The painter has viewport culling and layer support, but no verified dirty-region or fine-grained paint invalidation protocol.

No performance claim below is a benchmark result. The repository benchmark uses a no-op renderer and does not measure Skia, SDL, GPU, text rasterization, or real input latency.

## Findings

### PERF-001 — P1 — recomposition granularity is coarse

- **Affected files:** [reactivity/state.py](../../src/reactivity/state.py), [reactivity/component.py](../../src/reactivity/component.py).
- **Current behavior:** nested scope invalidation bubbles to a parent before entering the dirty queue.
- **Why problematic:** local changes can rebuild more than necessary.
- **Recommended solution:** queue the smallest invalidated scope and reconcile only its affected subtree.
- **Dependencies:** composition identity and effect lifecycle.
- **Acceptance criteria:** leaf updates do not execute unaffected sibling composables.
- **Testing requirements:** recomposition counters, sibling isolation, keyed reorder/removal tests.

### PERF-002 — P1 — layout and paint invalidation are not separated

- **Affected files:** [layout/node.py](../../src/layout/node.py), [layout/engine.py](../../src/layout/engine.py), [rendering/tree_painter.py](../../src/rendering/tree_painter.py), [compose/runtime.py](../../src/compose/runtime.py).
- **Current behavior:** retained tree exists, but the documented path measures/arranges and recursively paints without a verified dirty-region cache.
- **Why problematic:** small changes can cause full-tree work.
- **Recommended solution:** classify composition/layout/paint/semantics invalidations and cache safe results.
- **Dependencies:** node state split and backend capabilities.
- **Acceptance criteria:** instrumentation proves unchanged subtrees avoid unnecessary work.
- **Testing requirements:** deterministic counters and thresholds for representative trees.

### PERF-003 — P1 — `LayoutNode` mixes hot and cold state

- **Affected files:** [layout/node.py](../../src/layout/node.py), [reactivity/reconcile.py](../../src/reactivity/reconcile.py).
- **Current behavior:** declarative, geometry, runtime, semantics, animation, and derived data share one mutable object.
- **Why problematic:** broad mutation increases retention and obscures caching boundaries.
- **Recommended solution:** split configuration, measured layout, runtime state, semantics, and render cache.
- **Dependencies:** compatibility adapters and reconciliation tests.
- **Acceptance criteria:** derived geometry cannot be authored; retention rules are explicit.
- **Testing requirements:** memory/reference, reconciliation, and cache invalidation tests.

### PERF-004 — P2 — backend capabilities are dynamic

- **Affected files:** [rendering/backend.py](../../src/rendering/backend.py), [rendering/tree_painter.py](../../src/rendering/tree_painter.py).
- **Current behavior:** optional behavior is discovered with `getattr`.
- **Why problematic:** missing capabilities can degrade or fail late.
- **Recommended solution:** negotiate a capability object at backend creation with explicit fallback diagnostics.
- **Dependencies:** backend inventory.
- **Acceptance criteria:** every optional feature reports support/fallback before first frame.
- **Testing requirements:** fake-backend capability matrix.

### PERF-005 — P2 — effect threads need structured ownership

- **Affected files:** [reactivity/state.py](../../src/reactivity/state.py), lifecycle/runtime modules.
- **Current behavior:** `launched_effect` creates daemon threads/event loops; derived state can recompute on a mutation thread.
- **Why problematic:** cancellation, UI affinity, exceptions, and shutdown ordering are unclear.
- **Recommended solution:** owner-scoped task runner with structured cancellation and explicit runtime dispatch.
- **Dependencies:** lifecycle and scheduler contracts.
- **Acceptance criteria:** all effects have an owner and UI mutations run on the owner thread.
- **Testing requirements:** cancellation, shutdown, exception, cross-thread, and leak tests.

## Measurement plan

Instrument composition executions, invalidations, measure/arrange calls, paint calls, allocations, frame duration, input latency, and retained node count. Benchmark no-op and real backends separately for weather, gallery, forms, lists, and charts.

