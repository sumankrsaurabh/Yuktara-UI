# Compose-style component architecture

**Status:** Accepted architecture direction; incremental implementation
**Scope:** Python API, foundation primitives, Yuktara component library and product patterns
**Compatibility:** Existing `yuktara_ui.native` widgets and `UI.*` API remain supported

## Decision

Use a layered, Compose-inspired model:

1. **Foundation primitives** — a small set of predictable layout, text, drawing,
   input and state building blocks.
2. **Yuktara design components** — branded, accessible components composed
   from foundation primitives and shared design tokens.
3. **Component groups and product patterns** — reusable combinations of
   Yuktara components for forms, navigation, dashboards, settings and data
   workflows.
4. **Application screens** — assembled by product teams from the component
   groups and primitives.

The foundation layer is intentionally small and mostly neutral. Yuktara's
visual identity belongs primarily in the design-component layer, not in every
low-level primitive. This keeps the system reusable without making application
developers rebuild common controls.

This is a Compose-inspired architecture, not a Kotlin/Jetpack Compose runtime
port. All application-facing APIs and framework-owned component logic remain
Python.

## Layer 1 — Foundation primitives

The foundation vocabulary should stay compact:

| Primitive | Responsibility |
|---|---|
| `Box` | Single-child or layered content region |
| `Row` | Horizontal measurement and arrangement |
| `Column` | Vertical measurement and arrangement |
| `Stack` | Overlay children in one coordinate region |
| `Text` | Text content, typography role and semantics |
| `Icon` | Vector icon rendering and semantics |
| `Image` | Image content, fit and alternative text |
| `Spacer` | Fixed or flexible empty space |
| `Divider` | Low-level separator |
| `Canvas` | Custom drawing surface for advanced components |
| `Modifier` | Reusable layout, drawing, input and semantics decoration |
| `State` | Observable state and recomposition |
| `Composable` | Reusable Python function/object that emits UI |

A primitive should expose only the behavior needed to build higher layers. It
must not quietly impose a product-specific style. For example, a foundation
Box should not automatically become a card with a border, shadow, padding and
brand color.

The current code already has several of these foundations:
`LayoutNode`, `row()`, `column()`, `stack()`, `Box`, `Text`,
`Image`, `Icon`, `Spacer`, `Divider`, `Modifier`, `State`,
`composable` and the object-oriented `Composable` / `UI` DSL.
Treat these as the initial foundation inventory; do not create duplicate
implementations just to rename them.

## Layer 2 — Yuktara design components

Build the Yuktara component kit on the foundation layer, with shared tokens,
geometry, interaction, accessibility and animation behavior.

| Group | Components |
|---|---|
| Actions | Button, IconButton, FAB, SplitButton, MenuButton |
| Surfaces | Surface, Card, Panel, ListTile |
| Text entry | TextField, TextArea, SecureField, SearchBar |
| Selection | Checkbox, RadioGroup, Switch, SegmentedControl, Dropdown |
| Value input | Slider, RangeSlider, Stepper, DatePicker |
| Navigation | Tabs, NavigationDrawer, Breadcrumbs, Pagination |
| Feedback | Badge, StatusIndicator, ProgressBar, Snackbar, Toast, Callout |
| Overlays | Dialog, Alert, Popover, Tooltip, ContextMenu, BottomSheet |
| Data display | Table, DataTable, TreeView, Avatar, MetricCard |
| Layout patterns | Scaffold, Section, GroupBox, AdaptiveLayout, ListDetailPane |

These are design-system components, not independent one-off drawings. Their
color, typography, radius, spacing, focus, hover, pressed, disabled, selected,
loading and error states must derive from shared semantic tokens and shared
interaction helpers.

A Button is a Yuktara component. It may be assembled from foundation Row,
Text, Icon and Modifier primitives, while owning button semantics, activation,
keyboard behavior and accessibility. A Card is assembled from Box/Column and
surface drawing primitives, while owning Yuktara surface roles, insets and
nested-radius math.

## Layer 3 — Component groups

A component group is a reusable composition of multiple Yuktara components.
It should solve a recognizable UI task rather than merely bundle unrelated
widgets.

Examples:

- **FormField:** label + input + helper/error message.
- **SearchField:** search icon + text field + clear action.
- **DialogActions:** secondary action + primary action, with consistent order.
- **SettingsRow:** title + description + trailing switch/selector.
- **NavigationItem:** icon + label + optional badge + selected state.
- **EmptyState:** illustration/icon + title + explanation + primary action.
- **MetricCard:** label + value + trend/status + optional chart.
- **Toolbar:** grouped icon buttons + separators + overflow menu.
- **DataTableToolbar:** search + filters + column controls + actions.
- **FormSection:** section heading + description + composed form fields.

Groups should compose existing components. They should not fork the Button,
TextField, Card or interaction implementations.

## Layer 4 — Product patterns and screens

Patterns are higher-order combinations for recurring workflows:
authentication forms, settings pages, dashboard grids, file browsers,
master-detail workspaces, data-entry screens and document editors.

Product-specific patterns belong in optional pattern modules or application
packages when they are not universally useful. The core library should not
accumulate every product screen as a built-in component.

## Python API direction

Keep the existing public API compatible. The preferred direction for new code
is an explicit separation between low-level primitives and branded components.
Illustrative API:

```python
from yuktara_ui.native import UI, Button, Card, TextField

# Foundation composition: neutral building blocks
foundation_view = UI.Column(
    UI.Text("Account"),
    UI.Row(
        UI.Text("Profile"),
        UI.Spacer(),
        UI.Icon("user"),
    ),
)

# Yuktara components: styled, accessible, production-ready controls
account_form = Card(
    children=[
        TextField(label="Email", placeholder="name@example.com"),
        TextField(label="Password", secure=True),
        Button("Sign in", variant="primary"),
    ],
)
```

The snippet illustrates the intended layering; exact keyword support must
match the current component signatures. Do not add speculative constructor
arguments just to match the example. New APIs require tests and documentation.

## Composition contract

Every Yuktara component should follow these rules:

1. **One source of truth:** use shared theme tokens, design math and interaction
   helpers; do not copy colors, radius formulas or state transitions.
2. **Composable children:** accept child components or LayoutNodes where the
   pattern requires content slots.
3. **Stable identity:** forward keys and preserve state across recomposition.
4. **Single ownership:** one component owns each interactive action. Avoid
   nested click handlers that activate twice.
5. **Semantics:** expose role, label, value, state, actions and disabled status.
6. **Keyboard and focus:** define focus order, activation keys, escape behavior
   and focus restoration where relevant.
7. **Layout independence:** components must respond to parent constraints and
   must not assume a fixed desktop viewport.
8. **Theme inheritance:** inherit the active composition theme unless explicitly
   overridden.
9. **Fallback behavior:** optional third-party integrations must be lazy and
   must not prevent the base component from importing.
10. **Testability:** components should build and layout in headless tests with
    injected renderer/platform services.

## Implementation plan

### Phase A — inventory and contracts
- Map each current widget to foundation, design component, component group or
  product pattern.
- Identify direct `LayoutNode` construction that duplicates shared helpers.
- Record public constructor signatures and compatibility tests.
- Do not rename or remove public components.

### Phase B — foundation stabilization
- Establish the primitive contract for Box, Row, Column, Stack, Text, Icon,
  Image, Spacer, Divider, Canvas and Modifier.
- Ensure primitives handle constraints, measurement, drawing hooks and
  semantics without imposing a product skin.
- Keep the existing retained layout engine and renderer adapters.

### Phase C — component composition
- Refactor one component family at a time to use foundation primitives and
  shared helpers.
- Start with Surface/Card, Button/IconButton and FormField/TextField.
- Preserve pixel snapshots and interaction behavior unless a deliberate
  design-system change is approved.
- Add component contract tests before broad refactoring.

### Phase D — component groups
- Add reusable groups such as FormField, SettingsRow, DialogActions and
  Toolbar only after their underlying controls are stable.
- Keep product-specific patterns outside the core when they are not broadly
  reusable.

### Phase E — gallery and documentation
- Organize the gallery by primitives, design components, component groups and
  product patterns.
- Show each component's variants, states, sizing, keyboard behavior and
  accessibility semantics.
- Include composition examples demonstrating how one primitive can power many
  Yuktara-styled components.

## Acceptance criteria

- Existing imports and public constructor signatures remain compatible.
- No duplicate renderer, state, layout or accessibility implementation is
  introduced.
- Foundation primitives can be used without Yuktara-specific decorative styling.
- Yuktara components share tokens and interaction contracts.
- Component groups are composed from existing components rather than copied
  implementations.
- Visual, accessibility, keyboard, layout and performance tests pass for each
  refactored family.
- Python remains the only language required to author applications and
  framework components.
