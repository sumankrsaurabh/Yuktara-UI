# Executive summary

## Overall assessment

**Status: Amber — promising experimental foundation, not yet production-ready as a general-purpose UI framework.**

Yuktara already has a native SDL/Skia path, retained layout tree, reactive state, reconciliation, modifiers, semantics, themes, adaptive layout, lifecycle/ViewModel/navigation work, optional dependency separation, and a growing test foundation. The direction is viable and does not require a rewrite.

The central risk is contract ambiguity: two component abstractions, two theme systems plus overlapping layout rules, a large mutable `LayoutNode`, coarse invalidation, catalog shells that look more specialized than they are, and no native/accessibility/visual regression confidence lane.

## Highest-priority risks

1. **Release evidence:** the inspected tree was dirty and the selected environment could not run pytest. Resolve this before using test or benchmark claims.
2. **Composition correctness/performance:** child invalidation bubbles to parents, while identity and effect threading need stronger contracts.
3. **Ownership:** `LayoutNode`, `Component`, and theme/token responsibilities are spread across layers.
4. **Production behavior:** native rendering, platform events, accessibility, DPI, IME, clipboard, and shutdown are not covered by unit-only CI.
5. **API trust:** the component catalog is broad, but a generic `CatalogComponent` does not provide the same contract as a specialized control.

## Recommended direction

Adopt an incremental Compose-inspired architecture with Yuktara's native identity:

```text
one public composition model -> explicit identity/local invalidation
  -> immutable component configuration + owned runtime state
  -> explicit measure/layout/place contract
  -> one token/theme provider and component recipes
  -> deterministic event/focus/effect ownership
  -> fake, golden, native, accessibility, performance test layers
```

Do not expand the catalog or pursue advanced renderer work until Phases 1 and 2 are stable. Use [weather_app.py](../../examples/weather_app.py) as an end-to-end acceptance workload after its dependencies are covered, not as proof of production readiness.

## Immediate decisions

- Freeze new public component names until a conformance checklist exists.
- Select one canonical app/composition path and label all others.
- Decide the public distinction between widget configuration and lifecycle instance.
- Consolidate theme/token ownership while retaining compatibility adapters.
- Define supported platforms and native test expectations.
- Make clean, reproducible CI the first release gate.

## Deliverables

- [Current architecture](./01-current-architecture.md)
- [Component audit](./02-component-audit.md)
- [Design-system audit](./03-design-system-audit.md)
- [Performance audit](./04-performance-audit.md)
- [Developer-experience audit](./05-developer-experience.md)
- [Testing and quality](./06-testing-and-quality.md)
- [Industry comparison](./07-industry-comparison.md)
- [Prioritized improvements](./08-prioritized-improvements.md)
- [Implementation roadmap](./09-implementation-roadmap.md)

