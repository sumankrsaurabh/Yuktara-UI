import component
import yuktara
from components._component_base import WidgetComponent


MATERIAL3_COMPONENTS = frozenset(
    {
        "Button", "ElevatedButton", "FilledTonalButton", "OutlinedButton", "TextButton",
        "IconButton", "FloatingActionButton", "ExtendedFloatingActionButton", "SegmentedButton",
        "Scaffold", "Card", "ElevatedCard", "OutlinedCard", "Surface", "ModalBottomSheet",
        "BottomSheetScaffold", "Dialog", "AlertDialog", "Carousel", "ListItem",
        "HorizontalDivider", "VerticalDivider", "Box", "Row", "Column", "Spacer",
        "LazyColumn", "LazyRow", "LazyVerticalGrid", "LazyHorizontalGrid", "Canvas",
        "TopAppBar", "BottomAppBar", "NavigationBar", "NavigationRail", "NavigationDrawer",
        "ModalNavigationDrawer", "PermanentNavigationDrawer", "DismissibleNavigationDrawer",
        "TabRow", "PrimaryTabRow", "SecondaryTabRow", "Checkbox", "TriStateCheckbox",
        "RadioButton", "Switch", "Slider", "RangeSlider", "Chip", "AssistChip", "FilterChip",
        "InputChip", "SuggestionChip", "DatePicker", "DateRangePicker", "TimePicker",
        "Dropdown", "DropdownMenu", "ExposedDropdownMenuBox", "ScrollField", "TextField", "OutlinedTextField",
        "SearchBar", "DockedSearchBar", "SegmentedControl", "Badge", "BadgedBox", "LinearProgressIndicator",
        "CircularProgressIndicator", "Snackbar", "SnackbarHost", "Tooltip", "PlainTooltip",
        "RichTooltip", "Text", "Icon", "Image",
    }
)


def test_app_facing_api_exposes_only_material_components_not_layout_internals():
    assert set(component.__all__) == MATERIAL3_COMPONENTS
    assert all(
        isinstance(getattr(component, name), type)
        and issubclass(getattr(component, name), WidgetComponent)
        for name in MATERIAL3_COMPONENTS
    )
    assert not any(hasattr(component, name) for name in ("LayoutNode", "Alignment", "Rect", "Constraints"))
    assert not any(hasattr(yuktara, name) for name in ("LayoutNode", "Alignment", "Rect", "Constraints"))


def test_public_app_api_reexports_material_components():
    assert all(getattr(yuktara, name) is getattr(component, name) for name in MATERIAL3_COMPONENTS)


def test_material_button_variants_have_dedicated_defaults():
    assert component.ElevatedButton("Save").variant == "elevated"
    assert component.FilledTonalButton("Save").variant == "secondary"
    assert component.OutlinedButton("Save").variant == "outline"
    assert component.TextButton("Save").variant == "text"
    assert component.ExtendedFloatingActionButton("Create").extended


def test_segmented_button_supports_single_and_multi_selection():
    single = component.SegmentedButton(options=("Day", "Week"), value="Day")
    single_root = single.build()
    assert single_root.accessibility_value == "Day"
    single._choose("Week")
    assert single_root.accessibility_value == "Week"

    multi = component.SegmentedButton(
        options=("Bold", "Italic"), value=("Bold",), multiple=True
    )
    multi_root = multi.build()
    multi._choose("Italic")
    assert multi.value == ("Bold", "Italic")
    assert [node.accessibility_selected for node in multi_root.children] == [True, True]


def test_range_slider_has_two_accessible_adjustable_thumbs():
    slider = component.RangeSlider(start=20, end=80)
    root = slider.build()
    assert [node.accessibility_role for node in root.children] == ["slider", "slider"]
    assert [node.accessibility_range_value for node in root.children] == [20, 80]
    slider._set_range(30, 70)
    assert [node.accessibility_range_value for node in root.children] == [30, 70]


def test_canvas_component_runs_its_draw_callback_with_component_bounds():
    calls = []
    canvas = component.Canvas(on_draw=lambda renderer, bounds: calls.append((renderer, bounds)))
    root = canvas.build()
    renderer = object()
    bounds = object()
    root.paint_callback(renderer, type("Target", (), {"bounds": bounds})())
    assert calls == [(renderer, bounds)]


def test_badged_box_composes_only_component_content():
    root = component.BadgedBox(content=component.Text("Inbox"), badge=component.Badge("2")).build()
    assert root.accessibility_role == "group"
    assert len(root.children) == 2


def test_scroll_field_supports_scroll_and_input_modes():
    scroll = component.ScrollField(value="Small", options=("Small", "Large"))
    root = scroll.build()
    scroll._move(1)
    assert scroll.value == "Large"
    assert root.accessibility_value == "Large"

    field = component.ScrollField(value="12", mode="input")
    assert field.build().accessibility_role == "group"