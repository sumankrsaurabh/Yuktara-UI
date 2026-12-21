# Testing and quality audit

## Existing test lane

The repository contains unit tests under [tests/unit](../../tests/unit) for state, runtime, layout/modifiers, public API compatibility, component semantics, declarative primitives, and window sizing. The inspected suite has 18 named test functions. [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) runs `python -m pytest -q tests/unit` across Windows, macOS, and Ubuntu matrices and compiles `src` and `tests`.

During this audit, the selected local `.venv` compiled the code, but `python -m pytest -q` failed because pytest was not installed there. This does not prove CI failure; it proves the local audit environment could not execute the configured suite. The working tree was also already dirty.

## Coverage gaps

| Area | Current evidence | Missing confidence |
|---|---|---|
| State/recomposition | Focused unit tests | Nested invalidation isolation, conditional slots, effect cleanup, cross-thread dispatch. |
| Reconciliation | Runtime/API tests | Key reorder/removal matrix and deep duplicate-key diagnostics. |
| Layout | Row/weight and window sizing tests | Full component measurement, RTL, baseline, text scale, lazy virtualization, breakpoints. |
| Rendering | No-op runtime path | Skia/SDL, clipping, text, shadows, layers, GPU fallback, visuals. |
| Components | One button semantics test and primitives | All families, state, callbacks, focus, disabled/error/loading, themes, slots. |
| Accessibility | Semantic fields | UIA/NSAccessibility/AT-SPI provider behavior. |
| Native integration | Unit-only CI | Windows, event loop, DPI, IME, clipboard, pointer capture, shutdown. |
| Tooling | pytest configured; ruff/mypy extras exist | CI does not invoke ruff/mypy or coverage in inspected workflow. |
| Performance | Benchmark script exists | Thresholds, real backend numbers, allocation/leak tests. |

## Findings

### QA-001 — P0 — release evidence is not reproducible

- **Affected files:** [pyproject.toml](../../pyproject.toml), [requirements-dev.txt](../../requirements-dev.txt), [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), tests, current worktree.
- **Current behavior:** local pytest was unavailable and the source baseline was dirty.
- **Why problematic:** results cannot be attributed to a known dependency set or commit.
- **Recommended solution:** deterministic bootstrap, clean-tree gate, and locked validation record.
- **Dependencies:** CI ownership and release policy.
- **Acceptance criteria:** a clean checkout produces a recorded green validation artifact.
- **Testing requirements:** compile, unit, lint/type, and smoke tests from a fresh environment.

### QA-002 — P1 — native behavior is outside the required test lane

- **Affected files:** [integrations](../../src/integrations), [rendering](../../src/rendering), CI.
- **Current behavior:** CI runs pure-Python unit tests only.
- **Why problematic:** a native framework can regress platform behavior while unit tests pass.
- **Recommended solution:** fake-backend integration tests plus opt-in native smoke tests and scheduled OS coverage.
- **Dependencies:** backend capability and test fixtures.
- **Acceptance criteria:** each supported platform has launch/render/input/shutdown evidence or an explicit unsupported status.
- **Testing requirements:** window, first frame, input, resize/DPI, close, and fallback tests.

### QA-003 — P1 — no visual regression strategy

- **Affected files:** [rendering/tree_painter.py](../../src/rendering/tree_painter.py), component modules, themes.
- **Current behavior:** no golden images or semantic visual snapshots are evidenced.
- **Why problematic:** theme and renderer changes can alter production visuals silently.
- **Recommended solution:** deterministic fake-backend snapshots, then controlled raster goldens for foundational components.
- **Dependencies:** deterministic fonts, token recipes, normalized backend.
- **Acceptance criteria:** light/dark/disabled/focused foundational states have reviewed baselines.
- **Testing requirements:** golden review workflow and platform tolerance policy.

### QA-004 — P2 — contract/property testing is incomplete

- **Affected files:** tests and core layout/reactivity modules.
- **Current behavior:** focused examples exist, but broad component conformance, property, fuzz, memory, and threshold suites are not evident.
- **Why problematic:** layout and reconciliation have combinatorial edge cases.
- **Recommended solution:** property tests for constraints, keys, modifiers, state equality, and events; add leak and threshold checks.
- **Dependencies:** formal contracts.
- **Acceptance criteria:** invariant violations fail deterministically with minimized cases.
- **Testing requirements:** property, lifecycle stress, and large-tree performance tests.

