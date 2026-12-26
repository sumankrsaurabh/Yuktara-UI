"""Helpers for collecting layout nodes emitted during composition."""
from __future__ import annotations

from collections.abc import Callable, Iterable
from contextvars import ContextVar

from layout import LayoutNode

_ACTIVE_LAYOUT_NODES: ContextVar[list[LayoutNode] | None] = ContextVar(
    "yuktara_active_layout_nodes", default=None
)
_ACTIVE_LAYOUT_NODE_IDS: ContextVar[set[int] | None] = ContextVar(
    "yuktara_active_layout_node_ids", default=None
)


def emit_layout_node(
    node: LayoutNode, *, consumed: Iterable[object] = ()
) -> LayoutNode:
    """Record a DSL node, replacing any emitted children it adopts."""
    if not isinstance(node, LayoutNode):
        raise TypeError("node must be a LayoutNode")
    nodes = _ACTIVE_LAYOUT_NODES.get()
    if nodes is not None:
        node_ids = _ACTIVE_LAYOUT_NODE_IDS.get()
        node_id = id(node)
        if not consumed and node_ids is not None:
            if node_id in node_ids:
                nodes[:] = [item for item in nodes if id(item) != node_id]
            else:
                node_ids.add(node_id)
            nodes.append(node)
        else:
            remove_ids = {node_id}
            for child in consumed:
                remove_ids.add(id(child))
            if node_ids is None or any(rid in node_ids for rid in remove_ids):
                nodes[:] = [item for item in nodes if id(item) not in remove_ids]
                if node_ids is not None:
                    node_ids.difference_update(remove_ids)
            if node_ids is not None:
                node_ids.add(node_id)
            nodes.append(node)
    return node


def capture_layout_content(
    composer: Callable[[], object],
    *,
    normalize: Callable[[object], LayoutNode] | None = None,
) -> object:
    """Use an explicit result or collect emitted nodes as implicit content."""
    if not callable(composer):
        raise TypeError("composer must be callable")
    if normalize is not None and not callable(normalize):
        raise TypeError("normalize must be callable or None")

    nodes: list[LayoutNode] = []
    node_ids: set[int] = set()
    token = _ACTIVE_LAYOUT_NODES.set(nodes)
    ids_token = _ACTIVE_LAYOUT_NODE_IDS.set(node_ids)
    try:
        content = composer()
    finally:
        _ACTIVE_LAYOUT_NODE_IDS.reset(ids_token)
        _ACTIVE_LAYOUT_NODES.reset(token)

    if content is not None:
        return normalize(content) if normalize is not None else content
    if not nodes:
        return None

    return nodes[0] if len(nodes) == 1 else LayoutNode.column(*nodes)


__all__ = ["capture_layout_content", "emit_layout_node"]