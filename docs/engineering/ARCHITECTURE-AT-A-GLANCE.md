# Yuktara UI — Architecture at a glance

This page is a short orientation map. The detailed architecture remains in `../ARCHITECTURE.md` and the module-specific guides.

## Runtime path

```text
Application code
  -> Public API
  -> Widgets and modifiers
  -> Composition and state
  -> Layout engine
  -> Retained layout nodes
  -> Tree painter
  -> Renderer backend
  -> SDL3 window / display
```

Input travels from the platform event layer through the input dispatcher to the target node and its callbacks. State changes can schedule recomposition and a new frame.

## Responsibility boundaries

| Area | Owns | Must not own |
|---|---|---|
| Widgets | Component API, semantics, visual intent | GPU commands or platform window loops |
| Compose/reactivity | State, composition, scheduling | Pixel rasterization |
| Layout | Measurement, constraints, geometry | Skia canvas operations |
| Retained nodes | Arranged UI data and relationships | Platform-specific resources |
| Painter | Traversal, draw order, inherited paint state | Component business logic |
| Renderer | Drawing, clipping, raster and GPU effects | Widget state management |
| Platform | Window, input and display lifecycle | Design-system decisions |
| Text | Shaping and measurement | Widget-specific layout policy |

## Important source of truth

- Public API: package `__init__.py` exports.
- Design tokens: canonical token source and generator.
- Geometry: `native/design_math.py`, `native/layout/geometry.py` and surface geometry.
- Rendering contract: `native/rendering/backend.py`.
- Runtime dispatch: `native/compose/dispatchers.py` and scheduler/runtime modules.
- Expected behavior: tests under `tests/native/`.

## Change rule

Before moving or splitting a module, inspect imports, public exports, packaging rules, runtime resource paths, examples and tests. Prefer compatibility re-exports when a public import path must remain stable.
