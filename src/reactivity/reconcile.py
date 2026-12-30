"""Keyed retained-tree reconciliation for native LayoutNode trees."""
from __future__ import annotations

from dataclasses import dataclass, fields
from typing import Optional

from layout.node import LayoutNode

MAX_TREE_DEPTH = 256


@dataclass(frozen=True, slots=True)
class ReconcileResult:
    root: LayoutNode
    created: tuple[LayoutNode, ...]
    reused: tuple[LayoutNode, ...]
    removed: tuple[LayoutNode, ...]


# These fields are owned by the live layout/input runtime rather than by a
# component's declarative build function. They intentionally survive a
# component rebuild when the corresponding node is reused.
_RUNTIME_STATE_FIELDS = frozenset({
    "runtime",
    "accessibility_focused",
    "scroll_x",
    "scroll_y",
    "text_scroll_x",
    "text_scroll_y",
    "text_cursor",
    "text_selection",
    "text_composition",
    "focus_visible",
    "_slider_interaction_state",
    "_spinner_phase",
    "_bg_anim_handle",
    "_border_anim_handle",
    "_color_anim_handles",
    "_spring_handles",
    "_spring_velocities",
})

# LayoutNode is the source of truth for declarative fields. Deriving this list
# from the dataclass prevents new public visual, accessibility, grid or event
# fields from silently being omitted from reconciliation in future releases.
_DERIVED_FIELDS = frozenset({
    "layout",
    "text_layout",
    "content_size",
    "max_scroll_x",
    "max_scroll_y",
    "paint_cache",
    "bounds",
    "content_bounds",
    "measured_size",
    "grid_actual_columns",
})
_RECONCILED_FIELDS = tuple(
    item.name
    for item in fields(LayoutNode)
    if item.name not in {"children", *_RUNTIME_STATE_FIELDS, *_DERIVED_FIELDS}
)


def _validate_sibling_keys(nodes: list[LayoutNode] | tuple[LayoutNode, ...]) -> None:
    seen_keys: set[object] = set()
    for node in nodes:
        if not isinstance(node, LayoutNode):
            raise TypeError("all children must be LayoutNode instances")
        if node.key is not None:
            try:
                duplicate = node.key in seen_keys
                seen_keys.add(node.key)
            except TypeError as exc:
                raise TypeError("layout node keys must be hashable") from exc
            if duplicate:
                raise ValueError(f"duplicate sibling key: {node.key!r}")


def _validate_tree(
    node: LayoutNode,
    seen_instances: set[int] | None = None,
    depth: int = 0,
) -> None:
    if depth > MAX_TREE_DEPTH:
        raise RecursionError(f"LayoutNode tree exceeds maximum depth of {MAX_TREE_DEPTH}")
    if seen_instances is None:
        seen_instances = set()
    node_id = id(node)
    if node_id in seen_instances:
        raise ValueError("LayoutNode instance cannot appear multiple times in a tree")
    seen_instances.add(node_id)

    _validate_sibling_keys(node.children)
    for child in node.children:
        _validate_tree(child, seen_instances, depth + 1)


def _compatible(old: LayoutNode, new: LayoutNode) -> bool:
    return old.kind == new.kind and (
        (old.key == new.key) if (old.key is not None or new.key is not None) else True
    )


def reconcile(old_root: Optional[LayoutNode], new_root: LayoutNode) -> ReconcileResult:
    """Update an existing tree in place where identity can be preserved.

    Keyed siblings match by key regardless of position. Unkeyed siblings match
    by their positional slot and compatible kind. Declarative fields (including
    callbacks, paint hooks, accessibility metadata and newer widget properties)
    are copied from the new tree. Runtime focus and scroll positions remain on
    reused nodes; measured geometry is recomputed by the next layout pass.
    """
    if old_root is not None and not isinstance(old_root, LayoutNode):
        raise TypeError("old_root must be a LayoutNode or None")
    if not isinstance(new_root, LayoutNode):
        raise TypeError("component build must return a LayoutNode")

    _validate_tree(new_root)
    created: list[LayoutNode] = []
    reused: list[LayoutNode] = []
    removed: list[LayoutNode] = []

    def collect(node: LayoutNode, target: list[LayoutNode], depth: int = 0) -> None:
        if depth > MAX_TREE_DEPTH:
            raise RecursionError(f"LayoutNode tree exceeds maximum depth of {MAX_TREE_DEPTH}")
        target.append(node)
        for child in node.children:
            collect(child, target, depth + 1)

    def walk(old: Optional[LayoutNode], new: LayoutNode) -> LayoutNode:
        if old is None or not _compatible(old, new):
            collect(new, created)
            if old is not None:
                collect(old, removed)
            return new

        reused.append(old)
        old_children = list(old.children)
        new_children = list(new.children)
        _validate_sibling_keys(old_children)

        keyed_old = {child.key: child for child in old_children if child.key is not None}
        unkeyed_old = [child for child in old_children if child.key is None]
        used: set[int] = set()
        result_children: list[LayoutNode] = []
        unkeyed_index = 0

        for child in new_children:
            candidate: Optional[LayoutNode] = None
            if child.key is not None:
                candidate = keyed_old.get(child.key)
            else:
                while unkeyed_index < len(unkeyed_old):
                    possible = unkeyed_old[unkeyed_index]
                    unkeyed_index += 1
                    if id(possible) not in used:
                        candidate = possible
                        break
            if candidate is not None and id(candidate) in used:
                candidate = None
            if candidate is not None and not _compatible(candidate, child):
                candidate = None
            if candidate is not None:
                used.add(id(candidate))
            result_children.append(walk(candidate, child))

        for old_child in old_children:
            if id(old_child) not in used:
                collect(old_child, removed)

        # Preserve live interaction state on the retained node. Declarative
        # configuration and every callback are refreshed from the new build.
        runtime_state = {
            name: getattr(old, name)
            for name in _RUNTIME_STATE_FIELDS
            if hasattr(old, name)
        }
        for name in _RECONCILED_FIELDS:
            setattr(old, name, getattr(new, name))
        old.paint_cache = new.paint_cache
        for name, value in runtime_state.items():
            setattr(old, name, value)
        old.children = result_children
        # A text/configuration update must not expose a stale text layout to
        # painters or hit-testing before the next measure pass.
        old.text_layout = None
        return old

    root = walk(old_root, new_root)
    return ReconcileResult(root, tuple(created), tuple(reused), tuple(removed))


__all__ = ["ReconcileResult", "reconcile"]