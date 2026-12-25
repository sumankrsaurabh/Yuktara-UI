# Material 3 component API

Application UI should be built from the components exported by `yuktara.ui`
and `yuktara.ui.material3`. These are the supported widget imports; do not
import layout nodes, geometry, renderers, or implementation modules from application code. The
framework creates and manages its internal layout tree when a component's
`build()` method is used as the window content root.

```python
from yuktara.ui import Button, Column, Text
from yuktara.ui.window import AppWindow, set_content


def App():
    return Column(
        children=(Text("Hello Yuktara", role="title"), Button("Continue")),
        spacing=12,
    ).build()


window = AppWindow(title="Example")
set_content(window, App)
window.run()
```

Component children are passed as component instances using `child` or
`content` for a single slot and `children` for plural slots. Use `@composable`
and the state APIs for state-driven updates; keep layout construction inside
the component API rather than importing low-level layout primitives.

## Supported component catalog

- **Actions:** `Button`, `ElevatedButton`, `FilledTonalButton`, `OutlinedButton`,
  `TextButton`, `IconButton`, `FloatingActionButton`,
  `ExtendedFloatingActionButton`, `SegmentedButton`.
- **Containment and layout:** `Scaffold`, `Card`, `ElevatedCard`, `OutlinedCard`,
  `Surface`, `ModalBottomSheet`, `BottomSheetScaffold`, `Dialog`, `AlertDialog`,
  `Carousel`, `ListItem`, `HorizontalDivider`, `VerticalDivider`, `Box`, `Row`,
  `Column`, `Spacer`, `LazyColumn`, `LazyRow`, `LazyVerticalGrid`,
  `LazyHorizontalGrid`, `Canvas`.
- **Navigation:** `TopAppBar`, `BottomAppBar`, `NavigationBar`, `NavigationRail`,
  `NavigationDrawer`, `ModalNavigationDrawer`, `PermanentNavigationDrawer`,
  `DismissibleNavigationDrawer`, `TabRow`, `PrimaryTabRow`, `SecondaryTabRow`.
- **Selection and controls:** `Checkbox`, `TriStateCheckbox`, `RadioButton`,
  `Switch`, `Slider`, `RangeSlider`, `Chip`, `AssistChip`, `FilterChip`,
  `InputChip`, `SuggestionChip`, `DatePicker`, `DateRangePicker`, `TimePicker`,
  `DropdownMenu`, `ExposedDropdownMenuBox`, `ScrollField`.
- **Text and search:** `TextField`, `OutlinedTextField`, `SearchBar`,
  `DockedSearchBar`.
- **Feedback:** `Badge`, `BadgedBox`, `LinearProgressIndicator`,
  `CircularProgressIndicator`, `Snackbar`, `SnackbarHost`, `Tooltip`,
  `PlainTooltip`, `RichTooltip`.
- **Content and media:** `Text`, `Icon`, `Image`.

`SegmentedButton` supports single or multiple selection, `RangeSlider` exposes
two independently adjustable thumbs, and `ScrollField` supports `scroll` and
`input` modes. These components follow Yuktara's behavior and styling; the
catalog is not a promise of exact Jetpack Compose rendering or platform parity.
