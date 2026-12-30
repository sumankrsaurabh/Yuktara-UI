from components import Text
import importlib.util

import component
import compose.dsl as dsl
import reactivity
import themes
from component import Button
from components import DownloadProgress, Responsive, StepProgress, UploadProgress, WidgetComponent
from components.catalog import CatalogComponent
from compose.application import run_app
from compose.runtime import DesktopApp, NativeRuntime
from compose.state import composable, mutable_state_of, remember
from core.theme import NativeTheme
from layout import LayoutEngine, LayoutNode, Rect
from components.text_input import TextField


def test_canonical_entry_points_and_theme_are_available():
    assert callable(run_app)
    assert callable(composable)
    assert DesktopApp is not NativeRuntime
    assert isinstance(NativeTheme.resolve("dark"), NativeTheme)
    assert dsl.UI.Text("native DSL").text == "native DSL"


def test_unpublished_compatibility_surfaces_are_removed():
    assert not hasattr(component, "Component")
    assert not hasattr(reactivity, "Component")
    assert not hasattr(reactivity, "LifecycleComponent")
    assert not hasattr(reactivity, "MutableState")
    assert not hasattr(dsl, "Composable")
    assert not hasattr(dsl.UI, "Composable")
    assert not hasattr(themes, "Theme")
    assert not hasattr(themes, "NativeTheme")
    for removed_name in (
        "InteractiveCard", "StatisticsCard", "ListCard", "Panel", "Well", "Section",
    ):
        assert not hasattr(component, removed_name)
    for obsolete_module in (
        "themes.theme",
        "component.progress",
        "component.text_field",
        "component.icon_button",
        "component.stepper",
        "component.segmented_control",
    ):
        assert importlib.util.find_spec(obsolete_module) is None


def test_widget_and_lifecycle_owners_have_canonical_distinct_names():
    button = Button(lambda: None, "Save")

    assert isinstance(button, LayoutNode)
    assert isinstance(NativeRuntime, type)
    assert WidgetComponent.__name__ == "WidgetComponent"
    assert reactivity.ComponentInstance.__name__ == "ComponentInstance"


def test_button_and_icon_names_accept_only_canonical_variants():
    import pytest

    from components._lucide import canonical_icon_name

    assert Button(lambda: None, "Save").accessibility_role == "button"
    with pytest.raises(TypeError, match="variant"):
        Button(lambda: None, "Save", variant="filled")
    assert canonical_icon_name("house") == "house"
    with pytest.raises(ValueError, match="unsupported icon name"):
        canonical_icon_name("home")


def test_text_field_unified_design_keeps_placeholder_and_semantics():
    field = TextField(label="Email", placeholder="name@example.com")
    root = field.build()
    input_node = root._input_node

    assert input_node._editor_node.text == "name@example.com"
    assert input_node._editor_node.accessibility_label == "Email"
    assert root.accessibility_role == "group"
    assert input_node.height == 48
    assert root._input_layer.height == 56
    assert input_node.position == "absolute"
    assert input_node.top == 8
    assert root._input_layer.children[1].position == "absolute"
    assert root._input_layer.children[1].top == 0
    assert root._input_layer.children[1].left == 16
    assert root._input_layer.children[1].background == field.theme.surface
    LayoutEngine().layout(root, Rect(0, 0, 360, 100))
    label_backing = root._input_layer.children[1]
    assert input_node.bounds.y == root._input_layer.bounds.y + 8
    assert label_backing.bounds.y == root._input_layer.bounds.y
    assert input_node.background == field.theme.surface_container_low
    assert input_node.radius == field.theme.radius_large
    assert input_node.focus_ring_width == 2
    input_node.on_focus()
    assert input_node.background == field.theme.surface_container
    assert input_node.border_width == 2


def test_canonical_progress_components_keep_their_semantics():
    steps = StepProgress(steps=("Account", "Review"), current=1).build()
    download = DownloadProgress(title="archive.zip", value=25).build()
    upload = UploadProgress(title="assets.tar.gz", value=50).build()

    assert steps.accessibility_role == "progressbar"
    assert steps.accessibility_range_value == 1
    assert download.accessibility_label == "archive.zip"
    assert download.accessibility_value == "25%"
    assert upload.accessibility_label == "assets.tar.gz"
    assert upload.accessibility_value == "50%"


def test_generated_adaptive_name_remains_a_catalog_shell():
    assert isinstance(Responsive(title="Adaptive"), CatalogComponent)
    assert not isinstance(Button(lambda: None, "Save"), CatalogComponent)


def test_function_composition_builds_a_layout_node():
    @composable
    def screen():
        count = remember(lambda: mutable_state_of(3))
        return dsl.UI.Text(str(count.value))

    root = screen()

    assert isinstance(root, LayoutNode)
    assert root.text == "3"


def test_ui_dsl_can_emit_content_without_returning_it():
    @composable
    def screen():
        dsl.UI.Column(dsl.UI.Text("Implicit content"))

    root = screen()

    assert isinstance(root, LayoutNode)
    assert root.children[0].text == "Implicit content"
