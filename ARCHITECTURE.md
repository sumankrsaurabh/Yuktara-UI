# Yuktara UI native architecture boundary

## Package map

The implementation is divided by responsibility; these folders are not
parallel implementations of the same API.

| Package/module | Owns |
|---|---|
| `yuktara_ui/` | Public compatibility exports, generated token constants, and shared design rules |
| `native/compose/` | Composition locals, remembered state, animations, runtime orchestration, and concise DSL aliases |
| `native/core/` | Theme, typography, document pagination, and accessibility domain models |
| `native/layout/` | Backend-neutral geometry, retained nodes, constraints, and layout algorithms |
| `native/reactivity/` | Component lifecycle, reconciliation, scheduling, and observable state |
| `native/rendering/` | Backend contracts and retained-tree painting |
| `native/platform/` | SDL3 host, event decoding, dispatch, and platform-to-renderer bridge |
| `native/text/` | Paragraph layout, shaping, line breaking, and text measurement interfaces |
| `native/widgets/` | Public component implementations, split into focused modules |
| `native/dependencies/` | Optional native-runtime discovery and installation |

The `native` modules alongside these packages are intentional service
boundaries and public import facades: for example, `native/runtime.py`
re-exports the Compose runtime, `native/renderer.py` exposes rendering types,
and `native/theme.py` exposes the core theme. Keep these stable paths for
applications; implementation code should live with its owning package.

## Import and ownership rules

- Shared design tokens are generated once at `yuktara_ui/_generated_design_tokens.py` from `native/design_tokens.json`.
- Core/layout/reactivity code must not depend on widgets or platform adapters.
- Widgets may depend on core models and layout primitives, but not on SDL3 or Skia implementations.
- Platform adapters may depend on rendering interfaces; rendering backends must not import the SDL event host.
- `native/__init__.py` and `yuktara_ui/__init__.py` are public export facades, not implementation modules.
- Keep compatibility re-exports only for established public paths; do not add a second module for an alias when an existing canonical module already owns the API.

## Runtime pipeline

1. Application build function returns a retained `LayoutNode` tree.
2. `Component` owns lifecycle and reconciles compatible nodes by key.
3. `LayoutEngine` measures intrinsic content and arranges absolute logical-pixel bounds.
4. `LayoutTreePainter` paints backgrounds/text and enters nested clip regions for scroll viewports.
5. `SkiaRenderer` owns a CPU raster surface and exports a snapshot.
6. `skia_bridge` converts the snapshot to RGBA8 and `SDL3Window` presents it.
7. `SDL3EventDecoder` normalizes SDL events; `InputDispatcher` routes pointer/wheel/touch interactions.

## Separation rules

- Layout, event models, state, reconciliation, and dispatch must remain backend-neutral.
- Skia-specific operations stay inside the renderer and text measurement adapter.
- SDL3-specific operations stay inside `platform/sdl3.py` and `platform/sdl3_events.py`.
- Do not reintroduce HTML/CSS/DOM/webview rendering into this package.

## Validation policy

Unit tests validate pure Python behavior and injected interfaces. Hardware/window integration must be validated separately on Windows, Linux, and macOS with actual SDL3 and skia-python builds.


## Component architecture

Built-in widgets in `yuktara_ui.native.widgets` create retained `LayoutNode` trees.
They do not call SDL3 or Skia directly. The `NativeTheme` semantic token palette
feeds the painter, while `accessibility.py` translates annotated nodes to an
OS-neutral semantic tree. See `docs/native-component-library.md`.

The widget package is split by responsibility:

| Module | Contents |
|---|---|
| `_base` | `_node`, `_text_node` and `_insets`, the shared helpers that build `LayoutNode` trees |
| `_keys` / `_keycodes` | Shared SDL keycode and modifier constants; `_keycodes` preserves the internal compatibility path |
| `containers` | `Spacer`, `row`, `column`, `stack`, `Container`, `Grid`, `GridItem`, `Positioned`, `FlowRow`, `FlowColumn`, `GoldenSplit` |
| `display` | `Text`, `Label`, `RichText`, `Icon`, `Divider`, `Avatar`, `Image`, `Box`, `Center` |
| `buttons` | `Button`, `IconButton`, `FloatingActionButton` |
| `surfaces` | `Surface`, `Card`, `AppBar`, `ListTile` |
| `data_display` | `Badge`, `Chip`, `ProgressBar`, `DataTable`, `ScrollView`, `Accordion` |
| `selection` | `Checkbox`, `Switch`, `RadioGroup`, `SegmentedControl`, `Slider` |
| `tabs` | `TabItem`, `Tabs` |
| `text_input` | `TextField`, `TextArea` |
| `dropdown` | `Dropdown` |
| `adaptive` | `Responsive`, `ResponsiveVariant`, `AdaptiveLayout`, `AdaptiveVariant` |
| `navigation` | `NavigationItem`, `NavigationDrawer`, `NavigationScaffold` |
| `panes` | `AdaptiveWorkspace`, `ListDetailItem`, `ListDetailPane` |
| `data_views` | `Table`, `TreeItem`, `TreeView` |
| `pickers` | `Calendar`, `DatePicker`, `FilePicker` |
| `overlays` | `Alert`, `Dialog`, `Popover`, `Tooltip`, `ContextMenu`, `MenuItem`, `Toast` |
| `extended`, `patterns`, `lazy` | Higher-level form/layout patterns, reusable status/content patterns, and virtualized lists |
| `_lucide` | Shared icon lookup and SVG node creation |

`widgets/core.py` and `widgets/advanced.py` are compatibility modules that
re-export the names they used to define, so existing
`yuktara_ui.native.widgets.core` and `yuktara_ui.native.widgets.advanced`
imports keep working. New code should import from `yuktara_ui.native.widgets`
or `yuktara_ui.native`.

Dependency direction: shared helpers (`_base`, `_keys`, `_lucide`) sit at the
bottom; leaf widgets build on those and layout primitives; higher-level widgets
compose lower-level widgets. `widgets/__init__.py` is the export facade only.
Keep implementation in its owning module and avoid circular imports between
widget modules.
