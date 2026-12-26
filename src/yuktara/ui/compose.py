"""Compose-inspired functional UI API for Yuktara UI.

Supports both nested context-manager scopes and direct positional composition
inside ``@composable`` functions without requiring explicit ``.build()`` calls:

    from yuktara.ui import Modifier
    from yuktara.ui.compose import Button, Column, Row, Text
    from yuktara.ui.lifecycle import composable, remember_state

    @composable
    def Counter():
        count = remember_state(0)
        with Column(spacing=12, modifier=Modifier().padding(16)):
            Text(f"Count: {count.value}", role="headline")
            with Row(spacing=8):
                Button("Decrement", on_click=lambda _: count.update(lambda n: n - 1))
                Button("Increment", on_click=lambda _: count.update(lambda n: n + 1))
"""
from __future__ import annotations

from contextvars import Token
from typing import Any

from layout import LayoutNode
from reactivity._composition import (
    _ACTIVE_LAYOUT_NODE_IDS,
    _ACTIVE_LAYOUT_NODES,
    emit_layout_node,
)


def _materialize(child: Any) -> LayoutNode:
    if isinstance(child, LayoutNode):
        return child
    build = getattr(child, "build", None)
    if callable(build):
        node = build()
        if isinstance(node, LayoutNode):
            return node
    raise TypeError(f"Expected a LayoutNode or buildable widget, got {type(child).__name__}")


def _emit(widget_name: str, *args: Any, consumed: tuple[Any, ...] = (), **kwargs: Any) -> LayoutNode:
    import components.material3 as m3

    widget_cls = getattr(m3, widget_name)
    node = widget_cls(*args, **kwargs).build()
    if not isinstance(node, LayoutNode):
        raise TypeError(f"{widget_name}.build() must return a LayoutNode")
    return emit_layout_node(node, consumed=consumed)


class _ContainerScope:
    """LayoutNode container that also acts as a ``with`` scope for child calls."""

    def __init__(self, widget_name: str, options: dict[str, Any]) -> None:
        self._widget_name = widget_name
        self._options = options
        self._nodes: list[LayoutNode] = []
        self._node_ids: set[int] = set()
        self._tokens: tuple[Token[Any], Token[Any]] | None = None
        self.node: LayoutNode | None = None

    def __enter__(self) -> LayoutNode:
        t_nodes = _ACTIVE_LAYOUT_NODES.set(self._nodes)
        t_ids = _ACTIVE_LAYOUT_NODE_IDS.set(self._node_ids)
        self._tokens = (t_nodes, t_ids)
        return self._build_placeholder()

    def _build_placeholder(self) -> LayoutNode:
        return LayoutNode.box()

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        if self._tokens is not None:
            _ACTIVE_LAYOUT_NODES.reset(self._tokens[0])
            _ACTIVE_LAYOUT_NODE_IDS.reset(self._tokens[1])
            self._tokens = None
        if exc_type is not None:
            return
        import components.material3 as m3

        widget_cls = getattr(m3, self._widget_name)
        kwargs = dict(self._options)
        if self._widget_name in ("Box", "Surface", "Card"):
            if len(self._nodes) == 1:
                kwargs["child"] = self._nodes[0]
            elif len(self._nodes) > 1:
                kwargs["child"] = LayoutNode.column(*self._nodes)
        else:
            kwargs["children"] = tuple(self._nodes)
        node = widget_cls(**kwargs).build()
        if not isinstance(node, LayoutNode):
            raise TypeError(f"{self._widget_name}.build() must return a LayoutNode")
        self.node = emit_layout_node(node)


def Column(*children: Any, spacing: float = 8, **options: Any) -> Any:
    """Create a vertical layout container (supports positional args or ``with``)."""
    if children:
        nodes = tuple(_materialize(c) for c in children)
        return _emit("Column", children=nodes, spacing=spacing, consumed=nodes, **options)
    if "children" in options:
        raw = options.pop("children")
        nodes = tuple(_materialize(c) for c in raw)
        return _emit("Column", children=nodes, spacing=spacing, consumed=nodes, **options)
    return _ContainerScope("Column", {"spacing": spacing, **options})


def Row(*children: Any, spacing: float = 8, **options: Any) -> Any:
    """Create a horizontal layout container (supports positional args or ``with``)."""
    if children:
        nodes = tuple(_materialize(c) for c in children)
        return _emit("Row", children=nodes, spacing=spacing, consumed=nodes, **options)
    if "children" in options:
        raw = options.pop("children")
        nodes = tuple(_materialize(c) for c in raw)
        return _emit("Row", children=nodes, spacing=spacing, consumed=nodes, **options)
    return _ContainerScope("Row", {"spacing": spacing, **options})


def Box(child: Any = None, **options: Any) -> Any:
    """Create a box container (supports a single child or ``with``)."""
    if child is not None:
        node = _materialize(child)
        return _emit("Box", child=node, consumed=(node,), **options)
    if "child" in options and options["child"] is not None:
        node = _materialize(options.pop("child"))
        return _emit("Box", child=node, consumed=(node,), **options)
    return _ContainerScope("Box", options)


def Surface(child: Any = None, **options: Any) -> Any:
    """Create a surface container (supports a single child or ``with``)."""
    if child is not None:
        node = _materialize(child)
        return _emit("Surface", child=node, consumed=(node,), **options)
    if "child" in options and options["child"] is not None:
        node = _materialize(options.pop("child"))
        return _emit("Surface", child=node, consumed=(node,), **options)
    return _ContainerScope("Surface", options)


def Card(child: Any = None, **options: Any) -> Any:
    """Create a card container (supports a single child or ``with``)."""
    if child is not None:
        node = _materialize(child)
        return _emit("Card", child=node, consumed=(node,), **options)
    if "child" in options and options["child"] is not None:
        node = _materialize(options.pop("child"))
        return _emit("Card", child=node, consumed=(node,), **options)
    return _ContainerScope("Card", options)


def Text(text: str, **options: Any) -> LayoutNode:
    """Emit a Text node into the active composition scope."""
    return _emit("Text", text, **options)


def Button(label: str, **options: Any) -> LayoutNode:
    """Emit a Button node into the active composition scope."""
    return _emit("Button", label, **options)


def Spacer(*, weight: float | None = None, **options: Any) -> LayoutNode:
    """Emit a Spacer node into the active composition scope."""
    if weight is not None:
        if "flex" in options:
            raise TypeError("Spacer accepts either weight or flex, not both")
        options["flex"] = weight
    return _emit("Spacer", **options)


def Icon(name: str, **options: Any) -> LayoutNode:
    """Emit an Icon node into the active composition scope."""
    return _emit("Icon", name, **options)


def Image(source: Any, **options: Any) -> LayoutNode:
    """Emit an Image node into the active composition scope."""
    return _emit("Image", source, **options)


def Divider(**options: Any) -> LayoutNode:
    """Emit a Divider node into the active composition scope."""
    return _emit("Divider", **options)


def TextField(**options: Any) -> LayoutNode:
    """Emit a TextField node into the active composition scope."""
    return _emit("TextField", **options)


def Checkbox(**options: Any) -> LayoutNode:
    """Emit a Checkbox node into the active composition scope."""
    return _emit("Checkbox", **options)


def Switch(**options: Any) -> LayoutNode:
    """Emit a Switch node into the active composition scope."""
    return _emit("Switch", **options)


def Slider(**options: Any) -> LayoutNode:
    """Emit a Slider node into the active composition scope."""
    return _emit("Slider", **options)


__all__ = [
    "Box",
    "Button",
    "Card",
    "Checkbox",
    "Column",
    "Divider",
    "Icon",
    "Image",
    "Row",
    "Slider",
    "Spacer",
    "Surface",
    "Switch",
    "Text",
    "TextField",
]
