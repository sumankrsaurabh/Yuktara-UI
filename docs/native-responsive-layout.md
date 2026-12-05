# Responsive layouts and device-independent sizing

Yuktara UI performs layout in **device-independent UI units**, then renders into a backing surface sized for the current SDL3 window pixel density.

This separates three concerns:

1. **Window size** — the native client area and its resize events.
2. **UI size** — the coordinate system used by layout, hit testing and controls.
3. **Backing pixel size** — the actual Skia raster dimensions used for sharp output on high-density displays.

## Automatic responsive layout

Use `Responsive` when a screen needs a different composition at different widths. Each variant is a minimum-width threshold and a child component or layout tree:

```python
from yuktara_ui.native import (
    Card, Label, Responsive, ResponsiveVariant, column, row,
)

compact = column(
    Card((Label("Account"), Label("Profile details"))),
    Card((Label("Activity"), Label("Recent activity"))),
)

wide = row(
    Card((Label("Account"), Label("Profile details"))),
    Card((Label("Activity"), Label("Recent activity"))),
    spacing=16,
)

screen = Responsive(
    variants=(
        ResponsiveVariant(0, compact),
        ResponsiveVariant(720, wide),
    )
)
```

The first variant is the fallback below its threshold. Thresholds must be strictly increasing. At each measure pass the engine selects the highest threshold that fits the available width.

The selected child is laid out in the responsive node's content area. A window resize triggers a layout pass, so a breakpoint transition does not require a state change or component rebuild.

Thresholds are measured in device-independent UI units, not raw framebuffer pixels.

## Fluid layouts without composition changes

Use existing layout features when the same composition can adapt naturally:

- `row(..., wrap=True)` for controls, tags and cards that should flow onto additional lines.
- `Grid(..., min_column_width=240)` for a grid whose column count should fall as width becomes narrow.
- Percentage dimensions such as `width="90%"` with `min_width` and `max_width`.
- `Container(max_width=...)` to constrain a wide reading surface.
- `ScrollView` for content that is legitimately taller or wider than its viewport.

Prefer wrapping or a responsive grid first. Use `Responsive` when the hierarchy, navigation or information order should actually change.

## SDL3 window sizing and high DPI

`SDL3Window` requests `SDL_WINDOW_HIGH_PIXEL_DENSITY` by default. It reads the SDL window size, pixel size, window display scale and pixel density, then normalizes platform-native coordinates into the framework's UI coordinate system.

The runtime receives both the normalized UI dimensions and the physical backing dimensions. On resize or display-scale changes, the Skia surface is recreated at the new backing size and the layout engine remeasures the component tree.

Mouse coordinates, mouse deltas and IME candidate-window rectangles are converted through the same coordinate scale. Touch locations remain normalized fractions and are converted by the runtime using the current UI size.

The SDL presentation layer uses a centered aspect-fit destination rectangle. When a frame and the renderer output have different aspect ratios, it adds letterboxing rather than stretching the frame.

For the resize-aware runtime lifecycle, use:

```python
window.run_runtime(
    runtime,
    lambda _runtime: renderer_frame(renderer, skia_module=skia),
)
```

Avoid custom event loops that call only `runtime.dispatch(event)`. Window resize, pixel-size and display-scale events must be sent through `runtime.handle_event(event)` or handled by `SDL3Window.run_runtime()`. The run loop also advances animations, processes UI-thread work, resizes the renderer and shuts down resources consistently.

## Example and tests

Run the live example:

```bash
python -m yuktara_ui setup
python examples/native/responsive_layout.py
```

The breakpoint tests are in `tests/native/test_responsive_layout.py`; high-DPI metrics and aspect-fit tests are in `tests/native/test_window_metrics.py`.

The live SDL3/Skia integration workflow should also be run on real supported desktop platforms. A virtual X11 window smoke test does not replace Windows/macOS/Linux hardware and mixed-DPI monitor validation.


Moving a window between monitors is handled by SDL's window-display-changed
and window-display-scale-changed events. The host re-reads window size,
pixel density and display scale, then synchronizes the layout and Skia
backing surface again.


## Window adaptive information

Use `NativeRuntime.adaptive_info` when application-level decisions need both
width and height classes. It is recalculated whenever the runtime's logical
window size or backing-pixel scale changes.

```python
from yuktara_ui.native import (
    WindowWidthSizeClass,
    WindowHeightSizeClass,
)

info = runtime.adaptive_info

if info.width_size_class is WindowWidthSizeClass.COMPACT:
    # Use bottom navigation and a single content pane.
    ...
elif info.width_size_class in {
    WindowWidthSizeClass.LARGE,
    WindowWidthSizeClass.EXTRA_LARGE,
}:
    # Consider a navigation rail and a multi-pane workspace.
    ...

if info.height_size_class is WindowHeightSizeClass.COMPACT:
    # Reduce vertical chrome and allow content to scroll.
    ...
```

The default width classes use logical breakpoints: compact below 600, medium
from 600, expanded from 840, large from 1200 and extra-large from 1600. Height
classes are compact below 480, medium from 480 and expanded from 900. These
defaults can be customized with `WindowSizeBreakpoints`. Width and height are
classified independently. `pixel_width` and `pixel_height` are included for
rendering diagnostics only; they never drive adaptive breakpoints.

The helper `compute_window_adaptive_info()` can also be used without creating
a native runtime, for previews, tests and custom application hosts.

## Resize event coalescing

The standard SDL3 runtime host coalesces all window-resize, backing-pixel-size,
display-migration and display-scale events from one SDL event batch. It queries
the final window metrics once, updates the runtime once, and performs at most
one surface recreation/layout pass for that batch. Identical repeated metrics
are treated as a no-op by `NativeRuntime.resize()`. This avoids repeated full
layout and raster work while the user is dragging a window edge.

## Two-dimensional adaptive composition

Use `AdaptiveLayout` when the best composition depends on both available
width and height. This is useful for short landscape windows, compact laptop
windows, and large desktop workspaces. The first variant is the fallback;
later variants activate only when **both** minimum dimensions are satisfied.

```python
from yuktara_ui.native import AdaptiveLayout, AdaptiveVariant, column, row, Grid

compact = column(sidebar, content)
wide = row(sidebar, content, spacing=16)
workspace = Grid(children=(sidebar, content, inspector), columns=3)

screen = AdaptiveLayout(
    variants=(
        AdaptiveVariant(0, 0, compact),
        AdaptiveVariant(760, 0, wide),
        AdaptiveVariant(1200, 720, workspace),
    )
)
```

The first variant is the fallback; later variants override earlier matches
when both of their minimum dimensions fit. Use a zero threshold on one axis
for a width-only or height-only condition. Threshold pairs must be unique.
Resizing switches the retained child without rebuilding the component.
Thresholds use logical UI units, not framebuffer pixels.

Use `Responsive` for width-only breakpoints and `AdaptiveLayout` when both
axes materially affect information hierarchy. Avoid using the latter merely
to scale controls; use fluid constraints, wrapping and scrolling for that.

## Adaptive navigation scaffold

`NavigationScaffold` supplies a common navigation pattern that changes
presentation as the window grows: a bottom bar on compact windows, a
navigation rail on medium windows, and a full drawer on spacious desktop
windows. It keeps one content node and one selected destination model across
these compositions.

```python
from yuktara_ui.native import NavigationItem, NavigationScaffold, Label

navigation = NavigationScaffold(
    items=(
        NavigationItem("Home", icon="⌂", key="home"),
        NavigationItem("Projects", icon="▦", key="projects"),
        NavigationItem("Settings", icon="⚙", key="settings"),
    ),
    content=Label("Your current page"),
    selected="home",
    on_select=lambda destination: print(destination.key),
)
```

The default transitions are bottom navigation below 600 logical units,
navigation rail from 600, and full drawer from 1100 logical units when height
is at least 640. These are configurable through `min_rail_width`,
`min_drawer_width` and `min_drawer_height`. Selection callbacks receive the
selected `NavigationItem`; disabled destinations cannot be selected.
The scaffold provides navigation chrome and selection state, while the
application remains responsible for switching page content in response to
the callback.

## Responsive list-detail panes

Use `ListDetailPane` for mailboxes, project lists, settings categories and
other master-detail interfaces. Compact windows show one surface at a time:
select an item to open its detail and use the built-in back action to return
to the list. Wider windows keep the list and detail visible side by side.

```python
from yuktara_ui.native import Label, ListDetailItem, ListDetailPane

screen = ListDetailPane(
    items=(
        ListDetailItem("Overview", Label("Project overview"), key="overview"),
        ListDetailItem("Activity", Label("Recent project activity"), key="activity"),
    ),
    on_select=lambda item: print("Selected:", item.key),
)
```

The default two-pane breakpoint is 840 logical units and can be changed with
`min_expanded_width`. The selected item and its retained detail node remain
active when the window crosses the breakpoint. The application owns the
actual detail widgets and can bind their own state to application models.

## Adaptive multi-pane workspace

Use `AdaptiveWorkspace` for editors, dashboards and productivity tools that
need a sidebar and an optional inspector. Compact windows prioritize the main
content; medium windows add the sidebar; spacious windows show all three panes.
Pane nodes are retained across these transitions.

```python
from yuktara_ui.native import AdaptiveWorkspace, Label

workspace = AdaptiveWorkspace(
    sidebar=Label("Files and tools"),
    content=Label("Editor canvas"),
    inspector=Label("Properties"),
)
```

Defaults are 760 logical units for the sidebar layout and 1280 logical units
plus 700 logical units of height for the inspector layout. Configure these
with `min_two_pane_width`, `min_three_pane_width` and
`min_three_pane_height`. The sidebar and inspector can be omitted. The
application owns the content and any stateful models used by those panes.


## Multi-viewport adaptive preview harness

Use `AdaptivePreviewHarness` to exercise the production layout engine at
several logical viewport sizes without opening an SDL window or creating a
Skia surface. Each profile has a unique name, logical width and height, and
optional display scale:

```python
from yuktara_ui.native import (
    AdaptiveLayout, AdaptivePreviewHarness, AdaptiveVariant,
    ViewportProfile, column, row,
)

screen = AdaptiveLayout((
    AdaptiveVariant(0, 0, column(sidebar, content)),
    AdaptiveVariant(840, 0, row(sidebar, content, spacing=16)),
)).build()

profiles = (
    ViewportProfile("phone", 390, 844),
    ViewportProfile("tablet", 900, 1200, scale=2),
    ViewportProfile("desktop", 1440, 900, scale=1.5),
)
for preview in AdaptivePreviewHarness(screen, profiles).run():
    print(preview.profile.name, preview.active_variant_index)
    print("Backing pixels:", preview.backing_pixel_size)
    for node in preview.nodes:
        print(node.path, node.kind, node.bounds)
```

The harness uses logical dimensions for layout and uses `scale` only to
report the expected backing-pixel size. Results include active adaptive
variant indices, visible-tree node bounds, accessibility labels and grid
column counts. The same retained tree is re-laid out at each profile, matching
the resize behavior of the runtime. It is a deterministic layout regression
tool, not a substitute for SDL/Skia rendering or physical display testing.

Run its regression suite with:

```bash
pytest tests/native/test_adaptive_preview.py
```


## Dynamic sizing and layered spacing

The preferred sizing order is content/intrinsic size, then available parent
space, then explicit constraints. Fixed dimensions are an opt-in, not the
default for content-bearing controls.

The native **Modifier** API supports these contracts:

| Intent | Modifier |
|---|---|
| Fill available parent width or height | **.fill_max_width()**, **.fill_max_height()** |
| Fill both parent content dimensions | **.fill_max_size()** |
| Proportional space in a row or column | **.weight(1)** or **.weight(2, basis="25%")** |
| Relative dimension | **.width("50%")**, **.height("100%")** |
| Bound a fluid dimension | **.min_width(240).max_width(720)** |
| Independent edge insets | **.padding(top=8, right=16, bottom=8, left=16)** |
| Nested inset layers | **.padding(16).padding(horizontal=12, vertical=8)** |

A numeric argument to the legacy fill_max_width(weight) and
fill_max_size(weight) methods continues to mean flex weight for compatibility.
New code should use weight(value) when proportional allocation is intended;
no-argument fill methods express parent-relative sizing. Percentages resolve
against a finite parent content extent. When the parent axis is unbounded, the
engine falls back to intrinsic sizing rather than manufacturing an infinite
size.

### Spacing composition

Treat each spacing layer as a separate geometric inset. For nested surfaces,
if the child corner radius is known, derive the parent radius as:

**R_parent = R_child + min(insets)**

If the parent radius is known and the child radius must be derived:

**R_child = max(R_parent - min(insets), R_min)**

Use the smallest edge inset because it is the edge with the least geometric
room. Clip the child to the parent surface. Do not add the same inset twice
when a component already owns its internal padding.

The 4px grid is a snapping preference for design tokens, not a reason to round
measured text, fractional percentage allocations, or every runtime coordinate
prematurely. Keep layout in logical units; snap final painted edges at the
active display scale.

### Adaptive quality checks

Validate each meaningful screen at compact, medium, expanded and extra-large
widths, plus short and tall height classes. Include at least one narrow
resizable desktop window, one high-DPI scale, long localized strings, and
larger text metrics. Check for clipping, overlap, inaccessible targets,
unnecessary horizontal scrolling, and content columns that become too wide.
Prefer reflow, wrapping, and pane changes over shrinking controls or text.


### Recommended screen composition

Prefer a fluid outer shell, a readable content cap, and nested surface insets:

```python
from yuktara_ui.native import Modifier

screen = (
    Modifier()
    .fill_max_width()
    .max_width(1200)
    .padding(horizontal=24, vertical=20)
)

content = (
    Modifier()
    .fill_max_width()
    .max_width(720)
    .padding(16)
    .padding(horizontal=12, vertical=8)
)
```

Apply each modifier to a layout node in the screen tree. The first layer
constrains the overall content region; inner layers create component and
surface breathing room. For a row with sibling controls, use explicit
proportional allocation such as `.weight(1)` rather than making every
sibling fill the entire parent width.


### Concentric corner-radius math

Keep the outer surface radius stable and derive the child radius from the
smallest actual inset:

**child_radius = max(minimum_radius, outer_radius - min(top, right, bottom, left))**

For the inverse construction, where the inner radius is the design input:

**outer_radius = inner_radius + min(top, right, bottom, left)**

The public helpers are `inner_radius(...)`, `nested_radius(...)`, and
`nested_radius_for_insets(...)`. Use the inverse helper when a parent
container owns the outer silhouette; use the forward helper when a child
surface defines the desired inner curve. Never subtract a negative inset or
allow a negative radius. The helpers operate in logical pixels and do not
prematurely snap fractional geometry to the 4px spacing grid.

### Grid track sizing

Grid items stretch to their allocated track cell on unconstrained axes. Explicit pixel and percentage dimensions remain authoritative; per-item alignment can opt out of stretching. Spanning items contribute their measured intrinsic requirements across the covered tracks.
