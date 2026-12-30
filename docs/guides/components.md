# Declarative components

Import application functions from yuktara.ui. All public namespaces use the
same functions. See the [complete signature inventory](../architecture/DECLARATIVE_WIDGET_INVENTORY.md)
and the [breaking migration guide](../architecture/UI_UPGRADE_PLAN.md).

```python
from yuktara.theme import dp
from yuktara.ui import Arrangement, Button, Column, Icon, Modifier, Text
from yuktara.ui.window import AppWindow


def save():
    print("Saved")


def App():
    return Column(
        Text("Project", role="title"),
        Button(save, "Save"),
        Button(save, content=lambda: (Icon("check"), Text("Confirm"))),
        verticalArrangement=Arrangement.spacedBy("12dp"),
        modifier=Modifier().padding(16 * dp),
    )


window = AppWindow(title="Example")
window.set_content(App)
window.run()
```

## Aligning children

Row arranges children horizontally and aligns them vertically. Column arranges
children vertically and aligns them horizontally. Give the container extra
space for centering or distribution to be visible.

    from yuktara.ui import Alignment, Arrangement, Box, Column, Modifier, Row, Text

    Column(
        Text("Profile"),
        Row(
            Text("Name"), Text("Asha"),
            modifier=Modifier().fillMaxWidth(),
            horizontalArrangement=Arrangement.SpaceBetween,
            verticalAlignment=Alignment.CenterVertically,
        ),
        modifier=Modifier().fillMaxSize(),
        verticalArrangement=Arrangement.spacedBy("12dp", Arrangement.Center),
        horizontalAlignment=Alignment.CenterHorizontally,
    )

    Box(Text("New"), modifier=Modifier().size("120dp", "60dp"),
        contentAlignment=Alignment.TopEnd)

Arrangement supports Start, Center, End, Top, Bottom, SpaceBetween, SpaceAround
and SpaceEvenly. Use Arrangement.spacedBy for a fixed gap. Row defaults to centered vertical alignment and Column stretches
children horizontally. Both default to an 8dp gap. A child can override
cross-axis alignment with Modifier.align().

## Actions and input

Use a named action such as OutlinedButton for a visual treatment. Supply
one text label or a content slot. Put loading indicators inside that slot
and set enabled to false while work is pending. Pass a content description
to icon actions. Input callbacks receive the proposed value.

```python
from yuktara.theme import dp
from yuktara.ui import (
    Button, ButtonDefaults, CircularProgressIndicator, Column, FieldDecoration,
    Icon, IconButton, Text, TextField,
)


def Editor(value, update, submit, close, busy, theme):
    with Column():
        TextField(value, update, label="Name",
                  decoration=FieldDecoration(helper_text="Shown on your profile"))
        Button(
            submit, enabled=not busy,
            colors=ButtonDefaults.button_colors(container_color=theme.primary),
            content=lambda: (
                CircularProgressIndicator(size=18 * dp) if busy else Icon("check"),
                Text("Submit"),
            ),
        )
        IconButton(close, "x", content_description="Close")
```

Use positional children or a content slot on Row and Column. A named slot
such as top_bar or actions can also be a function. Use item_builder for
lazy content. See [composition and state](composition-and-state.md) for
observable state and [modifiers](modifiers.md) for sizing and decoration.

## Supported component catalog

- **Actions:** `Button`, `ElevatedButton`, `FilledTonalButton`, `OutlinedButton`,
  `TextButton`, `IconButton`, `IconToggleButton`, `FloatingActionButton`,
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
  `Dropdown`, `DropdownMenu`, `ExposedDropdownMenuBox`, `ScrollField`.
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

Use `sp()` for font sizes, line height and letter spacing. `dp()` represents logical layout dimensions,
`percent()` expresses relative layout dimensions, and `seconds()` /
`milliseconds()` represent animation durations. These unit types reject
cross-dimensional use at component boundaries.
