"""Tests for the Compose-style functional and context-manager UI API."""
from __future__ import annotations

from yuktara.ui import Arrangement
from yuktara.theme import dp
import pytest

import yuktara.ui as ui
import yuktara.ui.material3 as material3
import yuktara.ui.compose as compose_api
from layout import LayoutEngine, LayoutNode, Rect
from yuktara.ui import Modifier
from yuktara.ui.compose import (
    Badge,
    Button,
    Card,
    Column,
    Icon,
    Icons,
    Row,
    Spacer,
    Surface,
    Text,
)
from yuktara.ui.lifecycle import composable, flush_recompositions, remember_state


def test_compose_with_scopes_build_and_recompose():
    clicks = []
    holder = {}

    @composable
    def Counter():
        count = remember_state(0)
        holder["count"] = count
        with Column(verticalArrangement=Arrangement.spacedBy("12dp"), modifier=Modifier().padding(dp(16))):
            Text(f"Count: {count.value}", role="headline")
            with Row(horizontalArrangement=Arrangement.spacedBy("8dp")):
                Button(lambda: count.update(lambda n: n - 1), "Dec")
                Spacer()
                Button(lambda: (clicks.append(1), count.update(lambda n: n + 1)), "Inc")

    root = Counter()
    scope = root._recompose_scope
    assert isinstance(root, LayoutNode)
    col = root.children[0]
    assert root.kind == "box" and col.kind == "column"
    assert len(col.children) == 2
    assert col.children[0].text == "Count: 0"
    assert col.children[1].kind == "row"
    assert len(col.children[1].children) == 3

    LayoutEngine().layout(root, Rect(0, 0, 400, 200))
    assert root.bounds.width == 400

    holder["count"].value = 5
    flush_recompositions()
    assert scope._node.children[0].children[0].text == "Count: 5"


def test_compose_positional_nesting_and_containers():
    @composable
    def Dashboard():
        return Column(
            Surface(Text("Header")),
            Card(Row(Text("Left"), Spacer(), Button(lambda: None, "Action"))),
            verticalArrangement=Arrangement.spacedBy("10dp"),
        )

    root = Dashboard()
    assert isinstance(root, LayoutNode)
    assert root.kind == "column"
    assert len(root.children) == 2
    LayoutEngine().layout(root, Rect(0, 0, 320, 240))
    assert root.bounds.height == 240


def test_ui_namespace_uses_the_same_composables():
    assert ui.UI is not None
    node = ui.Column(ui.Text("Ready"), ui.UI.Button(lambda: None, "OK"))
    assert isinstance(node, LayoutNode)
    assert len(node.children) == 2


def test_icon_composable_accepts_typed_bundled_icons_and_semantics():
    node = Icon(
        image_vector=Icons.Default.Home,
        content_description="Home",
        modifier=Modifier().size(dp(24)),
    )

    assert isinstance(node, LayoutNode)
    assert node.accessibility_role == "image"
    assert node.accessibility_label == "Home"
    assert callable(node.paint_callback)
    assert ui.IconName is type(Icons.Default.Home)
    assert ui.Icons.Default.Home is Icons.Default.Home


def test_component_catalog_is_available_as_composable_functions():
    node = Badge(label="3")

    assert isinstance(node, LayoutNode)
    assert node.accessibility_role is not None
    assert set(material3.__all__).issubset(compose_api.__all__)
    assert all(callable(getattr(compose_api, name)) for name in material3.__all__)


@pytest.mark.parametrize("name", ["Button", "ElevatedButton", "FilledTonalButton", "OutlinedButton", "TextButton"])
def test_functional_button_owns_its_styled_label_after_recomposition(name):
    clicks = []

    @composable
    def Screen():
        count = remember_state(0)

        def increment():
            clicks.append(1)
            count.update(lambda n: n + 1)

        with Column():
            getattr(compose_api, name)(
                content=lambda: Text(f"Save {count.value}", color=0xFF123456),
                on_click=increment,
                modifier=Modifier().width(dp(120)),
            )

    root = Screen()
    scope = root._recompose_scope
    button, = root.children
    assert button.accessibility_label == "Save 0"
    assert button.children[0].text_color == 0xFF123456
    assert button.width == 120
    button.on_click(None)
    flush_recompositions()
    updated, = scope._node.children
    assert updated.accessibility_label == "Save 1"
    assert clicks == [1]


def test_dialog_content_and_empty_containers_have_one_parent():
    @composable
    def Screen():
        with Column():
            compose_api.AlertDialog(title="Confirm", content=Text("Body"))
            Column(Row())

    dialog, column = Screen().children
    assert [child.text for child in dialog.children].count("Body") == 1
    row, = column.children
    assert row.kind == "row" and not row.children
    assert composable(lambda: Row())().kind == "row"


def test_spacer_modifier_distinguishes_fixed_and_flexible_gaps():
    fixed = Modifier().width(dp(12))
    gap = Spacer(modifier=Modifier().then(fixed).opacity(0.5))
    flexible = Spacer()
    root = Row(gap, flexible, horizontalArrangement=Arrangement.spacedBy("0dp"))
    LayoutEngine().layout(root, Rect(0, 0, 100, 30))
    assert gap.bounds.width == 12
    assert flexible.bounds.width == 88
    assert Spacer(modifier=Modifier().height(dp(8))).weight == 0
    assert Spacer(modifier=Modifier().size(dp(4)).weight(2)).weight == 2
    assert ui.Spacer(modifier=fixed).weight == 0
    assert ui.Spacer(modifier=fixed.weight(2)).weight == 2
    with pytest.raises(TypeError, match="flex"):
        Spacer(flex=2)


@pytest.mark.parametrize("parent", [LayoutNode.row, LayoutNode.column])
@pytest.mark.parametrize("loading", [False, True])
def test_button_modifier_in_linear_layout(parent, loading):
    layout = Modifier().weight(1).min_width(dp(96)).max_width(dp(320))
    original = ui.Button(lambda: None, "Save", modifier=layout, enabled=not loading)
    migrated = Button(lambda: None, "Save", modifier=layout, enabled=not loading)
    assert (migrated.weight, migrated.min_width, migrated.max_width) == (1, 96, 320)
    for node in (original, migrated):
        LayoutEngine().layout(parent(node), Rect(0, 0, 240, 90))
    assert migrated.bounds == original.bounds
    assert migrated.min_height == original.min_height
    assert migrated.accessibility_disabled == original.accessibility_disabled
