"""Isolate eager content slots from surrounding composition collectors."""
from __future__ import annotations

from typing import Callable, Sequence, TypeAlias

from layout import LayoutNode
from reactivity._composition import _ACTIVE_LAYOUT_NODES, _ACTIVE_LAYOUT_NODE_IDS

Content: TypeAlias = Callable[[], object] | LayoutNode | str | Sequence[object]


def content_nodes(content: object) -> tuple[LayoutNode, ...]:
    if callable(content):
        emitted: list[LayoutNode] = []
        nodes = _ACTIVE_LAYOUT_NODES.set(emitted)
        ids = _ACTIVE_LAYOUT_NODE_IDS.set(set())
        try:
            result = content()
            content = emitted if result is None else result
        finally:
            _ACTIVE_LAYOUT_NODE_IDS.reset(ids)
            _ACTIVE_LAYOUT_NODES.reset(nodes)
    values = content if isinstance(content, (list, tuple)) else (content,)
    result_nodes = []
    for value in values:
        if value is None:
            continue
        if isinstance(value, str):
            from components.display import Text
            value = Text(value).build()
        elif not isinstance(value, LayoutNode) and callable(getattr(value, "build", None)):
            value = value.build()
        if not isinstance(value, LayoutNode):
            raise TypeError("A content slot must emit or return UI elements")
        result_nodes.append(value)
    return tuple(result_nodes)


def single_content(nodes: tuple[LayoutNode, ...]) -> LayoutNode | None:
    if not nodes:
        return None
    return nodes[0] if len(nodes) == 1 else LayoutNode.column(*nodes)
