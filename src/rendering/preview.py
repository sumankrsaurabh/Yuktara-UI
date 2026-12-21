"""Deterministic, backend-free viewport previews for native layout trees.

The preview harness runs the real layout engine against a sequence of logical
viewport profiles and records the selected adaptive variants and node bounds.
It does not create a window, renderer, or framebuffer.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Sequence

from components.adaptive_helpers import WindowAdaptiveInfo, compute_window_adaptive_info
from layout import LayoutEngine, LayoutNode, Rect


@dataclass(frozen=True, slots=True)
class ViewportProfile:
    """A logical viewport and display scale used by a preview pass."""

    name: str
    width: float
    height: float
    scale: float = 1.0

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("viewport profile name must not be empty")
        for value, label in ((self.width, "width"), (self.height, "height"),
                             (self.scale, "scale")):
            if (isinstance(value, bool) or not isinstance(value, (int, float))
                    or not isfinite(float(value)) or value <= 0):
                raise ValueError(f"viewport profile {label} must be a finite positive number")
            object.__setattr__(self, label, float(value))


@dataclass(frozen=True, slots=True)
class NodeLayoutSnapshot:
    """Measured and arranged bounds for one node in the active layout tree."""

    path: tuple[int, ...]
    kind: str
    key: str | None
    bounds: tuple[float, float, float, float]
    accessibility_label: str | None
    active_variant_index: int | None = None
    grid_columns: int | None = None


@dataclass(frozen=True, slots=True)
class ViewportPreview:
    """Result of laying out a tree at one viewport profile."""

    profile: ViewportProfile
    backing_pixel_size: tuple[int, int]
    active_variant_index: int | None
    nodes: tuple[NodeLayoutSnapshot, ...]
    adaptive_info: WindowAdaptiveInfo | None = None

    def node_by_key(self, key: str) -> NodeLayoutSnapshot | None:
        return next((node for node in self.nodes if node.key == key), None)

    def node_by_path(self, path: Sequence[int]) -> NodeLayoutSnapshot | None:
        target = tuple(path)
        return next((node for node in self.nodes if node.path == target), None)


class AdaptivePreviewHarness:
    """Run the production layout engine against named viewport profiles.

    The same retained root is laid out repeatedly, just as it is during native
    window resizing. The harness records the active tree after each pass.
    """

    def __init__(
            self,
            root: LayoutNode,
            profiles: Sequence[ViewportProfile],
            engine: LayoutEngine | None = None,
    ):
        if not isinstance(root, LayoutNode):
            raise TypeError("root must be a LayoutNode")
        if isinstance(profiles, (str, bytes)):
            raise TypeError("profiles must be a sequence of ViewportProfile instances")
        profile_tuple = tuple(profiles)
        if not profile_tuple:
            raise ValueError("at least one viewport profile is required")
        if any(not isinstance(profile, ViewportProfile) for profile in profile_tuple):
            raise TypeError("profiles must contain ViewportProfile instances")
        names = [profile.name for profile in profile_tuple]
        if len(names) != len(set(names)):
            raise ValueError("viewport profile names must be unique")
        if engine is not None and not isinstance(engine, LayoutEngine):
            raise TypeError("engine must be a LayoutEngine or None")
        self.root = root
        self.profiles = profile_tuple
        self.engine = engine or LayoutEngine()

    @staticmethod
    def _snapshot_tree(root: LayoutNode) -> tuple[NodeLayoutSnapshot, ...]:
        snapshots: list[NodeLayoutSnapshot] = []

        def visit(node: LayoutNode, path: tuple[int, ...]) -> None:
            bounds = node.bounds
            active_index = (
                node.responsive_active_index
                if node.kind in {"responsive", "adaptive"} else None
            )
            snapshots.append(NodeLayoutSnapshot(
                path=path,
                kind=node.kind,
                key=node.key,
                bounds=(bounds.x, bounds.y, bounds.width, bounds.height),
                accessibility_label=node.accessibility_label,
                active_variant_index=active_index,
                grid_columns=node.grid_actual_columns if node.kind == "grid" else None,
            ))
            for index, child in enumerate(node.children):
                visit(child, path + (index,))

        visit(root, ())
        return tuple(snapshots)

    def run(self) -> tuple[ViewportPreview, ...]:
        """Return one immutable layout snapshot per configured viewport."""
        previews: list[ViewportPreview] = []
        for profile in self.profiles:
            adaptive_info = compute_window_adaptive_info(
                profile.width,
                profile.height,
                scale_x=profile.scale,
                scale_y=profile.scale,
            )
            if hasattr(self.engine, "adaptive_info"):
                self.engine.adaptive_info = adaptive_info
            self.engine.layout(
                self.root,
                Rect(0.0, 0.0, profile.width, profile.height),
            )
            previews.append(ViewportPreview(
                profile=profile,
                backing_pixel_size=(
                    adaptive_info.pixel_width,
                    adaptive_info.pixel_height,
                ),
                active_variant_index=(
                    self.root.responsive_active_index
                    if self.root.kind in {"responsive", "adaptive"} else None
                ),
                nodes=self._snapshot_tree(self.root),
                adaptive_info=adaptive_info,
            ))
        return tuple(previews)


__all__ = [
    "AdaptivePreviewHarness",
    "NodeLayoutSnapshot",
    "ViewportPreview",
    "ViewportProfile",
]
