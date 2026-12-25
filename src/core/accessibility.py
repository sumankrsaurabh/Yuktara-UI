"""Backend-neutral accessibility semantics for the native widget tree."""
from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite

from layout import LayoutNode, Rect
from layout.node import ACCESSIBILITY_ACTIONS

MAX_STRING_LENGTH = 4096
MAX_IDENTIFIER_LENGTH = 256
MAX_TREE_DEPTH = 128
MAX_SEMANTIC_NODES = 10_000


def _validate_text(value: str | None, name: str, *, max_length: int = MAX_STRING_LENGTH) -> None:
    if value is None:
        return
    if not isinstance(value, str):
        raise TypeError(f"SemanticNode.{name} must be a string or None")
    if "\x00" in value:
        raise ValueError(f"SemanticNode.{name} must not contain null bytes")
    if len(value) > max_length:
        raise ValueError(f"SemanticNode.{name} exceeds maximum length of {max_length}")


def _validate_finite_float(value: float | None, name: str) -> None:
    if value is None:
        return
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(float(value)):
        raise ValueError(f"SemanticNode.{name} must be a finite number or None")


@dataclass(frozen=True, slots=True)
class SemanticNode:
    role: str
    label: str | None = None
    value: str | None = None
    hint: str | None = None
    disabled: bool = False
    checked: bool | None = None
    selected: bool | None = None
    expanded: bool | None = None
    focused: bool = False
    bounds: Rect = field(default_factory=Rect)
    children: tuple["SemanticNode", ...] = ()
    identifier: str | None = None
    role_description: str | None = None
    orientation: str | None = None
    live: str | None = None
    read_only: bool | None = None
    required: bool | None = None
    invalid: bool | None = None
    range_min: float | None = None
    range_max: float | None = None
    range_value: float | None = None
    actions: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.role, str) or not self.role.strip():
            raise ValueError("SemanticNode.role must be a non-empty string")
        if "\x00" in self.role or len(self.role) > MAX_IDENTIFIER_LENGTH:
            raise ValueError(
                f"SemanticNode.role must be at most {MAX_IDENTIFIER_LENGTH} chars without null bytes"
            )
        _validate_text(self.label, "label")
        _validate_text(self.value, "value")
        _validate_text(self.hint, "hint")
        _validate_text(self.identifier, "identifier", max_length=MAX_IDENTIFIER_LENGTH)
        _validate_text(self.role_description, "role_description", max_length=MAX_IDENTIFIER_LENGTH)
        _validate_text(self.orientation, "orientation", max_length=MAX_IDENTIFIER_LENGTH)
        _validate_text(self.live, "live", max_length=MAX_IDENTIFIER_LENGTH)

        _validate_finite_float(self.range_min, "range_min")
        _validate_finite_float(self.range_max, "range_max")
        _validate_finite_float(self.range_value, "range_value")
        if (
            self.range_min is not None
            and self.range_max is not None
            and self.range_min > self.range_max
        ):
            raise ValueError("SemanticNode.range_min must not exceed range_max")

        if not isinstance(self.bounds, Rect):
            raise TypeError("SemanticNode.bounds must be a Rect")

        children = tuple(self.children)
        for child in children:
            if not isinstance(child, SemanticNode):
                raise TypeError("SemanticNode.children must contain only SemanticNode instances")
        object.__setattr__(self, "children", children)

        actions = tuple(self.actions)
        for action in actions:
            if not isinstance(action, str) or not action.strip() or "\x00" in action:
                raise ValueError("SemanticNode.actions must contain non-empty strings without null bytes")
        object.__setattr__(self, "actions", actions)


def _overlay_root(item: object) -> LayoutNode:
    root = item.root if hasattr(item, "root") else item
    if not isinstance(root, LayoutNode):
        raise TypeError("overlay items must be LayoutNode instances or expose a LayoutNode .root")
    return root


def _has_semantic_metadata(node: LayoutNode) -> bool:
    return any((
        node.accessibility_role is not None,
        node.accessibility_label is not None,
        node.accessibility_value is not None,
        node.accessibility_hint is not None,
        node.accessibility_identifier is not None,
        node.accessibility_role_description is not None,
        node.accessibility_live is not None,
        node.accessibility_focused,
        bool(node.accessibility_actions),
    ))


def build_accessibility_tree(root: LayoutNode | None, *, overlays=()) -> SemanticNode | None:
    """Translate app and optional overlay trees into an immutable semantic snapshot.

    Hidden nodes prune their entire subtree. Purely structural layout
    containers without semantic metadata are flattened so screen readers do not
    traverse empty wrapper groups. Identifiers must be unique within the
    *exposed* snapshot. When a visible modal overlay is active, content behind
    the topmost modal is removed before identifiers are checked.
    """
    if root is None:
        return None
    if not isinstance(root, LayoutNode):
        raise TypeError("root must be a LayoutNode or None")

    overlay_items = tuple(overlays)
    modal_index = next(
        (
            index
            for index in range(len(overlay_items) - 1, -1, -1)
            if not _overlay_root(overlay_items[index]).accessibility_hidden
            and (
                bool(getattr(overlay_items[index], "modal", False))
                or _overlay_root(overlay_items[index]).accessibility_role == "dialog-overlay"
            )
        ),
        None,
    )
    active_overlays = overlay_items[modal_index:] if modal_index is not None else overlay_items
    identifiers: set[str] = set()
    visited: set[int] = set()
    node_count = 0

    def collect(
        node: LayoutNode,
        *,
        inherited_disabled: bool = False,
        depth: int = 0,
    ) -> tuple[SemanticNode, ...]:
        nonlocal node_count
        if depth > MAX_TREE_DEPTH:
            raise ValueError(f"accessibility tree exceeds maximum depth of {MAX_TREE_DEPTH}")
        if node.accessibility_hidden:
            return ()
        node_id = id(node)
        if node_id in visited:
            raise ValueError("cycle detected in layout tree while building accessibility snapshot")
        visited.add(node_id)
        try:
            disabled = inherited_disabled or node.accessibility_disabled
            children: list[SemanticNode] = []
            for child in node.children:
                children.extend(collect(child, inherited_disabled=disabled, depth=depth + 1))

            if not _has_semantic_metadata(node):
                return tuple(children)

            node_count += 1
            if node_count > MAX_SEMANTIC_NODES:
                raise RuntimeError(
                    f"accessibility tree limit ({MAX_SEMANTIC_NODES} nodes) reached"
                )

            identifier = node.accessibility_identifier
            if identifier is not None:
                _validate_text(identifier, "identifier", max_length=MAX_IDENTIFIER_LENGTH)
                if identifier in identifiers:
                    raise ValueError(f"duplicate accessibility identifier: {identifier}")
                identifiers.add(identifier)

            role = node.accessibility_role or "group"
            label = node.accessibility_label
            if label is None and role in {"text", "label"} and node.text:
                label = node.text

            return (
                SemanticNode(
                    role=role,
                    label=label,
                    value=node.accessibility_value,
                    hint=node.accessibility_hint,
                    disabled=disabled,
                    checked=node.accessibility_checked,
                    selected=node.accessibility_selected,
                    expanded=node.accessibility_expanded,
                    focused=node.accessibility_focused,
                    bounds=node.bounds,
                    children=tuple(children),
                    identifier=identifier,
                    role_description=node.accessibility_role_description,
                    orientation=node.accessibility_orientation,
                    live=node.accessibility_live,
                    read_only=node.accessibility_read_only,
                    required=node.accessibility_required,
                    invalid=node.accessibility_invalid,
                    range_min=node.accessibility_range_min,
                    range_max=node.accessibility_range_max,
                    range_value=node.accessibility_range_value,
                    actions=node.accessibility_actions,
                ),
            )
        finally:
            visited.discard(node_id)

    def build_root(node: LayoutNode) -> SemanticNode | None:
        nodes = collect(node)
        if not nodes:
            return None
        if (
            len(nodes) == 1
            and node.kind in {"row", "column", "box", "stack"}
            and not _has_semantic_metadata(node)
        ):
            return SemanticNode(
                role="group",
                label=node.accessibility_label,
                bounds=node.bounds,
                children=nodes,
            )
        if len(nodes) == 1:
            return nodes[0]
        return SemanticNode(
            role="group",
            label=node.accessibility_label,
            bounds=node.bounds,
            children=nodes,
        )

    overlay_nodes: list[SemanticNode] = []
    for item in active_overlays:
        overlay_nodes.extend(collect(_overlay_root(item)))

    base = None if modal_index is not None else build_root(root)
    if not overlay_nodes:
        return base
    children = (
        tuple(overlay_nodes)
        if modal_index is not None
        else (((base,) if base is not None else ()) + tuple(overlay_nodes))
    )
    return SemanticNode(
        role="application",
        label=root.accessibility_label,
        bounds=root.bounds,
        children=children,
    )


__all__ = ["SemanticNode", "build_accessibility_tree", "ACCESSIBILITY_ACTIONS"]