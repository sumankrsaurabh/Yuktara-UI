"""Tests for the Compose-style functional and context-manager UI API."""
from __future__ import annotations

import yuktara.ui as ui
from layout import LayoutEngine, LayoutNode, Rect
from yuktara.ui import Modifier
from yuktara.ui.compose import Button, Card, Column, Row, Spacer, Surface, Text
from yuktara.ui.lifecycle import composable, flush_recompositions, remember_state


def test_compose_with_scopes_build_and_recompose():
    clicks = []
    holder = {}

    @composable
    def Counter():
        count = remember_state(0)
        holder["count"] = count
        with Column(spacing=12, modifier=Modifier().padding(16)):
            Text(f"Count: {count.value}", role="headline")
            with Row(spacing=8):
                Button("Dec", on_click=lambda _: count.update(lambda n: n - 1))
                Spacer(weight=1)
                Button("Inc", on_click=lambda _: (clicks.append(1), count.update(lambda n: n + 1)))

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
            Card(Row(Text("Left"), Spacer(weight=1), Button("Action"))),
            spacing=10,
        )

    root = Dashboard()
    assert isinstance(root, LayoutNode)
    assert root.kind == "column"
    assert len(root.children) == 2
    LayoutEngine().layout(root, Rect(0, 0, 320, 240))
    assert root.bounds.height == 240


def test_existing_class_api_and_ui_namespace_remain_compatible():
    assert ui.UI is not None
    node = ui.Column(children=(ui.Text("Legacy"), ui.Button("OK"))).build()
    assert isinstance(node, LayoutNode)
    assert len(node.children) == 2
