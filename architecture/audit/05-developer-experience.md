# Developer-experience audit

## Current workflow

The README documents optional installation extras, `run_app`, component imports, both DSLs, Activity/ViewModel/navigation examples, the gallery, and unit commands. The attached [weather_app.py](../../examples/weather_app.py) is a representative workload because it combines composition, lifecycle, ViewModel state, icons, and responsive content.

## Strengths

- Python-first API with no mandatory base dependency.
- High-level `run_app` and an Activity/ViewModel direction exist.
- Modifiers, local themes, state, navigation, saved state, and a gallery provide useful learning material.
- Optional dependencies are grouped in [pyproject.toml](../../pyproject.toml).

## Findings

### DX-001 — P1 — too many public authoring paths

- **Affected files:** [README.md](../../README.md), [compose/dsl.py](../../src/compose/dsl.py), [component/__init__.py](../../src/component/__init__.py), [compose/application.py](../../src/compose/application.py), [compose/activity.py](../../src/compose/activity.py).
- **Current behavior:** object DSL, function DSL, widgets, `run_app`, `DesktopApp`, `NativeRuntime`, and Activity are visible entry points.
- **Why problematic:** newcomers cannot identify the canonical path.
- **Recommended solution:** publish one primary Compose-style path, one lower-level escape hatch, and compatibility guidance for the rest.
- **Dependencies:** API ownership decision and migration guide.
- **Acceptance criteria:** a new app starts from one short documented path; other paths state their audience.
- **Testing requirements:** executable quick-start and example smoke tests.

### DX-002 — P1 — diagnostics lack a stable composition path

- **Affected files:** [reactivity/state.py](../../src/reactivity/state.py), [reactivity/reconcile.py](../../src/reactivity/reconcile.py), [component/display.py](../../src/component/display.py).
- **Current behavior:** identity uses call-site/keys and invalid values may stringify.
- **Why problematic:** errors are hard to connect to source components.
- **Recommended solution:** include composition path, component, key, slot, and source location in diagnostics; reject unsupported child values.
- **Dependencies:** CMP-003 and identity contract.
- **Acceptance criteria:** representative errors identify failing component and correction.
- **Testing requirements:** golden diagnostic and duplicate-key tests.

### DX-003 — P2 — exports are difficult to discover

- **Affected files:** [component/__init__.py](../../src/component/__init__.py), package initializers, API docs.
- **Current behavior:** star imports and compatibility aliases create a large namespace.
- **Why problematic:** IDE completion and deprecation management are unreliable.
- **Recommended solution:** explicit `__all__`, stable/provisional/legacy groups, generated API reference.
- **Dependencies:** component ownership audit.
- **Acceptance criteria:** every public symbol has one canonical import and status.
- **Testing requirements:** public API snapshot and import tests.

### DX-004 — P2 — extension model is under-specified

- **Affected files:** [layout/node.py](../../src/layout/node.py), [layout/engine.py](../../src/layout/engine.py), [rendering/backend.py](../../src/rendering/backend.py), component base.
- **Current behavior:** custom components can build nodes, but custom layout, semantics, rendering, and modifier contracts are not consolidated.
- **Why problematic:** advanced users must depend on internals.
- **Recommended solution:** document stable extension interfaces for composables, layout, modifiers, semantics, backends, and platform adapters.
- **Dependencies:** node split and capability negotiation.
- **Acceptance criteria:** an external-style component uses public extension points only.
- **Testing requirements:** external sample package in CI.

