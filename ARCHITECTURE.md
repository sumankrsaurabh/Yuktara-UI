# Yuktara UI native architecture boundary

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
- Preserve the old runtime only in its separate branch/distribution; this source package is the native 2.x line.

## Validation policy

Unit tests validate pure Python behavior and injected interfaces. Hardware/window integration must be validated separately on Windows, Linux, and macOS with actual SDL3 and skia-python builds.


## Native component library (2.2 development)

Built-in widgets in `yuktara_ui.native.widgets` create retained `LayoutNode` trees.
They do not call SDL3 or Skia directly. The `NativeTheme` semantic token palette
feeds the painter, while `accessibility.py` translates annotated nodes to an
OS-neutral semantic tree. See `docs/native-component-library.md`.

## Widget module layout

Built-in widgets live in focused modules under `yuktara_ui`:

| Module | Contents |
|---|---|
| `_base` | `_node`, `_text_node` and `_insets`, the shared helpers that build `LayoutNode` trees |
| `_keys` | SDL keycode and modifier constants shared by keyboard-driven controls |
| `containers` | `Spacer`, `row`, `column`, `stack`, `Container`, `Grid`, `GridItem`, `Positioned`, `ScrollView` |
| `display` | `Label`, `RichText`, `Badge`, `Divider`, `ProgressBar`, `Avatar`, `Image` |
| `buttons` | `Button`, `IconButton`, `FloatingActionButton`, `Chip` |
| `surfaces` | `Surface`, `Card`, `AppBar`, `ListTile` |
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

`widgets/core.py` and `widgets/advanced.py` are compatibility modules that
re-export the names they used to define, so existing
`yuktara_ui.native.widgets.core` and `yuktara_ui.native.widgets.advanced`
imports keep working. New code should import from `yuktara_ui.native.widgets`
or `yuktara_ui.native`.

Dependency direction: `_base` and `_keys` import nothing from the widget
package; `containers` imports `_base`; `display`, `surfaces`, `data_views`
and `pickers` build on `_base` and `containers`; `adaptive` builds on `_base`;
`navigation` and `panes` build on `adaptive`; `tabs` builds on `display`.
Widget modules must not import each other in a cycle.
