# Universal design and rendering foundation

**Status:** Engineering programme; the capabilities below are targets unless explicitly marked current.

## Implementation status

The first public custom-graphics slice is now implemented on this branch:

- `yuktara_ui.native.graphics.Path`: immutable move/line/quadratic/cubic/close path builder.
- `Paint`: validated ARGB fill/stroke model.
- `LinearGradient` and `RadialGradient`: validated multi-stop gradient models, dispatched through native Skia gradient primitives.
- `CanvasContext`: application-facing drawing facade for shapes, paths, text, images, clipping and local transforms. `CustomPaint` supplies component-local coordinates with an automatic origin translation and viewport clip; `saved()`, `transformed()` and `clipped_rect()` provide exception-safe drawing scopes.

### Vector gradients and path clipping

The custom drawing facade supports vector-path fills and scoped vector clipping:

```python
from yuktara_ui import LinearGradient, Path

shape = (
    Path().move_to(20, 0)
    .line_to(180, 20)
    .line_to(140, 120)
    .line_to(0, 80)
    .close()
)

gradient = LinearGradient(
    (0xFF18263D, 0xFF6B9BD2),
    start=(0, 0),
    end=(180, 120),
)

with canvas.clipped_path(shape):
    canvas.draw_gradient_path(shape, gradient)
    draw_detail_layers(canvas)
```

Linear gradients accept optional explicit `start` and `end` coordinates. If omitted, they use the rectangle or path bounds and the existing `vertical` setting. The renderer uses Skia shaders and intersects path clips with the current clip; `clipped_path()` restores the prior clip automatically when the block exits, including exceptional exits.

- `CustomPaint`: retained layout component that invokes an application painter with the safe drawing facade.
- `Align`: independent horizontal and vertical placement (`START`, `CENTER`, `END`, `STRETCH`) without manual offsets.
- `SizedBox`: fixed and min/max dimensions for predictable component geometry and touch targets.
- `GridOverlay`: optional native drawing layer for column, gutter, margin and baseline inspection during development.
- The types are re-exported through `yuktara_ui.native` and the compatibility top-level `yuktara_ui` namespace.

This is an initial vector/custom-paint contract, not the complete graphics programme. Gradient paints, explicit transform scopes and path clipping are implemented. Advanced stroke dash/cap/join configuration, animation integration, transform-aware custom-object interaction mapping and specialized graph/chart surfaces remain follow-up work. The branch must pass CI and visual/native checks before this API is considered validated.

## Goal

Yuktara UI must be able to reproduce materially different product interfaces without requiring application teams to modify the renderer or write backend-specific drawing code. The supported design space includes conventional business applications, mobile-inspired desktop interfaces, dashboards, editors, node graphs, diagramming tools, creative applications, media surfaces and data-heavy workspaces.

This is not a promise that every design can be expressed by a fixed set of prebuilt widgets. The framework must provide a small, composable visual language, a stable custom-paint escape hatch, and specialized retained renderers for workloads whose interaction or performance model differs from ordinary layout.

## Existing foundation

The repository already provides substantial building blocks:

- Retained `LayoutNode` trees and backend-neutral layout/geometry.
- Flex rows/columns, stack, grid, wrapping, responsive and adaptive composition.
- Native SDL3 input dispatch, pointer capture, keyboard focus and accessibility metadata.
- Skia raster rendering, image and SVG drawing, text shaping, clipping, opacity layers, linear/radial gradients, strokes, lines, circles, shadows and backdrop blur.
- Shared semantic design tokens, light/dark/high-contrast themes and reusable native widgets.
- A `paint_callback` hook on layout nodes for specialized drawing.

These features are a foundation, not proof that the entire design surface is complete. The initial public custom-graphics API now exists, but it is deliberately narrower than the complete target contract described below.

Try the native drawing showcase with `python -m examples.custom_graphics_showcase`. It demonstrates vector paths, linear/radial gradients and text through the public API.

## Target architecture

### 1. Design system layer

Provide typed, composable values for:

- Color: ARGB/RGBA, semantic roles, alpha, state colors and color interpolation.
- Paint: solid fill, linear/radial gradients, image/shader paint, fill/stroke styles and stroke caps/joins.
- Shape: rectangle, continuous rounded rectangle, circle/ellipse, line, polyline, polygon and reusable path.
- Effects: elevation shadows, inner shadows where supported, blur, backdrop blur, opacity and blend modes.
- Typography: family/fallback, variable-font axes, weight, width, optical size, tracking, line-height, paragraph styles and shaped runs.
- Geometry: logical units, constraints, insets, alignment, transforms and clipping.
- Motion: duration, easing, spring, keyframes, reduced-motion behavior and frame-clock integration.

Keep tokens semantic and themeable. Do not bake one visual style (Apple, Material, glass, flat, skeuomorphic or branded) into the renderer.

### 2. Composition layer

Continue to use retained layout nodes for ordinary UI. The stable public composition API must cover:

- Fluid constraints, flex, wrap, grid, stack, overlays and multi-pane workspaces.
- Breakpoints and width/height adaptive composition.
- Reusable components, slots/content, themes, variants and state.
- Navigation, dialogs, menus, popovers, tooltips and command surfaces.
- Accessibility semantics, focus order, keyboard operation and touch/pointer targets.

A design should be buildable by composing these primitives; application code should not need to know SDL3 or Skia.

### 3. Custom graphics layer

Create a supported public drawing API rather than asking application developers to reach into `renderer.canvas` or depend on private Skia objects.

Current API shape (initial implementation):

```python
from yuktara_ui import *

@screen
def Visual():
    Column(
        Text("Custom visual"),
        CustomPaint(
            painter=draw_visual,
            height=320,
            accessibility_label="Custom vector illustration",
        ),
    )
```

The current drawing context exposes a backend-neutral subset; extend it without leaking backend objects:

- `save()` / `restore()` plus exception-safe `saved()`, `transformed()` and `clipped_rect()` scopes.
- `draw_path()`, `draw_line()`, `draw_shape()`, `draw_text()`, `draw_image()`.
- `fill()` / `stroke()` with typed paint and gradient values.
- Logical bounds, pixel scale and theme access.
- Deterministic disposal and explicit cache ownership.

Do not expose a raw Skia canvas as the stable public contract. A Skia escape hatch may exist as an explicitly backend-specific advanced API, but must be isolated and documented as non-portable.

### 4. Specialized visual surfaces

Build these as reusable framework modules over the graphics and input layers:

| Module | Required capabilities |
|---|---|
| Graph / node canvas | Spatial index, pan/zoom, node selection/drag, Bézier edges, snapping, minimap, keyboard navigation |
| Charts | Cartesian and polar scales, axes, labels, legends, tooltips, selection and streaming updates |
| Diagram canvas | Paths, connectors, handles, grouping, alignment guides, snapping and export |
| Rich editor surface | Text shaping, selection geometry, inline objects, caret/IME and accessibility bridge |
| Media surface | Image/video frame presentation, crop, transforms, overlays and timeline primitives |
| Data visualization | Large-data decimation, viewport culling, hit testing and stable color scales |

Specialized surfaces must not be implemented as thousands of ordinary widgets when a retained drawing scene is the correct model.

## Engineering sequence

### Phase A — Public graphics contract

1. Add typed path/paint/gradient/stroke/transform models.
2. Add a backend-neutral `Canvas` drawing context and `CustomPaint` layout component.
3. Validate numeric inputs, clipping, save/restore balance and resource ownership.
4. Add CPU Skia implementation first; preserve backend capability discovery and CPU fallback.
5. Add API docs and a showcase that uses only public Yuktara imports.

**Exit gate:** applications can create a custom vector illustration using only public APIs; renderer internals are not imported by the example.

### Phase B — Visual fidelity primitives

1. Complete path geometry, joins/caps/dashes and gradient strokes.
2. Add blend/compositing modes and explicit offscreen layers.
3. Add transform nodes and reusable clipping/masking.
4. Audit variable font support, fallback, complex-script shaping and text metrics.
5. Add effect caching and invalidation without changing visual output.

**Exit gate:** visual regression suite covers geometry, alpha, clipping, gradients, typography and effects at multiple pixel scales.

### Phase C — Interaction and motion

1. Add local coordinate transforms and inverse transforms for hit testing.
2. Add pointer capture, hover, drag, wheel/trackpad zoom and keyboard interaction to custom surfaces.
3. Integrate animations with the host frame clock and reduced-motion settings.
4. Add focus and accessibility semantics for custom visual objects.

**Exit gate:** interaction works under resize, DPI changes, cancellation, keyboard-only use and accessibility-tree inspection.

### Phase D — Specialized renderers

Implement GraphCanvas first, then charts and diagram surfaces. Each module gets a data model, renderer, interaction controller, accessibility representation, examples and benchmarks.

**Exit gate:** graph interactions are smooth with 1k nodes / 5k edges on the reference development machine, with measured frame-time and memory budgets. This is a target to benchmark, not a current performance claim.

### Phase E — Production hardening

- Verify CPU and opt-in GPU parity; do not make GPU the default without cross-platform benchmark evidence.
- Test Windows, Linux and macOS, high-DPI and mixed-DPI displays.
- Add visual snapshots and golden-image diffs at 1x, 1.25x, 1.5x and 2x.
- Test keyboard, mouse, pen and touch where supported.
- Document performance budgets, threading, cache lifetime and extension points.
- Keep public API compatibility and migration notes.

## Non-negotiable design and engineering rules

1. No HTML, CSS, DOM, browser or WebView rendering.
2. Widgets and application code depend on backend-neutral contracts, never SDL3/Skia internals.
3. CPU raster remains the reliable reference implementation; GPU paths are opt-in until proven.
4. Every new visual primitive has validation, unit tests and visual regression coverage.
5. Every interactive primitive has hit testing, keyboard behavior, cancellation semantics and accessibility metadata.
6. Responsive behavior is tested at compact, medium and expanded sizes, including extreme aspect ratios.
7. Benchmark before replacing algorithms or changing renderer defaults.
8. Prefer composition and shared primitives over one-off components or app-specific drawing hacks.

## Definition of done

Yuktara UI is ready to claim broad design freedom only when:

- The public API can draw custom paths, shapes, images, text and gradients without private imports.
- Developers can compose and theme distinct visual languages without forking widgets.
- Transform-aware hit testing and custom-surface interaction are supported.
- Graph, chart and diagram surfaces are reusable framework modules.
- The showcase gallery demonstrates both standard widgets and custom visual surfaces.
- CI validates unit behavior, screenshots, wheel installation and native integration.
- Cross-platform limitations are explicit; no capability is advertised as production-ready before its platform checks pass.
