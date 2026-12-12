"""Pointer and keyboard dispatch for backend-neutral Yuktara UI trees."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from layout.engine import hit_test
from layout.node import LayoutNode
from themes import _generated_design_tokens as tokens
from .events import EventType, InputEvent

SDLK_TAB = 9
SDLK_RETURN = 13
SDLK_ESCAPE = 27
SDLK_SPACE = 32
SDLK_LEFT = (1 << 30) | 80
SDLK_RIGHT = (1 << 30) | 79
SDLK_DOWN = (1 << 30) | 81
SDLK_UP = (1 << 30) | 82
KMOD_SHIFT = 0x0003
_TOUCH_DRAG_SLOP = 6.0


@dataclass(frozen=True, slots=True)
class DispatchResult:
    target: LayoutNode | None = None
    previous_hover: LayoutNode | None = None
    current_hover: LayoutNode | None = None
    handled: bool = False


class InputDispatcher:
    """Route normalized pointer, keyboard and committed-text events.

    Pointer-down captures the target until pointer-up, enabling controls such
    as sliders to keep receiving drag motion even when the pointer leaves their
    bounds. Keyboard focus is retained on the deepest focusable node.
    """

    FOCUS_ROLES = frozenset({
        "button", "checkbox", "switch", "radio", "slider", "textbox",
        "combobox", "tab", "radio-group", "radiogroup", "segment",
        "navigationitem",
    })

    def __init__(
        self,
        root: LayoutNode,
        overlays=None,
        *,
        on_touch_scroll_end: Callable[[list[LayoutNode], float, float], None] | None = None,
    ):
        self.root = root
        self.overlays = overlays
        if on_touch_scroll_end is not None and not callable(on_touch_scroll_end):
            raise TypeError("on_touch_scroll_end must be callable or None")
        self.on_touch_scroll_end = on_touch_scroll_end
        self._pressed: dict[tuple[str, int], LayoutNode] = {}
        self._hover: dict[tuple[str, int], LayoutNode] = {}
        self._touch_scroll: dict[tuple[str, int], list[LayoutNode]] = {}
        self._touch_origins: dict[tuple[str, int], tuple[float, float]] = {}
        self._touch_positions: dict[tuple[str, int], tuple[float, float]] = {}
        self._touch_timestamps: dict[tuple[str, int], int] = {}
        self._touch_velocity: dict[tuple[str, int], tuple[float, float]] = {}
        self._touch_dragged: set[tuple[str, int]] = set()
        self.focused: LayoutNode | None = None
        self._keyboard_modality = False
        self._had_modal = bool(overlays.has_modal) if overlays is not None else False
        self._modal_restore_focus: LayoutNode | None = None
        self._focus_history: list[LayoutNode] = []

    @property
    def has_capture(self) -> bool:
        return bool(self._pressed)

    def update_root(self, root: LayoutNode) -> None:
        """Adopt a reconciled root while preserving only live interaction state."""
        if not isinstance(root, LayoutNode):
            raise TypeError("dispatcher root must be a LayoutNode")
        previous_nodes = [
            node for tree in self._roots() for node in self._walk(tree)
        ]
        previous_sliders = [
            node for node in previous_nodes
            if (node.accessibility_role or "").lower() == "slider"
        ]
        self.root = root
        roots = self._roots()
        nodes = [node for tree in roots for node in self._walk(tree)]
        live = {id(node) for node in nodes}
        sliders = [
            node for node in nodes
            if (node.accessibility_role or "").lower() == "slider"
        ]
        for key, node in tuple(self._pressed.items()):
            if id(node) in live:
                continue
            if (node.accessibility_role or "").lower() == "slider":
                candidates = [
                    candidate for candidate in sliders
                    if candidate.key == node.key
                    and candidate.accessibility_label == node.accessibility_label
                    and candidate.accessibility_range_min == node.accessibility_range_min
                    and candidate.accessibility_range_max == node.accessibility_range_max
                ]
                if len(candidates) > 1 and node in previous_sliders:
                    old_index = next(
                        index for index, previous in enumerate(previous_sliders)
                        if previous is node
                    )
                    if old_index < len(sliders) and sliders[old_index] in candidates:
                        candidates = [sliders[old_index]]
                if len(candidates) == 1:
                    replacement = candidates[0]
                    replacement._slider_interaction_state = node._slider_interaction_state
                    self._pressed[key] = replacement
                    continue
            self._pressed.pop(key, None)
            self._clear_touch_state(key)
        for key, node in tuple(self._hover.items()):
            if id(node) not in live:
                self._hover.pop(key, None)
                self._clear_touch_state(key)
        for key, chain in tuple(self._touch_scroll.items()):
            if any(id(node) not in live for node in chain):
                self._clear_touch_state(key)
        # Do not retain detached nodes through the back-navigation history.
        self._focus_history = [node for node in self._focus_history if id(node) in live]
        if self._modal_restore_focus is not None and id(self._modal_restore_focus) not in live:
            self._modal_restore_focus = None
        self._normalize_focus()

    def _clear_touch_state(self, key: tuple[str, int]) -> None:
        self._touch_scroll.pop(key, None)
        self._touch_origins.pop(key, None)
        self._touch_positions.pop(key, None)
        self._touch_timestamps.pop(key, None)
        self._touch_velocity.pop(key, None)
        self._touch_dragged.discard(key)

    @staticmethod
    def _key(event):
        p = event.pointer
        return (p.source, p.pointer_id)

    @staticmethod
    def _invoke(node, name, event):
        if node is None or getattr(node, "accessibility_disabled", False):
            return False
        callback = getattr(node, name, None)
        if callback is not None:
            result = callback(event)
            return True if result is None else bool(result)
        return False

    def _resolve_interactive_target(self, target):
        """Walk up from a decorative child hit to the nearest interactive ancestor."""
        if target is None:
            return None
        pointer_attrs = (
            "on_click", "on_pointer_down", "on_pointer_up",
            "on_pointer_enter", "on_pointer_leave", "on_pointer_move",
            "on_key_down", "on_text_input",
        )
        parent = {}
        stack = list(self._roots())
        if self.overlays is not None:
            for entry in self.overlays.entries:
                if entry.root not in stack:
                    stack.append(entry.root)
        while stack:
            current = stack.pop()
            for child in current.children:
                parent[id(child)] = current
                stack.append(child)
        current = target
        while current is not None:
            if any(callable(getattr(current, attr, None)) for attr in pointer_attrs):
                return current
            current = parent.get(id(current))
        return target

    @staticmethod
    def _walk(root):
        stack = [root]
        while stack:
            node = stack.pop()
            yield node
            stack.extend(reversed(node.children))

    def _roots(self):
        if self.overlays is not None:
            return self.overlays.focus_roots(self.root)
        return [self.root]

    def _focusables(self):
        result = []
        for root in self._roots():
            for node in self._walk(root):
                if (
                    node.accessibility_hidden
                    or node.accessibility_disabled
                    or getattr(node, "_card_action_parent", None) is not None
                ):
                    continue
                role = (node.accessibility_role or "").lower()
                if role == "radio" and getattr(node, "_radio_group_roving", False):
                    continue
                if (node.on_key_down is not None or node.on_text_input is not None
                        or (node.on_click is not None and role != "dialog-overlay")
                        or role in self.FOCUS_ROLES):
                    result.append(node)
        return result

    def _set_focus(self, node, *, remember=True):
        if node is self.focused:
            if node is not None:
                node.focus_visible = self._keyboard_modality
            return
        previous = self.focused
        if remember and previous is not None and node is not None:
            self._focus_history.append(previous)
            self._focus_history = self._focus_history[-64:]
        self.focused = node
        if previous is not None:
            previous.accessibility_focused = False
            previous.focus_visible = False
            cb = getattr(previous, "on_blur", None)
            if cb is not None:
                cb(None)
        if node is not None:
            node.accessibility_focused = True
            node.focus_visible = self._keyboard_modality
            self._invoke(node, "on_focus", None)

    def _focus_from_target(self, target):
        if target is None:
            self._set_focus(None)
            return
        focusables = self._focusables()
        parent = {}
        stack = list(self._roots())
        if self.overlays is not None:
            for entry in self.overlays.entries:
                if entry.root not in stack:
                    stack.append(entry.root)
        while stack:
            current = stack.pop()
            for child in current.children:
                parent[id(child)] = current
                stack.append(child)
        focusable_ids = {id(item) for item in focusables}
        current = target
        while current is not None:
            if id(current) in focusable_ids:
                self._set_focus(current)
                return
            current = parent.get(id(current))
        self._set_focus(None)

    def _normalize_focus(self):
        has_modal = bool(self.overlays is not None and self.overlays.has_modal)
        if has_modal and not self._had_modal:
            self._modal_restore_focus = self.focused
        restore = None
        if not has_modal and self._had_modal:
            restore = self._modal_restore_focus
            self._modal_restore_focus = None
        self._had_modal = has_modal
        focusables = self._focusables()
        if restore is not None and any(item is restore for item in focusables):
            self._set_focus(restore, remember=False)
            return
        if self.focused is not None and not any(item is self.focused for item in focusables):
            candidate = next((item for item in reversed(self._focus_history)
                              if any(item is valid for valid in focusables)), None)
            if candidate is not None:
                self._focus_history = [item for item in self._focus_history if item is not candidate]
            self._set_focus(candidate or (focusables[0] if focusables else None), remember=False)

    def _focus_first_in_root(self, root):
        focusables = []
        for node in self._walk(root):
            if (
                node.accessibility_hidden
                or node.accessibility_disabled
                or getattr(node, "_card_action_parent", None) is not None
            ):
                continue
            role = (node.accessibility_role or "").lower()
            if role == "radio" and getattr(node, "_radio_group_roving", False):
                continue
            if (node.on_key_down is not None or node.on_text_input is not None
                    or (node.on_click is not None and role != "dialog-overlay")
                    or role in self.FOCUS_ROLES):
                focusables.append(node)
        if focusables:
            self._set_focus(focusables[0])
            return True
        return False

    def _focus_adjacent_menu_item(self, direction):
        if self.focused is None:
            return False
        menu_root = None
        stack = list(self._roots())
        while stack:
            current = stack.pop()
            if (current.accessibility_role or "").lower() == "menu":
                descendants = {id(item) for item in self._walk(current)}
                if id(self.focused) in descendants:
                    menu_root = current
                    break
            for child in current.children:
                stack.append(child)
        if menu_root is None:
            return False
        items = [node for node in self._walk(menu_root)
                 if (node.accessibility_role or "").lower() == "menuitem"
                 and not node.accessibility_disabled and node.on_click is not None]
        if not items:
            return False
        index = next((i for i, node in enumerate(items) if node is self.focused), None)
        if index is None:
            index = 0 if direction > 0 else len(items) - 1
        else:
            index = (index + direction) % len(items)
        self._set_focus(items[index])
        return True

    def _focus_next(self, backwards=False):
        focusables = self._focusables()
        if not focusables:
            self._set_focus(None)
            return False
        index = next((i for i, item in enumerate(focusables) if item is self.focused), None)
        if index is None:
            index = 0 if backwards else -1
        next_index = (index - 1 if backwards else index + 1) % len(focusables)
        self._set_focus(focusables[next_index])
        return True

    def _scroll_ancestors(self, target):
        """Return scroll containers from the deepest target outward."""
        if target is None:
            return []
        chain = []

        def walk(node):
            if node is target:
                if node.kind == "scroll":
                    chain.append(node)
                return True
            for child in node.children:
                if walk(child):
                    if node.kind == "scroll":
                        chain.append(node)
                    return True
            return False

        for root in self._roots():
            if walk(root):
                break
        return chain

    @staticmethod
    def _scroll_by(node, dx, dy):
        if node is None:
            return False
        old = (node.scroll_x, node.scroll_y)
        node.scroll_x = min(node.max_scroll_x, max(0.0, node.scroll_x + dx))
        node.scroll_y = min(node.max_scroll_y, max(0.0, node.scroll_y + dy))
        return old != (node.scroll_x, node.scroll_y)

    def _scroll_chain_by(self, chain, dx, dy):
        """Apply a drag delta to nested scroll views, passing on unconsumed motion."""
        changed = False
        for scroll in chain:
            old_x, old_y = scroll.scroll_x, scroll.scroll_y
            self._scroll_by(scroll, dx, dy)
            dx -= scroll.scroll_x - old_x
            dy -= scroll.scroll_y - old_y
            changed = changed or scroll.scroll_x != old_x or scroll.scroll_y != old_y
            if dx == 0 and dy == 0:
                break
        return changed

    def _update_hover(self, key, target, event):
        previous = self._hover.get(key)
        if target is not previous:
            if previous is not None:
                cb = getattr(previous, "on_pointer_leave", None)
                if cb is not None:
                    cb(event)
            if target is not None and not getattr(target, "accessibility_disabled", False):
                self._invoke(target, "on_pointer_enter", event)
                self._hover[key] = target
            else:
                self._hover.pop(key, None)
        return previous, self._hover.get(key)

    def dispatch(self, event: InputEvent) -> DispatchResult:
        if event.type == EventType.KEY_DOWN and event.key is not None:
            self._keyboard_modality = True
            if self.focused is not None:
                self.focused.focus_visible = True
            self._normalize_focus()
            key = event.key
            if key.keycode == SDLK_ESCAPE and self.overlays is not None:
                if self.overlays.handle_escape():
                    self._normalize_focus()
                    return DispatchResult(target=self.focused, handled=True)
            if key.keycode == SDLK_TAB:
                return DispatchResult(target=self.focused,
                                      handled=self._focus_next(bool(key.modifiers & KMOD_SHIFT)))
            if key.keycode in (SDLK_UP, SDLK_DOWN):
                direction = -1 if key.keycode == SDLK_UP else 1
                if self._focus_adjacent_menu_item(direction):
                    return DispatchResult(target=self.focused, handled=True)
            if self.focused is not None:
                handled = self._invoke(self.focused, "on_key_down", event)
                if not handled and key.keycode in (SDLK_RETURN, SDLK_SPACE):
                    self._invoke(self.focused, "on_pointer_down", event)
                    handled = self._invoke(self.focused, "on_click", event)
                    self._invoke(self.focused, "on_pointer_up", event)
                return DispatchResult(target=self.focused, handled=handled)
            return DispatchResult()

        if event.type in (EventType.TEXT_INPUT, EventType.TEXT_EDITING):
            self._normalize_focus()
            callback = "on_text_input" if event.type == EventType.TEXT_INPUT else "on_text_editing"
            handled = self._invoke(self.focused, callback, event)
            return DispatchResult(target=self.focused, handled=handled)

        if event.pointer is None:
            return DispatchResult()

        p = event.pointer
        if event.type == EventType.POINTER_DOWN:
            self._keyboard_modality = False
        key = self._key(event)
        target = None
        minimum_target = (
            tokens.TOKEN_CONTROL_TARGET_TOUCH if p.source == "touch" else 0.0
        )
        if self.overlays is not None:
            target, _ = self.overlays.hit_test(
                p.x, p.y, minimum_target=minimum_target
            )
        if target is None:
            if event.type == EventType.POINTER_DOWN and self.overlays is not None:
                if self.overlays.dismiss_outside(p.x, p.y):
                    target, _ = self.overlays.hit_test(p.x, p.y)
            if target is None:
                target = hit_test(
                    self.root, p.x, p.y, minimum_target=minimum_target
                )
        if event.type in (
            EventType.POINTER_MOTION,
            EventType.POINTER_DOWN,
            EventType.POINTER_UP,
        ):
            target = self._resolve_interactive_target(target)
        previous = self._hover.get(key)

        if event.type == EventType.POINTER_MOTION:
            # During a drag, continue delivering motion to the captured node.
            captured = self._pressed.get(key)
            dispatch_target = captured or target
            if (
                p.source == "touch"
                and key in self._touch_scroll
                and not getattr(captured, "blocks_touch_scroll", False)
            ):
                origin = self._touch_origins.get(key, (p.x, p.y))
                if (abs(p.x - origin[0]) > _TOUCH_DRAG_SLOP
                        or abs(p.y - origin[1]) > _TOUCH_DRAG_SLOP):
                    self._touch_dragged.add(key)
                if key in self._touch_dragged:
                    previous_pos = self._touch_positions.get(key, (p.x, p.y))
                    dx = previous_pos[0] - p.x
                    dy = previous_pos[1] - p.y
                    self._scroll_chain_by(self._touch_scroll[key], dx, dy)
                    previous_time = self._touch_timestamps.get(key, 0)
                    elapsed_ns = event.timestamp_ns - previous_time
                    if elapsed_ns > 0:
                        seconds = elapsed_ns / 1_000_000_000
                        old_vx, old_vy = self._touch_velocity.get(key, (0.0, 0.0))
                        blend = min(1.0, seconds * 18.0)
                        self._touch_velocity[key] = (
                            old_vx + ((dx / seconds) - old_vx) * blend,
                            old_vy + ((dy / seconds) - old_vy) * blend,
                        )
                self._touch_positions[key] = (p.x, p.y)
                self._touch_timestamps[key] = event.timestamp_ns
            current_hover = previous
            if captured is None:
                # A finger can activate and press a control, but it does not
                # have a persistent hover state. Keeping one after touch-up
                # leaves hover styling stuck until another pointer event.
                hover_target = None if p.source == "touch" else target
                previous, current_hover = self._update_hover(
                    key, hover_target, event
                )
            handled = self._invoke(dispatch_target, "on_pointer_move", event) if dispatch_target else False
            return DispatchResult(dispatch_target, previous, current_hover, handled or target is not None)

        if event.type == EventType.POINTER_DOWN:
            if target is not None and not getattr(target, "accessibility_disabled", False):
                self._pressed[key] = target
            self._focus_from_target(target)
            if p.source == "touch":
                scroll_chain = self._scroll_ancestors(target)
                if scroll_chain:
                    self._touch_scroll[key] = scroll_chain
                    self._touch_origins[key] = (p.x, p.y)
                    self._touch_positions[key] = (p.x, p.y)
                    self._touch_timestamps[key] = event.timestamp_ns
            handled = self._invoke(target, "on_pointer_down", event) if target else False
            return DispatchResult(target, previous, previous, handled or target is not None)

        if event.type == EventType.POINTER_UP:
            pressed = self._pressed.pop(key, None)
            was_touch_drag = key in self._touch_dragged
            scroll_chain = self._touch_scroll.get(key)
            velocity = self._touch_velocity.get(key, (0.0, 0.0))
            self._clear_touch_state(key)
            if (
                was_touch_drag
                and scroll_chain
                and self.on_touch_scroll_end is not None
            ):
                self.on_touch_scroll_end(scroll_chain, *velocity)
            handled = False
            if pressed is not None:
                cb = getattr(pressed, "on_pointer_up", None)
                if cb is not None:
                    cb(event)
                    handled = True
            if target is not None and target is not pressed:
                handled = self._invoke(target, "on_pointer_up", event) or handled
            if target is not None and target is pressed and not was_touch_drag:
                handled = self._invoke(target, "on_click", event) or handled
            hover_target = None if p.source == "touch" else target
            prev_hover, curr_hover = self._update_hover(
                key, hover_target, event
            )
            return DispatchResult(target or pressed, prev_hover, curr_hover, handled or target is not None)

        if event.type == EventType.POINTER_CANCEL:
            pressed = self._pressed.pop(key, None)
            self._clear_touch_state(key)
            handled = False
            if pressed is not None:
                handled = self._invoke(pressed, "on_pointer_up", event)
            previous, current = self._update_hover(key, None, event)
            return DispatchResult(pressed, previous, current, handled or pressed is not None)

        if event.type == EventType.POINTER_WHEEL:
            remaining_x = -p.wheel_x * 40.0
            remaining_y = -p.wheel_y * 40.0
            changed = False
            for scroll in self._scroll_ancestors(target):
                old_x, old_y = scroll.scroll_x, scroll.scroll_y
                self._scroll_by(scroll, remaining_x, remaining_y)
                consumed_x = scroll.scroll_x - old_x
                consumed_y = scroll.scroll_y - old_y
                remaining_x -= consumed_x
                remaining_y -= consumed_y
                changed = changed or consumed_x != 0 or consumed_y != 0
                if remaining_x == 0 and remaining_y == 0:
                    break
            handled = self._invoke(target, "on_wheel", event) if target else False
            return DispatchResult(target, previous, previous, handled or changed)

        return DispatchResult(target, previous, previous, False)

    def reset(self):
        for node in tuple(self._pressed.values()):
            cb = getattr(node, "on_pointer_up", None)
            if cb is not None:
                cb(None)
        for node in tuple(self._hover.values()):
            cb = getattr(node, "on_pointer_leave", None)
            if cb is not None:
                cb(None)
        self._pressed.clear()
        self._hover.clear()
        self._touch_scroll.clear()
        self._touch_origins.clear()
        self._touch_positions.clear()
        self._touch_dragged.clear()
        self._focus_history.clear()
        self._modal_restore_focus = None
        self._had_modal = bool(self.overlays.has_modal) if self.overlays is not None else False
        self._set_focus(None, remember=False)
