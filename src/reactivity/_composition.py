"""Helpers for collecting layout nodes emitted during composition."""
from __future__ import annotations

from contextvars import ContextVar
from typing import Callable

from layout import LayoutNode

_ACTIVE_LAYOUT_NODES: ContextVar[list[LayoutNode] | None] = ContextVar(
    "yuktara_active_layout_nodes", default=None
)


def emit_layout_node(
    node: LayoutNode, *, consumed: tuple[object, ...] = ()
) -> LayoutNode:
    """Record a DSL node, replacing any emitted children it adopts."""
    nodes = _ACTIVE_LAYOUT_NODES.get()
    if nodes is not None:
        consumed_ids = {id(child) for child in consumed}
        if consumed_ids:
            nodes[:] = [item for item in nodes if id(item) not in consumed_ids]
        nodes.append(node)
    return node


def capture_layout_content(
    composer: Callable[[], object],
    *,
    normalize: Callable[[object], LayoutNode] | None = None,
) -> object:
    """Use an explicit result or collect emitted nodes as implicit content."""
    nodes: list[LayoutNode] = []
    token = _ACTIVE_LAYOUT_NODES.set(nodes)
    try:
        content = composer()
    finally:
        _ACTIVE_LAYOUT_NODES.reset(token)

    if content is not None:
        return normalize(content) if normalize is not None else content
    if not nodes:
        return None

    return nodes[0] if len(nodes) == 1 else LayoutNode.column(*nodes)