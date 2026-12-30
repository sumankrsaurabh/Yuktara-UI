from types import SimpleNamespace

import pytest

import component
from compose.modifier import Modifier
from core.theme import NativeTheme
import components.material3 as retained
import yuktara
from compose.animations import AnimationClock, LocalAnimationClock
from components._base import _blend_colors, _state_colors
from components.data_views import TreeItem, TreeView
from components.accessibility import TextScale
from core.colors import Color, ColorTheme, contrast_failures
from rendering.tree_painter import parse_color


MATERIAL3_COMPONENTS = frozenset(
    {
        "Button", "ElevatedButton", "FilledTonalButton", "OutlinedButton", "TextButton",
        "IconButton", "IconToggleButton", "FloatingActionButton", "ExtendedFloatingActionButton", "SegmentedButton",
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
        "SearchBar", "DockedSearchBar", "Badge", "BadgedBox", "LinearProgressIndicator",
        "CircularProgressIndicator", "Snackbar", "SnackbarHost", "Tooltip", "PlainTooltip",
        "RichTooltip", "Text", "Icon", "Image",
    }
)


def test_app_facing_api_exposes_only_material_components_not_layout_internals():
    unit_api = {
        "Duration", "Dp", "Percent", "TextUnit", "dp", "duration_seconds",
        "milliseconds", "percent", "seconds", "sp",
    }
    from yuktara.ui.compose import __all__ as compose_exports
    assert set(component.__all__) == set(compose_exports) | unit_api
    assert all(callable(getattr(component, name)) for name in MATERIAL3_COMPONENTS)
    assert component.Alignment is yuktara.Alignment
    assert component.Arrangement is yuktara.Arrangement
    assert not any(hasattr(component, name) for name in ("LayoutNode", "MainAxisAlignment", "Rect", "Constraints"))
    assert not any(hasattr(yuktara, name) for name in ("LayoutNode", "MainAxisAlignment", "Rect", "Constraints"))


def test_public_app_api_reexports_material_components():
    assert all(getattr(yuktara, name) is getattr(component, name) for name in MATERIAL3_COMPONENTS)


def test_material_button_variants_have_dedicated_defaults():
    theme = NativeTheme.light()
    def save():
        pass
    assert component.ElevatedButton(save, "Save").shadow_elevation > 0
    assert component.FilledTonalButton(save, "Save", theme=theme).background == theme.primary_soft
    assert component.OutlinedButton(save, "Save").border_width == 1
    assert component.TextButton(save, "Save").background is None
    assert component.ExtendedFloatingActionButton(save, "Create").accessibility_label == "Create"


def test_outline_button_hover_fades_accent_and_icon_together():
    button = component.OutlinedButton(
        lambda: None, content=lambda: (component.Icon("folder"), component.Text("Open")),
    )
    icon = button.children[0]
    resting_background = button.background
    resting_ink = icon.text_color
    clock = AnimationClock()

    with LocalAnimationClock.provides(clock):
        button.on_pointer_enter(None)
        assert button.background == resting_background
        assert icon.text_color == resting_ink
        clock.tick(0.075)
        assert button.background != resting_background
        assert icon.text_color != resting_ink
        hover_ink = icon.text_color
        button.on_pointer_leave(None)
        clock.tick(0.2)
        assert button.background == resting_background
        assert icon.text_color == resting_ink
        assert hover_ink != resting_ink


def test_hover_color_blends_hex_and_rgb_backgrounds_instead_of_using_solid_fallback():
    theme = NativeTheme.light()
    expected = _blend_colors(0xFF808080, theme.foreground, 0.06)

    assert _state_colors("#808080", theme)[0] == expected
    assert _state_colors(0x808080, theme)[0] == expected


def test_clickable_card_hover_and_press_use_tinted_background_layers():
    theme = NativeTheme.light()
    card = retained.Card(
        title="Card", on_click=lambda _event=None: None, theme=theme,
    ).build()
    resting = card.background
    clock = AnimationClock()

    with LocalAnimationClock.provides(clock):
        card.on_pointer_enter(None)
        assert card.background == resting
        clock.tick(0.075)
        assert card.background != resting
        assert card.background != theme.primary_soft
        card.on_pointer_down(None)
        clock.tick(0.05)
        assert card.background != theme.surface_container_high
        card.on_pointer_up(
            SimpleNamespace(pointer=SimpleNamespace(source="mouse")),
        )
        clock.tick(0.2)
        assert card.background != resting
        card.on_pointer_leave(None)
        clock.tick(0.2)
        assert card.background == resting


def test_pointerless_activation_release_does_not_leave_hover_color_stuck():
    button = component.IconButton(lambda: None, "settings", content_description="Settings")
    clock = AnimationClock()

    with LocalAnimationClock.provides(clock):
        button.on_pointer_enter(None)
        clock.tick(0.2)
        assert button.background is not None
        button.on_pointer_down(None)
        clock.tick(0.05)
        button.on_pointer_up(SimpleNamespace(pointer=None))
        clock.tick(0.2)
        assert button.background is None


def test_button_content_accessibility_inheritance_and_text_scaling():
    button = component.Button(lambda: None, "Save")
    assert button.accessibility_role == "button"
    assert button.accessibility_label == "Save"

    named_icon_button = component.Button(
        lambda: None,
        content=lambda: (component.Icon("save"), component.Text("Save")),
        modifier=Modifier().semantics(label="Save document"),
    )
    assert named_icon_button.accessibility_label == "Save document"
    assert named_icon_button.children[-1].accessibility_hidden

    initial_size = button.font_size
    scaled = TextScale(child=button, scale=1.5).build()
    assert scaled.font_size == initial_size * 1.5


def test_semantic_colors_validate_hex_rgb_argb_and_high_contrast_themes():
    assert parse_color("#abc") == 0xFFAABBCC
    assert parse_color("#123456") == 0xFF123456
    assert parse_color("#80123456") == 0x80123456
    assert Color.from_hex("#12345680").to_argb() == 0x80123456

    with pytest.raises(ValueError):
        parse_color("#12GG56")
    with pytest.raises(TypeError):
        parse_color(True)

    for scheme in ("light-high-contrast", "dark-high-contrast"):
        theme = ColorTheme.for_scheme(scheme)
        assert theme.is_high_contrast
        assert not contrast_failures(theme.colors)


def test_color_state_animation_does_not_invalidate_layout_measurement():
    button = component.TextButton(lambda: None, "Hover me")
    layout_revision = button._layout_revision
    clock = AnimationClock()

    with LocalAnimationClock.provides(clock):
        button.on_pointer_enter(None)
        clock.tick(0.2)
        assert button.background is not None
        assert button._layout_revision == layout_revision


def test_tree_item_hover_does_not_replace_transparent_background_with_solid_fill():
    theme = NativeTheme.light()
    tree = TreeView(items=(TreeItem("Documents", key="documents"),), theme=theme).build()
    item = tree.children[0]
    clock = AnimationClock()

    with LocalAnimationClock.provides(clock):
        item.on_pointer_enter(None)
        assert item.background is None
        clock.tick(0.075)
        alpha = (item.background >> 24) & 0xFF
        assert 0 < alpha < 0xFF
        item.on_pointer_leave(None)
        clock.tick(0.2)
        assert item.background is None


def test_segmented_button_supports_single_and_multi_selection():
    single = retained.SegmentedButton(options=("Day", "Week"), value="Day")
    single_root = single.build()
    assert single_root.accessibility_value == "Day"
    single._choose("Week")
    assert single_root.accessibility_value == "Week"

    multi = retained.SegmentedButton(
        options=("Bold", "Italic"), value=("Bold",), multiple=True
    )
    multi_root = multi.build()
    multi._choose("Italic")
    assert multi.value == ("Bold", "Italic")
    assert [node.accessibility_selected for node in multi_root.children] == [True, True]


def test_range_slider_has_two_accessible_adjustable_thumbs():
    slider = retained.RangeSlider(start=20, end=80)
    root = slider.build()
    assert [node.accessibility_role for node in root.children] == ["slider", "slider"]
    assert [node.accessibility_range_value for node in root.children] == [20, 80]
    slider._set_range(30, 70)
    assert [node.accessibility_range_value for node in root.children] == [30, 70]


def test_canvas_component_runs_its_draw_callback_with_component_bounds():
    calls = []
    canvas = retained.Canvas(on_draw=lambda renderer, bounds: calls.append((renderer, bounds)))
    root = canvas.build()
    renderer = object()
    bounds = object()
    root.paint_callback(renderer, type("Target", (), {"bounds": bounds})())
    assert calls == [(renderer, bounds)]


def test_badged_box_composes_only_component_content():
    root = retained.BadgedBox(content=retained.Text("Inbox"), badge=retained.Badge("2")).build()
    assert root.accessibility_role == "group"
    assert len(root.children) == 2


def test_scroll_field_supports_scroll_and_input_modes():
    scroll = retained.ScrollField(value="Small", options=("Small", "Large"))
    root = scroll.build()
    scroll._move(1)
    assert scroll.value == "Large"
    assert root.accessibility_value == "Large"

    field = retained.ScrollField(value="12", mode="input")
    assert field.build().accessibility_role == "group"