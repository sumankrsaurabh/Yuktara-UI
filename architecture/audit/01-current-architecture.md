# Current architecture

## Scope and confidence

This audit describes the current working tree as inspected on 2026-12-16. The tree was already dirty before the audit, with changes in source, examples, tests, documentation, and CI. This is therefore a current-state audit, not a clean-baseline regression report. A release decision must be repeated from a known commit.

Findings are labelled **Verified**, **Recommendation**, or **Unknown** where the repository does not provide enough evidence.

## System shape

Yuktara is a Python-first native desktop framework. Its main path is:

```text
application.run_app / Activity -> DesktopApp / NativeRuntime
  -> composable DSL and RecomposeScope -> retained LayoutNode tree
  -> LayoutEngine measure/arrange -> LayoutTreePainter
  -> RenderBackend / Skia -> SDL3 window and normalized input
```

The package is layered across `src/compose`, `src/reactivity`, `src/component`, `src/layout`, `src/rendering`, `src/integrations`, `src/core`, `src/themes`, and `src/text`. The intended dependency direction is documented in [ARCHITECTURE.md](../../ARCHITECTURE.md), but the implementation still has cross-layer coupling through generated theme constants, component helpers, and runtime state fields on layout nodes.

## Ownership map

| Concern | Current owner | Assessment |
|---|---|---|
| Application lifecycle | [compose/application.py](../../src/compose/application.py), [compose/activity.py](../../src/compose/activity.py), [compose/lifecycle.py](../../src/compose/lifecycle.py) | Credible direction, but more than one application entry path. |
| Composition and state | [reactivity/state.py](../../src/reactivity/state.py), [reactivity/component.py](../../src/reactivity/component.py), [compose/dsl.py](../../src/compose/dsl.py) | Useful primitives; local invalidation and identity need hardening. |
| Widget configuration | [component/_component_base.py](../../src/component/_component_base.py) and component modules | Separate from lifecycle components, but the public name `Component` collides. |
| Retained tree | [layout/node.py](../../src/layout/node.py), [reactivity/reconcile.py](../../src/reactivity/reconcile.py) | Powerful but a large mutable cross-cutting object. |
| Layout | [layout/engine.py](../../src/layout/engine.py) | Broad coverage; no formal custom-measure contract comparable to `Measurable`/`Placeable`. |
| Rendering | [rendering/tree_painter.py](../../src/rendering/tree_painter.py), [rendering/backend.py](../../src/rendering/backend.py) | Clear recursive pipeline; no dirty-region or retained paint cache. |
| Input/focus | [integrations/dispatcher.py](../../src/integrations/dispatcher.py), [integrations/events.py](../../src/integrations/events.py) | Normalized input exists; propagation and platform accessibility boundaries are incomplete. |
| Theme/tokens | [core/theme.py](../../src/core/theme.py), [core/design_rules.py](../../src/core/design_rules.py), [themes/theme.py](../../src/themes/theme.py) | Two theme systems and overlapping token owners. |

## Main architectural risks

1. **Two component concepts.** The dataclass widget base and reactive lifecycle `Component` have different responsibilities but collide at the public naming level.
2. **Two theme concepts.** `NativeTheme`/`LocalTheme` and legacy global `themes.Theme` can diverge. `LayoutRules` also owns overlapping metrics.
3. **Mutable god object.** `LayoutNode` contains declarative properties, geometry, runtime interaction state, accessibility data, animation state, and derived fields.
4. **Recomposition granularity.** `RecomposeScope.invalidate()` bubbles child invalidation to a parent, losing the main performance benefit of local recomposition.
5. **API surface without uniform implementation.** `CatalogComponent` and aliases expose a broad catalog while many names are generic role shells.
6. **Native confidence gap.** The test suite is pure Python and CI runs unit tests only; SDL, Skia, DPI, IME, clipboard, OS accessibility, and real event loops are not covered.

## Runtime lifecycle

`NativeRuntime` builds a root, binds invalidation, lays out, paints, and stops by disposing the root scope. `Activity` adds lifecycle, `ViewModelStore`, and saved state. Navigation owns per-entry stores and lifecycle objects. This is a sound foundation, but ownership rules for effects, background updates, cancellation, and runtime-thread dispatch need to be explicit before production use.

## Verified strengths

- Retained-tree reconciliation preserves selected runtime fields and validates duplicate sibling keys in [reactivity/reconcile.py](../../src/reactivity/reconcile.py).
- State updates are equality-aware and subscriber-based in [reactivity/state.py](../../src/reactivity/state.py).
- A scheduler, batching, lifecycle, saved state, navigation, modifiers, semantic fields, and adaptive layout APIs already exist.
- Optional native dependencies are separated in [pyproject.toml](../../pyproject.toml).

## Unknowns

- Frame time, allocation rate, memory retention, and input latency on real SDL/Skia workloads.
- Correctness on all supported operating systems and mixed-DPI monitors.
- Whether every component's documented visual and interaction behavior matches implementation.
- Native UIA, NSAccessibility, or AT-SPI exposure.

