# Yuktara UI source architecture

## Package map

The Python implementation is organized into direct packages under `src/`.
Each package owns a distinct part of the UI stack:

| Package | Owns |
|---|---|
| `assets/` | Bundled fonts, icons, and their licenses |
| `component/` | Public components and their shared construction helpers |
| `compose/` | Composition state, Activity/ViewModel lifecycle, navigation, saved state, modifiers, animations, and runtime orchestration |
| `core/` | Shared design rules, accessibility, document, and typography models |
| `dependencies/` | Optional native-runtime discovery and installation |
| `integrations/` | SDL3 windows, input events, dispatch, and platform bridges |
| `layout/` | Backend-neutral geometry, retained nodes, and layout algorithms |
| `reactivity/` | Component lifecycle, reconciliation, scheduling, and observable state |
| `rendering/` | Renderer contracts, Skia rendering, and retained-tree painting |
| `text/` | Paragraph layout, shaping, line breaking, and text measurement |
| `themes/` | Semantic colors, tokens, and theme APIs |

Keep Python implementations in their owning package. Public imports should
come from these packages rather than from source-root modules or duplicated
implementations.

## Import and ownership rules

- Shared geometry, layout, event models, and state stay backend-neutral.
- Components may depend on core models and layout primitives, but not on SDL3
  or Skia implementations.
- Integrations may depend on rendering interfaces; rendering backends must not
  depend on the SDL event host.
- Keep Skia-specific operations in rendering and text-measurement code, and
  SDL3-specific operations in integrations.
- Keep bundled resources under `assets/` and load them through package
  resources rather than paths tied to a developer checkout.
- Do not add compatibility re-exports or a second implementation for an alias.

## Runtime pipeline

1. Application code builds a retained `LayoutNode` tree from components.
2. `Component` owns lifecycle and reconciles compatible nodes by key.
3. `LayoutEngine` measures intrinsic content and arranges absolute logical-pixel bounds.
4. `LayoutTreePainter` paints backgrounds and text, applying nested clip regions.
5. `SkiaRenderer` renders frames; the SDL3 integration presents them and
   dispatches normalized input events.

## Component architecture

`component/` is split by responsibility: layout containers, display primitives,
buttons, surfaces, data display, selection controls, tabs, text input,
navigation, overlays, pickers, and higher-level patterns. Shared component
helpers and icon lookup live alongside those implementations. Keep dependency
direction one-way: shared helpers and layout primitives at the bottom, leaf
components above them, and composed patterns at the top.

## Validation policy

Unit tests validate pure Python behavior and injected interfaces. Hardware and
window integration must be validated separately on Windows, Linux, and macOS
with actual SDL3 and Skia builds.

See [the public API plan](docs/architecture/PUBLIC_API_PLAN.md) for the
proposed Compose-inspired authoring model, public ownership map, compatibility
rules, and implementation gates. The plan does not itself authorize runtime
changes or API removals.
