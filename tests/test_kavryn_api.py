"""Smoke tests for the concise Kavryn developer API."""
from kavryn import (
    Button,
    Card,
    Column,
    Composable,
    Row,
    Text,
    TextArea,
    TextField,
    mutable_state_of,
    native_engine_available,
    remember_state,
)
from yuktara_ui.native.layout import LayoutNode


def test_basic_components_build_layout_nodes():
    field = TextField(value="Ada", placeholder="Name")
    area = TextArea(value="Hello", placeholder="Message")
    button = Button("Save")
    card = Card(Text("Profile"), field, area, button)
    root = Column(card, Row(Text("Ready")))

    assert all(isinstance(node, LayoutNode) for node in (field, area, button, card, root))


def test_composable_decorator_builds_a_screen():
    @Composable
    def App():
        return Column(Text("Hello"), Button("Continue"))

    assert isinstance(App(), LayoutNode)


def test_observable_state_updates():
    count = mutable_state_of(0)
    count.update(lambda value: value + 1)
    assert count.value == 1


def test_remember_state_outside_composition_is_still_usable():
    state = remember_state("ready")
    assert state.value == "ready"
    state.value = "done"
    assert state.value == "done"


def test_native_bridge_is_optional():
    assert isinstance(native_engine_available(), bool)
