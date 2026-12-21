# Yuktara Framework 2.0 — Phase 1 Architecture Audit

> **Implementation update (2026-12-14):** This is a historical ownership
> baseline. Follow-on work now provides nested composable identity, explicit
> `ComponentInstance`, lifecycle/navigation/saved-state APIs, scope effects,
> derived state, base-enforced component modifiers, and declaring-module
> identity for generated catalog classes. Current behavior and
> remaining gates are tracked in the [public API plan](PUBLIC_API_PLAN.md) and
> [API specification](API_SPECIFICATION.md).

**Status:** Proposed ownership and API contracts; no Phase 2 runtime redesign
has started.  
**Baseline:** package `3.3.0.dev0`, current working tree, 2026-12-13.  
**Audit trail:** [Phase 0 repository audit](../architecture-audit.md).

## Executive decision

Retain the existing public widget, theme, runtime, and renderer APIs as
compatibility surfaces. Define one owner per responsibility rather than merging
types that happen to share a name:

- `component.Component` owns widget configuration and `build()`.
- A runtime component instance owns mount/rebuild/unmount; the current
  `reactivity.Component` is that lifecycle wrapper and should be renamed
  internally only after a compatibility alias exists.
- `core.theme.NativeTheme` is the canonical theme for native composition.
- `run_app` is the high-level application entry; `DesktopApp` is its window
  host and `NativeRuntime` is the lower-level runtime.
- `RenderBackend` is the runtime/painter boundary; `SkiaRenderer` remains the
  default concrete implementation.
- Explicitly implemented components own real behavior. `component_type()`
  products are catalog shells and must not be presented as specialized
  controls without a separate implementation.

These are Phase 1 decisions only. Public names are not removed, package
metadata is unchanged, and the proposed API is not yet a guarantee of
implemented Phase 2 behavior.

Follow-on collection work replaces generic behavior for `LazyVerticalGrid`,
`LazyHorizontalGrid`, `Gallery`, `SelectableListItem`, `ImageGallery`,
`ImageCarousel`, and the table row/cell/header/footer primitives. These
collections currently build eagerly; virtualization and richer gesture
behavior remain outside their contract.

The chart family has also been migrated: radar/scatter/bubble shells now paint
their supplied data, and legend, tooltip, axis, gridline, and crosshair names
build purpose-specific nodes. Hover-driven tooltip placement and formatted
axis scales are not part of this implementation.

## Ownership conflicts

### Component base and lifecycle wrapper

| Surface | Existing responsibility and imports | Recommendation and safe migration |
|---|---|---|
| `component._component_base.Component`, re-exported as `component.Component` and through `component._base` | Dataclass base for public widgets. Owns `theme`, `key`, and `modifier`, validates these values, and provides `apply_modifier()`. Specialized controls subclass it and implement `build()`. It has no mount or state-subscription lifecycle. | Keep as the canonical public widget base. Do not mix runtime mount state into widget configuration. |
| `reactivity.component.Component`, re-exported as `reactivity.Component` | Owns a build callback, current `LayoutNode`, `mount`, `rebuild`, `invalidate`, `bind_state`, reconciliation, subscriptions, and `unmount`. `NativeRuntime` instantiates it around the root builder. | Treat it as a runtime `ComponentInstance`; a future explicit name may become canonical internally. Keep `reactivity.Component` as an alias/adapter through migration. Do not merge it with the widget base. |

Both names are public and have distinct constructor contracts. An immediate
rename or inheritance change would break widget constructors and runtime
clients. The compatibility plan keeps both imports valid while making the
ownership distinction explicit.

### Theme ownership

| Surface | Existing responsibility and imports | Recommendation and safe migration |
|---|---|---|
| `core.theme.NativeTheme` | Frozen semantic tokens, validation, light/dark/high-contrast and palette factories, explicit overrides, and typography/layout rules. `LocalTheme` provides it through composition. Used by components, `DesktopApp`, `run_app`, and `Modifier`. | Canonical theme for the native component system and new APIs. Prefer explicit theme parameters and `LocalTheme`; avoid process-global theme state. |
| `themes.theme.Theme`, re-exported as `themes.Theme` | A separate frozen token bundle (`Palette`, `Spacing`, `Radius`, `Sizes`, `Typography`, `Motion`, `Shadows`) plus process-global `current_theme`, `set_theme`, and listeners. Native components do not observe this global. | Retain as a legacy public token API. Do not silently coerce it to `NativeTheme`; add an explicit, tested adapter only if migration needs it. |
| `themes.NativeTheme` and `themes.theme.NativeTheme` | Lazy compatibility re-exports of `core.theme.NativeTheme`. | Preserve as import aliases. |

`core.colors.ColorTheme.to_native_theme()` is an existing explicit converter
from `ColorTheme`; it does not convert legacy `themes.Theme`. Conversion from
the latter may be lossy and needs a documented mapping.

### Application entry and composition styles

| Surface | Existing responsibility and imports | Recommendation and safe migration |
|---|---|---|
| `compose.application.run_app(screen, ...)` | Validates a callable root builder and window options, creates `DesktopApp`, then runs it. The root builder must return `LayoutNode`. | Canonical high-level entry for the current public API. Preserve its positional `screen` call and options. Do not add a second required entry point in Phase 1. |
| `compose.runtime.DesktopApp` | Configures window/theme/renderer options, creates an SDL3 window and `SkiaRenderer`, wraps the root builder with theme locals, and owns the host loop. | Keep as the configurable desktop host. It is not the composition engine or a widget base. |
| `compose.runtime.NativeRuntime` | Accepts a root builder and a renderer, owns the runtime `reactivity.Component`, layout, paint, input, scheduling, and stop lifecycle. | Keep as the lower-level runtime API. Its remaining Skia-specific branches are an abstraction gap, not a reason to replace Skia. |
| `compose.dsl.Composable` and `UI` | Object-oriented wrapper using `RecomposeScope`, `remember`, and widget factories. `build()` returns a node and is callable. | Preserve as a compatibility facade over function composition. |
| `reactivity.state.composable`, re-exported by `compose.state` | Decorates a function returning a `LayoutNode`; nested calls retain scopes by parent, call site, and optional key. | Implemented and documented in the public API plan; remains experimental until keyed reorder, conditional removal, and exception behavior have full compatibility coverage. |

Both `run_app` and `DesktopApp.run` can receive a callable that returns a
`LayoutNode`, including `Composable.build` and the current `@composable`
wrapper. `NativeRuntime` remains directly constructible for headless tests.
Phase 1 fixes a stale import in `compose.dsl` so its documented `Composable`
path can be imported and built; no new lifecycle semantics are introduced.

### Rendering abstraction

`rendering.RenderBackend` is a runtime-checkable protocol for basic immediate
drawing (`clear`, rectangles, text, save/restore, clipping). The tree painter
uses `getattr` for optional effects such as layers, shadows, images, and blur,
but shaped glyph runs require `draw_glyph_run()` and raise when unsupported.
`RendererCapabilities` describes optional backend features.

`NativeRuntime` accepts the protocol but still checks for concrete
`SkiaRenderer` to construct a text measurer and resize the renderer.
`DesktopApp` creates `SkiaRenderer` directly and the SDL bridge consumes its
Skia surface. The canonical boundary is therefore the protocol plus explicit
capability contracts; Skia remains the default backend and its implementation
is retained. Migration should inject text measurement and formalize resize and
shaped-text capabilities before removing concrete checks.

### Specialized components and generated catalog shells

Specialized components have their own implementation and own behavior, for
example `Button`, `IconButton`, `TextField`, `Checkbox`, `Tabs`, `Calendar`,
`Dialog`, `Row`, `Column`, `Grid`, and `ProgressBar`. Their behavior and
semantics are implemented in component-specific code.

The current source contains **135 `component_type()` call sites producing 133
distinct names**. Every generated class derives from `CatalogComponent`; the
factory only sets a name, a generic role, and positional-field metadata.
`CatalogComponent.build()` supplies a shared visual/semantic shell, not a
per-control implementation. The generated `Responsive` and `ResponsiveVariant`
names are shells; responsive layout selection is implemented on layout nodes
and in the layout engine, not by those component classes.

Some roles delegate to real components (`field` to `TextField`, `progress` to
`ProgressBar`, `icon_button` to `IconButton`, `image` to `Image`, and
`button`/`link` to `Button`). Text and badge-like roles produce basic nodes.
These are adapters, not evidence that every generated name implements the
feature implied by its name. `chart` draws a generic bar preview, `media` draws
a static preview with a play button, and generic surface/row/navigation/dialog
and utility roles do not implement domain-specific behavior such as navigation,
modal lifecycle, hardware access, animation, or accessibility services.

The factory inventory below is the complete set of literal names found in the
current source; every entry is a generated catalog shell:

| Module | Generated names |
|---|---|
| `accessibility` | `Semantics`, `ContentDescription`, `FocusManager`, `FocusRequester`, `KeyboardActions`, `AccessibilityHeading`, `LiveRegion`, `HighContrastMode`, `ReducedMotion`, `TextScale`, `RTLContainer`, `TooltipProvider`, `ErrorBoundary` |
| `adaptive` | `AdaptiveLayout`, `AdaptiveVariant`, `Responsive`, `ResponsiveVariant`, `AdaptiveNavigation`, `ResponsiveGrid`, `ResponsiveContainer`, `WindowInsets`, `SafeArea` |
| `charts` | `RadarChart`, `ScatterChart`, `BubbleChart`, `ChartLegend`, `ChartTooltip`, `Axis`, `GridLines`, `Crosshair` |
| `data_display` | `Tag`, `Pill`, `Ribbon`, `TimelineIndicator` |
| `data_views` | `TableRow`, `TableHeader`, `TableFooter`, `TableCell` |
| `display` | `ImagePlaceholder` |
| `extended` | `Form`, `Scaffold`, `DisclosureGroup` |
| `forms` | `InputAccessory` |
| `gestures` | `SwipeToDismiss`, `SwipeToReveal`, `Draggable`, `DragHandle`, `Reorderable`, `PullToRefresh`, `Zoomable`, `ScrollContainer`, `HorizontalPager`, `VerticalPager`, `SwipeablePager`, `Dismissible`, `TouchTarget`, `Hoverable`, `Focusable` |
| `lazy` | `BoxWithConstraints`, `LazyVerticalGrid`, `LazyHorizontalGrid`, `LazyStaggeredGrid`, `StickyHeader`, `StickyFooter`, `MasonryGrid`, `Carousel`, `Gallery` |
| `lists` | `SelectableListItem`, `SwipeableListItem`, `ReorderableList`, `ExpandableList`, `GroupedList`, `Carousel`, `Gallery` |
| `media` | `AvatarBadge`, `ImageGallery`, `ImageCarousel`, `VideoPlayer`, `MediaControls`, `QRCode`, `Barcode`, `MapView` |
| `motion` | `AnimatedVisibility`, `AnimatedContent`, `AnimatedContainer`, `Crossfade`, `ExpandTransition`, `FadeTransition`, `SlideTransition`, `ScaleTransition`, `RotationTransition`, `SharedElement`, `MotionLayout`, `Lottie`, `AnimatedIcon`, `Ripple`, `SpringAnimation`, `SwipeAnimation` |
| `navigation` | `NavigationMenu`, `BackNavigation` |
| `overlays` | `CoachMark`, `Scrim` |
| `panes` | `AdaptiveWorkspace`, `ListDetailItem`, `SupportingPane` |
| `patterns` | `SortControl`, `FilterControl` |
| `pickers` | `CalendarDay`, `CalendarHeader`, `DateRangePicker`, `DatePickerDialog`, `DateRangeField`, `WeekPicker`, `MonthPicker`, `YearPicker`, `TimeInput`, `NumberPicker`, `WheelPicker`, `Dial` |
| `progress` | `SegmentedProgressBar` |
| `selection` | `MultiSelect`, `VerticalSlider` |
| `system` | `PermissionDialog`, `BiometricPrompt`, `ShareSheet`, `DocumentPicker`, `CameraPreview`, `CameraCapture`, `LocationPicker`, `SystemBars`, `KeyboardController`, `HapticFeedback`, `ClipboardAction`, `WebViewContainer`, `SystemBackHandler` |

`Carousel` and `Gallery` are each generated twice (`lazy` and `lists`); the
package-level star-import order leaves the `lists` versions at `component.*`.
At audit time, generated classes declared `__module__ = "component.catalog"`
although that module did not bind each generated class. The factory now records
the declaring component module, resolving normal qualified lookup for classes
declared in component modules. Manually created `component_type()` values still
need to be bound in their module before they can be pickled.

### Duplicate progress definitions

Before this phase, `data_display.py` defined `StepProgress`,
`DownloadProgress`, and `UploadProgress` four times each. An AST comparison
confirmed that all four definitions of each class were identical. Python bound
the final definitions, while `UploadProgress` inherited the corresponding
`DownloadProgress`. Downstream imports came through `component`,
`component.progress`, `component.patterns.ProgressSteps`, and
`component.extended`.

The three redundant blocks were removed, leaving one implementation of each.
The public names, constructor fields, render behavior, and module paths remain
unchanged. Regression tests cover import identity and progress semantics.

## Test and CI baseline

Pure-Python tests live in `tests/unit/`; native SDL3/Skia integration tests do
not yet exist in this checkout and must not be mixed into that job. The current
workflow runs the pure suite/build on Ubuntu, macOS, and Windows for Python
3.10–3.15. This is an 18-job matrix; the workflow has not yet been executed by
GitHub. The local verification result is recorded in the completion handoff.

The existing benchmark scripts remain in place. The runtime benchmark now
reports `RecomposeScope` flushes separately from retained component
reconciliations; the refreshed baseline remains documented in the Phase 0
audit.

## Phase 2 entry criteria

Before implementing runtime identity or effects:

1. Approve the ownership/API decisions and ADRs below.
2. Keep the compatibility tests green on the full Python/OS matrix.
3. Add a dedicated native integration lane only when its SDL3/Skia provisioning
   and platform limits are explicit.
4. Implement call-site/key identity and disposal in isolation, with nested
   composition and reorder/removal tests before migrating components.

No composition-runtime behavior beyond the Phase 1 compatibility repair is
included in this change.
