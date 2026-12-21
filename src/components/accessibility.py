"""Accessibility helpers and interactive-state observables."""
from __future__ import annotations

from dataclasses import dataclass

from ._catalog import CatalogComponent
from .display import _as_node


@dataclass
class InteractionSource:
    pressed: bool = False
    hovered: bool = False
    focused: bool = False
    dragged: bool = False


class Semantics(CatalogComponent):
    positional_fields = ("title", "child")

    def build(self):
        node = _as_node(getattr(self, "child", getattr(self, "content", getattr(self, "title", ""))))
        for name in ("role", "label", "hint", "value", "selected", "disabled", "hidden",
                     "checked", "required", "identifier", "actions", "live"):
            if name in vars(self):
                setattr(node, "accessibility_" + name, getattr(self, name))
        return node


class ContentDescription(Semantics):
    def build(self):
        node = super().build()
        node.accessibility_label = getattr(self, "description", getattr(self, "title", node.accessibility_label))
        return node


class AccessibilityHeading(ContentDescription):
    def build(self):
        node = super().build()
        node.accessibility_role = "heading"
        node.font_weight = "bold"
        return node


class LiveRegion(Semantics):
    def build(self):
        node = super().build()
        node.accessibility_live = getattr(self, "live", "polite")
        return node


class KeyboardActions(Semantics):
    def build(self):
        node = super().build()
        prior = node.on_key_down
        def handle(event):
            action = getattr(self, "bindings", {}).get(getattr(event.key, "keycode", event.key))
            if action:
                action(event)
                return True
            return prior(event) if prior else False
        node.on_key_down = handle
        return node


class FocusRequester(Semantics):
    def build(self):
        self.node = super().build()
        self.node.accessibility_actions = tuple(dict.fromkeys((*self.node.accessibility_actions, "focus")))
        return self.node

    def request_focus(self, dispatcher):
        if self.node.accessibility_disabled or self.node.accessibility_hidden:
            return False
        dispatcher._set_focus(self.node)
        return True


class FocusManager(FocusRequester):
    def move_focus(self, dispatcher, backwards=False):
        dispatcher._focus_next(backwards=backwards)

    def clear_focus(self, dispatcher):
        dispatcher._set_focus(None)


class _TreeStyle(Semantics):
    def build(self):
        root = super().build()
        pending = [root]
        while pending and getattr(self, "enabled", True):
            node = pending.pop()
            self.style(node)
            pending.extend(node.children)
        return root


class HighContrastMode(_TreeStyle):
    def style(self, node):
        if node.text is not None:
            node.text_color = self.theme.foreground
            node.background = self.theme.surface
        if node.border_width:
            node.border_color = self.theme.foreground


class TextScale(_TreeStyle):
    def style(self, node):
        from math import isfinite
        scale = getattr(self, "scale", 1.0)
        if not isfinite(scale) or scale <= 0:
            raise ValueError("Invalid scale")
        if node.text is not None:
            node.font_size *= scale


class RTLContainer(_TreeStyle):
    def style(self, node):
        if node.kind == "row":
            node.children.reverse()
        if node.text is not None and node.text_align == "start":
            node.text_align = "end"


class ReducedMotion(Semantics):
    def build(self):
        from compose.animations import AnimationClock, LocalAnimationClock
        from compose.composition_local import CompositionLocalProvider
        with CompositionLocalProvider({LocalAnimationClock: AnimationClock(reduced_motion=True)}):
            return super().build()


class TooltipProvider(Semantics):
    def build(self):
        from layout import LayoutNode
        from .overlays import Tooltip
        child = super().build()
        hint = getattr(self, "tooltip", getattr(self, "title", ""))
        child.accessibility_hint = hint
        tip = Tooltip(text=hint, theme=self.theme).build()
        root = LayoutNode.column(child)
        enter, leave = child.on_pointer_enter, child.on_pointer_leave
        def show(event=None):
            root.children[:] = [child, tip]
            if enter:
                enter(event)
        def hide(event=None):
            root.children[:] = [child]
            if leave:
                leave(event)
        child.on_pointer_enter, child.on_pointer_leave = show, hide
        return root


class ErrorBoundary(Semantics):
    def build(self):
        try:
            return super().build()
        except Exception as exc:
            if getattr(self, "on_error", None):
                self.on_error(exc)
            fallback = getattr(self, "fallback", "Unable to display content")
            return _as_node(fallback(exc) if callable(fallback) else fallback)

__all__ = ["AccessibilityHeading", "ContentDescription", "ErrorBoundary", "FocusManager", "FocusRequester", "HighContrastMode", "InteractionSource", "KeyboardActions", "LiveRegion", "RTLContainer", "ReducedMotion", "Semantics", "TextScale", "TooltipProvider"]
