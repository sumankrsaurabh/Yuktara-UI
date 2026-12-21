"""Overlay ownership, placement, input, and timed dismissal for the runtime."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import count

from layout import Alignment, Constraints, LayoutEngine, LayoutNode, Rect
from themes._generated_design_tokens import TOKEN_COLOR_LIGHT_SCRIM


@dataclass(frozen=True, slots=True)
class OverlayHandle:
    id: int


@dataclass(slots=True)
class OverlayEntry:
    handle: OverlayHandle
    kind: str
    node: LayoutNode
    root: LayoutNode
    anchor: LayoutNode | Rect | None = None
    position: tuple[float, float] | None = None
    placement: str = "bottom"
    modal: bool = False
    dismiss_on_outside: bool = True
    dismiss_on_escape: bool = True
    pointer_events: bool = True
    on_dismiss: object = None
    remaining_ms: float | None = None


class OverlayManager:
    PLACEMENTS = frozenset({"bottom", "top", "left", "right"})

    def __init__(self, *, on_change=None, scrim_color=0x99000000):
        self._ids = count(1)
        self._entries: list[OverlayEntry] = []
        self.on_change = on_change
        self.scrim_color = scrim_color
        self.width = self.height = 0.0
        self._layout_engine = None

    @property
    def entries(self):
        return tuple(self._entries)

    @property
    def roots(self):
        return tuple(entry.root for entry in self._entries)

    @property
    def top(self):
        return self._entries[-1] if self._entries else None

    @property
    def has_modal(self):
        return any(entry.modal for entry in self._entries)

    def _changed(self):
        if self.on_change:
            self.on_change()

    def refresh(self):
        """Schedule a frame after an overlay node is updated in place."""
        self._changed()

    @staticmethod
    def _build(content):
        if isinstance(content, LayoutNode):
            return content
        build = getattr(content, "build", None)
        result = build() if callable(build) else None
        if not isinstance(result, LayoutNode):
            raise TypeError("overlay content must be a LayoutNode or buildable component")
        return result

    def show(self, content, *, kind="popover", anchor=None, position=None,
             placement=None, modal=None, dismiss_on_outside=None,
             dismiss_on_escape=True, pointer_events=None, duration_ms=None,
             on_dismiss=None, scrim_color=None):
        if kind not in {"dialog", "popover", "tooltip", "context_menu", "toast", "custom"}:
            raise ValueError(f"unsupported overlay kind: {kind}")
        placement = placement or ("top" if kind == "tooltip" else "bottom")
        if placement not in self.PLACEMENTS:
            raise ValueError("invalid overlay placement")
        node = self._build(content)
        modal = kind == "dialog" if modal is None else bool(modal)
        dismiss_on_outside = (modal or kind in {"popover", "context_menu"}) if dismiss_on_outside is None else bool(dismiss_on_outside)
        pointer_events = kind not in {"tooltip", "toast"} if pointer_events is None else bool(pointer_events)
        resolved_scrim_color = self.scrim_color if scrim_color is None else scrim_color
        handle = OverlayHandle(next(self._ids))
        root = node
        if modal:
            if placement == "bottom" and anchor is None and position is None and kind != "dialog":
                pass
            if getattr(node, "accessibility_role", None) == "dialog" and placement == "bottom" and kind == "custom":
                root = LayoutNode.column(
                    LayoutNode.box(width=0, height=0, weight=1),
                    node,
                    width=self.width or None,
                    height=self.height or None,
                    cross_align=Alignment.CENTER,
                    background=resolved_scrim_color,
                    accessibility_role="dialog-overlay",
                )
            else:
                root = LayoutNode.stack(node, width=self.width or None, height=self.height or None,
                                        align=Alignment.CENTER, background=resolved_scrim_color,
                                        accessibility_role="dialog-overlay")
            if dismiss_on_outside:
                root.on_click = lambda event, h=handle, child=node: self._dismiss_scrim(h, child, event)
        self._entries.append(OverlayEntry(handle, kind, node, root, anchor, position,
                                          placement, modal, dismiss_on_outside,
                                          bool(dismiss_on_escape), pointer_events,
                                          on_dismiss, duration_ms))
        self._changed()
        return handle

    def _dismiss_scrim(self, handle, child, event):
        pointer = getattr(event, "pointer", None)
        x = getattr(pointer, "x", getattr(event, "x", None))
        y = getattr(pointer, "y", getattr(event, "y", None))
        if x is not None and y is not None:
            b = child.bounds
            if b.x <= x <= b.right and b.y <= y <= b.bottom:
                return
        self.dismiss(handle, reason="outside")

    def show_dialog(self, content, **kwargs):
        return self.show(content, kind="dialog", modal=True, **kwargs)

    def show_popover(self, content, *, anchor, placement="bottom", **kwargs):
        return self.show(content, kind="popover", anchor=anchor, placement=placement, **kwargs)

    def show_tooltip(self, content, *, anchor, placement="top", **kwargs):
        return self.show(content, kind="tooltip", anchor=anchor, placement=placement,
                         pointer_events=False, dismiss_on_outside=False,
                         dismiss_on_escape=False, **kwargs)

    def show_context_menu(self, content, *, position, **kwargs):
        return self.show(content, kind="context_menu", position=position, **kwargs)

    def show_toast(self, content, *, duration_ms=None, **kwargs):
        return self.show(content, kind="toast", duration_ms=duration_ms,
                         pointer_events=False, dismiss_on_outside=False,
                         dismiss_on_escape=False, **kwargs)

    def dismiss(self, handle=None, *, reason="programmatic"):
        if handle is None:
            if not self._entries:
                return False
            entry = self._entries[-1]
        else:
            entry = next((item for item in self._entries if item.handle == handle), None)
            if entry is None:
                return False
        self._entries.remove(entry)
        if callable(entry.on_dismiss):
            entry.on_dismiss(reason)
        self._changed()
        return True

    def dismiss_all(self, *, reason="programmatic"):
        for entry in tuple(reversed(self._entries)):
            self.dismiss(entry.handle, reason=reason)

    def handle_escape(self):
        top = self.top
        return bool(top and top.dismiss_on_escape and self.dismiss(top.handle, reason="escape"))

    def dismiss_outside(self, x, y):
        top = self.top
        if top and top.dismiss_on_outside:
            b = top.root.bounds
            if not (b.x <= x <= b.right and b.y <= y <= b.bottom):
                return self.dismiss(top.handle, reason="outside")
        return False

    def focus_roots(self, fallback):
        roots = [fallback]
        for entry in self._entries:
            if entry.modal:
                roots = [entry.root]
            elif entry.pointer_events and entry.kind in {"popover", "context_menu"}:
                roots.append(entry.root)
        return roots

    def hit_test(self, x, y, *, minimum_target=0):
        from layout.engine import hit_test
        for entry in reversed(self._entries):
            if not entry.pointer_events:
                continue
            target = hit_test(entry.root, x, y, minimum_target=minimum_target)
            if target is not None:
                return target, entry
        return None, None

    def reveal_menu_row(self, viewport, index):
        """Materialize the requested fixed-height row before assigning focus."""
        if self._layout_engine is None or viewport._lazy_collection is None:
            return None
        count, _, extent, spacing, axis, _ = viewport._lazy_collection
        if axis != "vertical" or not 0 <= index < count:
            return None
        top = index * (extent + spacing)
        bottom = top + extent
        offset = min(top, max(viewport.scroll_y, bottom - viewport.content_bounds.height))
        if offset != viewport.scroll_y:
            viewport.scroll_y = offset
            self._layout_engine.layout(viewport, viewport.bounds)
            self.refresh()
        return viewport._lazy_item_cache.get(index)

    def layout(self, engine: LayoutEngine, width: float, height: float):
        self._layout_engine = engine
        self.width, self.height = width, height
        for entry in self._entries:
            if entry.modal:
                entry.root.width, entry.root.height = width, height
                engine.layout(entry.root, Rect(0, 0, width, height))
                continue
            measured = engine.measure(entry.root, Constraints(max_width=width, max_height=height))
            mw, mh = min(width, measured.width), min(height, measured.height)
            if entry.position is not None:
                x, y = entry.position
            elif entry.anchor is not None:
                anchor = entry.anchor.bounds if isinstance(entry.anchor, LayoutNode) else entry.anchor
                gap = 6.0
                x = anchor.x
                if entry.placement == "bottom":
                    y = anchor.bottom + gap
                    if y + mh > height and anchor.y - mh - gap >= 0:
                        y = anchor.y - mh - gap
                elif entry.placement == "top":
                    y = max(0.0, anchor.y - mh - gap)
                elif entry.placement == "left":
                    x = max(0.0, anchor.x - mw - gap)
                    y = anchor.y
                else:
                    x = anchor.right + gap
                    y = anchor.y
            elif entry.kind == "toast":
                x = max(0.0, (width - mw) / 2.0)
                y = 20.0 if entry.placement == "top" else max(0.0, height - mh - 48.0)
            else:
                x, y = 0.0, 0.0
            x = min(max(0.0, x), max(0.0, width - mw))
            y = min(max(0.0, y), max(0.0, height - mh))
            engine.layout(entry.root, Rect(x, y, mw, mh))

    def advance_time(self, delta_ms):
        dismissed = False
        for entry in tuple(self._entries):
            if entry.remaining_ms is None:
                continue
            entry.remaining_ms -= delta_ms
            if entry.remaining_ms <= 0:
                dismissed = self.dismiss(entry.handle, reason="timeout") or dismissed
        return dismissed


__all__ = ["OverlayEntry", "OverlayHandle", "OverlayManager"]
