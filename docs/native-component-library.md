# Yuktara UI native component library — 3.1 development

For an integrated desktop application built from public widgets, run
[`examples/yuktara_flow.py`](../examples/yuktara_flow.py). It combines task
entry, search, project progress, notes, preferences and local persistence in a
Material-inspired workspace. The separate component gallery is not part of the
application flow.

The adopted design and engineering requirements are documented in
[UI Library Design Guidelines v1.0](ui-library-design-guidelines.md). That
document is the target standard; this catalog describes the current native
implementation and does not imply every guideline is already implemented.

Yuktara UI components are Python objects that produce a retained `LayoutNode`
tree. Layout, painting, hit testing, event dispatch, animation and accessibility
remain owned by the native framework. Components do not embed HTML, CSS,
JavaScript, a browser or a WebView.

## Public component catalog

### Layout and composition

| API | Purpose |
|---|---|
| `row(...)` | Horizontal composition with spacing, alignment and weighted children. |
| `column(...)` | Vertical composition with spacing, alignment and weighted children. |
| `stack(...)` | Layer multiple children in the same layout area. |
| `Container(...)` | Generic content container with padding, margin, dimensions, fill, border and radius. |
| `Card(...)` | Themed content surface whose default corner radius follows the nested-surface inset rule, with outlined, filled, flat, elevated and glass variants. |
| `Grid(...)` | Equal-track grid; `min_column_width` allows responsive column reflow. |
| `ScrollView(...)` | Clipped vertical, horizontal or two-axis scrolling viewport. |
| `Spacer(...)` | Flexible or fixed empty space. |
| `Divider(...)` | Horizontal or vertical separator. |

### Input and action controls

`Button`, `TextField`, `TextArea`, `Checkbox`, `Switch`, `RadioGroup`,
`Dropdown`, `Slider`, `Tabs`, `TabItem`, `SegmentedControl` and `DatePicker`
are available. They expose native node semantics and their respective callbacks.
Slider values track pointer drags directly; only thumb emphasis is animated, so
visual feedback does not add lag to value changes. Touch-dragging a slider does
not scroll its parent, and canceled pointer gestures release capture.
Buttons, full-size text inputs, segmented options, and tabs use 12 logical px
vertical and 24 logical px horizontal insets. Their text is vertically centered
where appropriate, while multiline editing remains top-aligned. Compact controls
such as chips keep their smaller, role-specific metrics. Interactive controls
preserve the shared minimum hit target. This follows
common cross-platform interaction conventions while keeping Yuktara's own
theme, geometry and visual language.

Liquid surfaces use the renderer's native radial gradient and backdrop blur.
Their reflection tracks mouse, pen, or touch pointer movement and springs to a
resting highlight position when the pointer leaves. Spring behavior runs on the
host frame clock; reduced-motion mode snaps animated values to their targets.

### Data, navigation and hierarchy

| API | Purpose |
|---|---|
| `Table(...)` | Header/body rows with weighted columns, cell padding, borders, stripes and table semantics. |
| `NavigationDrawer(...)` | Selectable navigation entries, optional header/footer, badges and compact mode. |
| `TreeView(...)` / `TreeItem(...)` | Expandable and selectable hierarchical items, including disabled entries. |
| `Calendar(...)` | Month view with previous/next navigation and min/max date constraints. |

### Visual and system integration

| API | Purpose |
|---|---|
| `Image(...)` | Native Skia image view from a path, encoded bytes or decoded Skia image; `contain`, `cover`, `fill` and `none` fitting. |
| `FilePicker(...)` | Button integration for open, save and folder selection through an injected dialog service. |
| `Dialog`, `Popover`, `Tooltip`, `ContextMenu`, `Toast` | Native floating surfaces and notifications. |
| `Label`, `RichText`, `Badge`, `ProgressBar` | Text and status presentation. |

### Product patterns

| API | Purpose |
|---|---|
| `Breadcrumbs(...)` | Hierarchical navigation with a current-page semantic and selectable ancestor links. |
| `Pagination(...)` | Bounded page controls with disabled edge states and page-change callbacks. |
| `Skeleton(...)` | Fixed-size, accessibility-hidden loading placeholder. |
| `EmptyState(...)` | Centered no-content guidance with optional icon and action. |
| `MetricCard(...)` | Labeled KPI surface with optional supporting context and icon. |
| `StatusIndicator(...)` | Textual status paired with a semantic color and accessible status value. |
| `Callout(...)` | Persistent info, success, warning, or critical message with optional dismissal. |
| `ProgressSteps(...)` | Multi-step progress display with current/completed states and optional step selection. |
| `KeyValueList(...)` | Aligned read-only label/value pairs for metadata and detail panels. |

## Example

```python
from yuktara_ui.native import (
    Button, Calendar, Container, DatePicker, Grid, Image,
    NavigationDrawer, NavigationItem, ScrollView, Table,
    TreeItem, TreeView, column, row,
)

sidebar = NavigationDrawer([
    NavigationItem("Home", key="home"),
    NavigationItem("Settings", key="settings"),
], selected="home")

cards = Grid(
    [Container(child=Button(f"Open {index}"), padding=12)
     for index in range(6)],
    columns=3,
    min_column_width=180,
    column_gap=12,
    row_gap=12,
)

page = row(
    sidebar,
    ScrollView(column(
        cards,
        Table(headers=("Name", "Role"), rows=(("Ada", "Engineer"),)),
        DatePicker(),
        Calendar(),
        TreeView([TreeItem("Documents", children=(TreeItem("Report"),))]),
        spacing=16,
    ), height=720),
    spacing=16,
)
```

## Responsive grid behavior

`Grid.columns` is the maximum number of columns. When `min_column_width` is
provided and the parent supplies a finite width, the layout engine chooses the
largest column count that fits the requested minimum width and configured gap.
Without `min_column_width`, the requested `columns` value is used.

## Image behavior

`Image.source` accepts a filesystem path, encoded image bytes, or an already
decoded Skia image object. The renderer decodes encoded data using Skia and
caches path-backed images by path, modification time and file size. The `alt`
property supplies the accessibility label. Image decoding/painting requires the
Skia runtime to be installed.

## File picker integration

Pass an `SDL3Window` (or a compatible service object) to `FilePicker`:

```python
picker = FilePicker(
    window,
    mode="open",              # "open", "save" or "folder"
    filters=(("PDF files", "pdf"),),
    on_change=lambda paths: print(paths),
)
```

SDL3 file dialogs are asynchronous. `SDL3Window` retains the C callback and
marshals the completed paths to the window/event-polling thread. Results are
delivered during `poll_events()` / `poll_input_events()` or by explicitly
calling `process_file_dialog_results()` on the window thread. The SDL3 native
file-dialog APIs require SDL 3.2 or newer; Yuktara's pinned runtime is newer.
Cancellation is reported as an empty path tuple; an SDL error is reported as
`None` and can be handled through `FilePicker.on_error`.

## Gallery

Run `python -m examples.component_gallery` to browse the interactive native
component gallery. It groups controls, layouts, data views, product patterns,
navigation, overlays and platform integration into browsable pages. The image
preview is generated by the example; the file picker uses a disabled preview
because a real selection requires the SDL window's dialog service.

## Scope and validation

This is an experimental desktop component library, not a claim that every
platform integration is production-certified. Headless tests exercise component
construction, layout, accessibility semantics and injected renderer/dialog
services. Validate actual Skia image decoding/painting, SDL3 dialogs, window
scaling, accessibility provider bridges and input behavior on each supported OS.
Native accessibility semantics are represented in Yuktara's semantic tree;
UI Automation, NSAccessibility and AT-SPI provider bridges are separate work.
Mobile renderers are not included.


## Yuktara design system

Yuktara's component language uses a shared semantic token system rather than
independent per-widget colors and measurements. The design direction combines
the systematic state and role model common to modern platform design systems
with restrained native typography, comfortable touch targets, quiet surfaces
and clear hierarchy. It is an original Yuktara implementation, not a copy of
Material 3 or Apple's proprietary assets.

The values below describe the shared theme used by built-in components and are
aligned with the adopted
[UI Library Design Guidelines v1.0](ui-library-design-guidelines.md).
Component-specific overrides remain available, but new defaults should use
semantic theme roles and the shared spacing, sizing and typography scales.

### Theme tokens

`NativeTheme` is immutable and provides:

- **Color roles:** primary, secondary, tertiary, danger, warning, success,
  information, on-colors, outline, focus, inverse surfaces and disabled roles.
- **Color balance:** use neutral canvas and whitespace for roughly 60% of a
  view, supporting neutral surfaces for 30%, and reserve the accent for about
  10%. This guides the overall composition rather than prescribing exact pixel
  ratios; keep status colors limited to their semantic purpose.
- **Surface scale:** lowest, low, base, high and highest container roles.
- **Shape scale:** 4, 8, 12 and 16 logical px, plus pill.
- **Glass roles:** translucent `glass_surface` tint and `glass_border` highlight
  tokens for `Surface(variant="glass")` and `Card(variant="glass")`.
- **Yuktara signature:** `aurora_teal`, `aurora_blue`, and `aurora_violet`
  tokens used by the Aurora Prism finish.
- **Spacing scale:** a 4px base grid with semantic steps; regular density is
  the default.
- **Typography roles:** display, headline, title, body and label sizes use the
  shared 12-48px scale, with 16px body text and Inter/system fallbacks.
- **Control metrics:** shared small, medium and large control heights and
  icon-button dimensions, with a 44-unit default touch target.
- **Dark palette:** `NativeTheme.dark()` supplies a complete matching semantic
  palette rather than simply inverting light colors.
- **Color schemes:** `ColorTheme.for_scheme(...)` resolves light, dark and
  high-contrast color roles from generated design tokens. Light/dark values
  come from tokens; high-contrast overrides are derived in `native/colors.py`.
  Its `to_native_theme()` method adapts that palette to native components.
- **Contrast and states:** `audit_contrast(...)` reports WCAG ratios and
  `apply_state_layer(...)` computes standard hover, focus, pressed and dragged
  color overlays.

Existing token names such as `primary`, `surface`, `radius_medium` and
`radius_large` remain supported. Components should consume semantic roles
from the supplied theme; avoid hard-coded colors, radii or arbitrary spacing
inside new widgets.

Standard content surfaces, text fields, menus, alerts and table containers use
the compact `radius_small` shape; controls use role-appropriate shapes, while
glass surfaces intentionally retain the larger signature shape. Keep one clear
primary action, preserve visible pressed/disabled states, and use the shared
minimum target for interactive controls.

### Core component patterns

`Button` supports `primary`, `tonal`, `secondary`, `outline`, `text`,
`danger` and `success` variants. Small, medium and large sizes share the
theme's control metrics. Enabled buttons expose hover, pressed and keyboard
focus states; disabled buttons install no activation or pointer-state handlers.

`IconButton` accepts a Lucide icon name (for example `search`, `settings`,
`house`, or `arrow-left`) and a separate accessible label. Common legacy names
and symbols such as `add`, `＋`, `←`, `⌂`, and `⚙` map to Lucide icons. Unknown
names raise `ValueError` rather than silently displaying the wrong symbol.
`Icon` provides the same vector assets outside a button; give it a `label` when
it conveys information, otherwise it is hidden from the accessibility tree.
Alerts use dedicated information, success, warning and danger vector icons.
The bundled Lucide subset and its ISC/MIT notices are in
`yuktara_ui/native/assets/icons/lucide`.

`Surface` provides lowest, low, base, high, highest and outlined surface
roles. Use these roles to establish hierarchy before introducing custom colors
or borders. Its glass variant and the matching `Card` variant use an oversized
radius and a translucent highlight treatment. For Yuktara's signature **Aurora Prism**
treatment, use `variant="aurora"` on either component. It adds three short
teal, blue and violet edge facets over the translucent surface. Aurora Prism
does not claim backdrop blur or drop-shadow effects. `Card` remains available
as a compatibility-friendly content container. Component outlines are painted
above child content so nested surfaces do not obscure borders.

Text fields use 16px body text with the shared surface, outline and focus
tokens. Tables default to 48px rows, navigation and picker spacing follows the
4px grid, and compact chips use a pill silhouette inside an accessible 48px
target. Nested surfaces use `outer_radius = inner_radius + inset` (the smallest
inset when padding differs by side). Status badges, switches and buttons
consume the shared typography and spacing scales. Built-in components inherit
the composition's active theme unless a theme is explicitly passed.

### Extended controls and layouts

The public API also includes `FlowRow`/`FlowColumn`, virtualized `LazyRow`,
`RangeSlider`, `Stepper`, `SearchBar`, `SecureField`,
`CircularProgressIndicator`, `Form`, `Section`, `GroupBox`, `Scaffold`,
`DisclosureGroup`, `Snackbar` and `BottomSheet`. `ListItem` is an alias for
the existing `ListTile`. These widgets use native retained layout nodes and
can be composed with existing runtime and overlay primitives. Bottom sheets
and snackbars build their content surfaces; applications or overlay hosts
control their presentation and dismissal.

### Usage

```python
from yuktara_ui.native import (
    Button, IconButton, NativeTheme, Surface, column, row,
)

theme = NativeTheme()
screen = Surface(
    variant="low",
    children=(
        row(
            Button("Continue", variant="primary", theme=theme),
            Button("Learn more", variant="text", theme=theme),
        ),
        IconButton("＋", "Create item", variant="tonal", theme=theme),
    ),
    theme=theme,
)
```

Run the interactive catalogue with `python examples/blank_window.py`. The
automated token and interaction regressions are in
`tests/native/test_design_system.py`.

### Rendering and platform boundaries

Elevation levels are semantic tokens today; the current CPU-raster renderer
does not yet provide a complete cross-platform shadow/elevation compositor.
The gallery and headless tests validate native component trees and states,
not certification against Android Material You, iOS UIKit, macOS AppKit or
assistive-technology platform bridges. Yuktara keeps its own component APIs
and visual identity while adopting familiar interaction conventions.


### Content and action components (3.10)

The component catalogue now includes:

- `FloatingActionButton`: small (48), regular (56) and large (96) action
  targets, plus an extended icon-and-label presentation. The accessible name
  remains the full action label in both forms.
- `Chip`: compact 32 px visual treatments inside the 44 px interaction target.
  Selected filter chips show a leading check; assist, filter, filled and
  outlined styles follow their distinct selection and surface roles.
- `Avatar`: small, medium and large initials presentation with centered,
  size-scaled typography and an explicit accessible description.
- `ListTile`: leading content, title, optional subtitle and trailing content,
  selected/disabled states, 56/72 px regular and 48/64 px dense row heights,
  optional inset dividers and row-wide activation.

These patterns take cues from [Material 3 chips and lists](https://m3.material.io/components/chips/overview)
and [Apple's list guidance](https://developer.apple.com/design/human-interface-guidelines/lists-and-tables),
while preserving the library's minimum touch-target and accessibility contracts.
Button hierarchy and hit-region guidance also follows [Material 3 buttons](https://m3.material.io/components/buttons/overview)
and [Apple's button guidance](https://developer.apple.com/design/human-interface-guidelines/buttons).

Examples:

```python
from yuktara_ui.native import Avatar, Badge, Chip, FloatingActionButton, ListTile

profile = Avatar("Asha Sharma", initials="AS", size="large")
filter_chip = Chip("Recently updated", selected=True, variant="filter")
create = FloatingActionButton("Create document", icon="+", extended=True)
row = ListTile(
    "Project files",
    subtitle="18 items",
    leading=Avatar("Project files", initials="P"),
    trailing=Badge("Synced", variant="success"),
    show_divider=True,
)
```

The interactive design-system gallery demonstrates these components. Tests in
`tests/native/test_content_components.py` cover semantics, dimensions,
selection, disabled activation and composition.


### Application chrome, feedback and card variants (4.0)

`AppBar` provides a consistent application toolbar with optional leading
content, title, subtitle and trailing actions. Its compact, regular and
prominent sizes use shared typography, spacing and surface tokens; flat,
surface and outlined treatments keep the same layout contract.

```python
from yuktara_ui.native import AppBar, IconButton

toolbar = AppBar(
    "Workspace",
    subtitle="Your projects",
    leading=IconButton("←", "Back"),
    actions=(IconButton("＋", "Create"),),
    size="regular",
)
```

`Alert` is an inline feedback surface with info, success, warning and danger
semantics. It exposes a live-region role and uses assertive announcement
semantics for danger messages.

```python
from yuktara_ui.native import Alert

notice = Alert(
    "Your changes were saved.",
    title="Saved",
    variant="success",
)
```

`Card` supports `outlined`, `filled`, `flat` and `elevated` surface
variants. Existing `bordered`, `background`, `radius` and padding
arguments remain compatible. The elevated variant currently communicates
hierarchy through the theme's higher surface-container role, distinct from
filled cards; the renderer's shadow compositor is still future work.

The design-system gallery now includes application bars, alerts, content
components and card surfaces. New regression coverage is in
`tests/native/test_app_bar_alert.py` and `tests/native/test_design_system.py`.


### Keyboard navigation and tab semantics (4.1)

`Tabs` now skips disabled items during keyboard navigation and supports
Left/Right Arrow, Home and End navigation. A disabled tab cannot be selected
as the initial active value, and a tab set must contain at least one enabled
item. Selection updates the active tab and its associated tab-panel node
together. Tab labels, spacing and padding consume the shared typography and
spacing tokens.

```python
from yuktara_ui.native import TabItem, Tabs

settings = Tabs([
    TabItem("General", content="General preferences"),
    TabItem("Security", content="Security preferences"),
    TabItem("Billing", content="Billing is unavailable", disabled=True),
])
```

The keyboard and semantic regression suite is
`tests/native/test_tabs_accessibility.py`.
