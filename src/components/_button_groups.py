"""Compound actions composed from the shared button functions."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

from core.design_rules import inner_radius
from layout import Insets, LayoutNode
from ._base import (
    WidgetComponent, _animate_node_bg, _blend_colors, _relative_luminance, _row, _state_colors,
)
from ._lucide import lucide_icon_node
from .button import Button, IconButton, IconButtonColors


@dataclass
class SplitButton(WidgetComponent):
    on_click: Callable[[], None]
    label: str
    on_menu_click: Callable[[], None] | None = None
    menu_label: str = "More actions"
    menu_items: Sequence[tuple[str, Callable[[], None] | None]] = ()
    enabled: bool = True

    def build(self):
        t = self.theme
        if any(
            not isinstance(item, tuple)
            or len(item) != 2
            or not isinstance(item[0], str)
            or not item[0].strip()
            or (item[1] is not None and not callable(item[1]))
            for item in self.menu_items
        ):
            raise ValueError("menu_items must contain (label, callback) pairs")
        self._overlays = None
        self._menu_handle = None
        self._menu_animation_handle = None
        self._menu_animation_clock = None
        self._menu_entry = None
        self._menu_node = None
        self._menu_expanded = False
        self._menu_hovered = False
        primary = Button(self.on_click, self.label, enabled=self.enabled, theme=t)
        menu = IconButton(
            self._open_menu, "chevron-down", content_description=self.menu_label,
            colors=IconButtonColors(t.primary, t.on_primary), enabled=self.enabled, theme=t,
        )
        from compose.composition_local import LocalOverlayManager
        self._overlays = LocalOverlayManager.current
        visual_height = 40
        segment_height = max(
            float(visual_height),
            float(t.minimum_touch_target),
            float(primary.min_height or 0),
        )
        menu.height = segment_height
        menu.min_height = segment_height
        menu.min_width = segment_height
        menu.width = segment_height
        menu.fit_background_to_content = True
        menu.background_min_height = visual_height
        primary.height = visual_height
        primary.min_height = segment_height
        primary_background = primary.background
        outer_radius = visual_height / 2
        primary.fit_background_to_content = True
        primary.background_min_height = visual_height
        menu.background = primary_background
        menu.border_color = primary.border_color
        menu.border_width = primary.border_width
        self._menu_base_background = menu.background
        self._menu_base_border = menu.border_color
        self._menu_base_border_width = menu.border_width
        menu.shadow_elevation = 0
        primary.shadow_elevation = 0
        primary.radius = outer_radius
        primary.corner_radii = (outer_radius, 0.0, 0.0, outer_radius)
        menu.radius = outer_radius
        menu.corner_radii = (0.0, outer_radius, outer_radius, 0.0)
        if self.enabled:
            on_enter = menu.on_pointer_enter
            on_leave = menu.on_pointer_leave

            def _menu_enter(event=None):
                self._menu_hovered = True
                if callable(on_enter):
                    on_enter(event)
                self._apply_menu_surface()

            def _menu_leave(event=None):
                self._menu_hovered = False
                if callable(on_leave):
                    on_leave(event)
                self._apply_menu_surface()

            menu.on_pointer_enter = _menu_enter
            menu.on_pointer_leave = _menu_leave
        root = _row(primary, menu, spacing=4, radius=0,
                    key=self.key,
                    accessibility_role="group", accessibility_label=self.label)
        root.min_height = segment_height
        menu.accessibility_expanded = False
        self._menu_trigger = menu
        self._built_root = root
        return root

    def _close_menu(self, reason="selected"):
        if self._menu_handle is None:
            return
        self._set_menu_expanded(False)
        self._animate_menu_transition(False, reason=reason)

    def _set_menu_expanded(self, expanded):
        self._menu_expanded = expanded
        trigger = getattr(self, "_menu_trigger", None)
        if trigger is not None:
            trigger.accessibility_expanded = expanded
            trigger.paint_callback = lucide_icon_node(
                "chevron-up" if expanded else "chevron-down", 24, self.theme.on_primary,
            ).paint_callback
        self._apply_menu_surface()

    def _apply_menu_surface(self):
        menu_node = getattr(self, "_menu_trigger", None)
        if menu_node is None or not self.enabled:
            return
        if self._menu_expanded:
            if self._menu_base_background is None:
                resting_background = self.theme.primary_soft
            else:
                layer = (
                    self.theme.on_primary
                    if _relative_luminance(self._menu_base_background) < 0.60
                    else self.theme.primary
                )
                resting_background = _blend_colors(
                    self._menu_base_background, layer, 0.14
                )
            menu_node.border_color = (
                self._menu_base_border
                if self._menu_base_border is not None
                else self.theme.primary
            )
            menu_node.border_width = max(1.0, self._menu_base_border_width)
        else:
            resting_background = self._menu_base_background
            menu_node.border_color = self._menu_base_border
            menu_node.border_width = self._menu_base_border_width
        target_background = resting_background
        if self._menu_hovered:
            target_background = _state_colors(
                resting_background,
                self.theme,
                tint=self.theme.on_primary,
            )[0]
        _animate_node_bg(menu_node, target_background, 0.14)

    def _animate_menu_transition(self, opening, *, reason="toggle"):
        from compose.animations import LocalAnimationClock

        overlays = self._overlays
        handle = self._menu_handle
        entry = self._menu_entry
        menu = self._menu_node
        if overlays is None or handle is None or entry is None or menu is None:
            return
        clock = self._menu_animation_clock or LocalAnimationClock.current
        previous = self._menu_animation_handle
        if previous is not None:
            clock.cancel(previous)
            self._menu_animation_handle = None
            self._menu_animation_clock = None

        start_opacity = menu.opacity
        start_position = entry.position or self._menu_target_position
        target_opacity = 1.0 if opening else 0.0
        target_y = (
            self._menu_target_position[1]
            if opening
            else self._menu_target_position[1] + 6.0
        )

        def finish():
            menu.opacity = target_opacity
            entry.position = (self._menu_target_position[0], target_y)
            self._menu_animation_handle = None
            self._menu_animation_clock = None
            if not opening and self._menu_handle == handle:
                overlays.dismiss(handle, reason=reason)

        if clock.reduced_motion:
            finish()
            return

        elapsed = [0.0]
        duration = 0.18

        def step(delta):
            elapsed[0] = min(duration, elapsed[0] + max(0.0, float(delta)))
            progress = elapsed[0] / duration
            eased = 1.0 - (1.0 - progress) ** 3
            menu.opacity = start_opacity + (target_opacity - start_opacity) * eased
            entry.position = (
                self._menu_target_position[0],
                start_position[1] + (target_y - start_position[1]) * eased,
            )
            return progress < 1.0

        self._menu_animation_clock = clock
        self._menu_animation_handle = clock.register(step, on_finish=finish)

    def _on_menu_dismiss(self, _reason=None):
        animation = self._menu_animation_handle
        clock = self._menu_animation_clock
        if animation is not None and clock is not None:
            clock.cancel(animation)
        self._menu_animation_handle = None
        self._menu_animation_clock = None
        self._menu_handle = None
        self._menu_entry = None
        self._menu_node = None
        self._set_menu_expanded(False)

    def _open_menu(self):
        if not self.enabled:
            return
        if not self.menu_items:
            if self.on_menu_click is not None:
                self.on_menu_click()
            return
        if self._menu_handle is not None:
            if self._menu_expanded:
                self._close_menu("toggle")
            else:
                self._set_menu_expanded(True)
                self._animate_menu_transition(True)
            return
        from compose.composition_local import LocalOverlayManager
        from .dropdown import MenuItem

        overlays = LocalOverlayManager.current or self._overlays
        trigger = getattr(self, "_menu_trigger", None)
        if overlays is None or trigger is None:
            if self.on_menu_click is not None:
                self.on_menu_click()
            return

        padding = self.theme.space_1 + 2
        menu_radius = self.theme.radius_large
        item_radius = inner_radius(menu_radius, padding, minimum=self.theme.radius_small)
        items = []
        for label, callback in self.menu_items:
            def activate(menu_event=None, action=callback):
                self._close_menu()
                if action is not None:
                    action()

            items.append(
                MenuItem(
                    label=label,
                    on_click=activate,
                    radius=item_radius,
                    theme=self.theme,
                ).build()
            )
        menu_width = max(180.0, max(len(label) for label, _ in self.menu_items) * self.theme.type_body_medium * 0.62 + 48)
        menu = LayoutNode.column(
            *items,
            spacing=2,
            width=menu_width,
            padding=Insets.all(padding),
            background=self.theme.glass_surface,
            border_color=self.theme.glass_border,
            border_width=1,
            radius=menu_radius,
            accessibility_role="menu",
            accessibility_label=f"{self.label} options",
        )
        menu.backdrop_blur = 20.0
        menu.backdrop_refraction = True
        menu.shadow_elevation = 3
        self._menu_node = menu
        self._set_menu_expanded(True)
        x, y = (
            max(0.0, trigger.bounds.right - menu_width),
            trigger.bounds.bottom + 6.0,
        )
        self._menu_target_position = (x, y)
        from compose.animations import LocalAnimationClock
        clock = LocalAnimationClock.current
        menu.opacity = 1.0 if clock.reduced_motion else 0.0
        position = (
            x,
            y if clock.reduced_motion else y - 8.0,
        )
        self._menu_handle = overlays.show_popover(
            menu,
            anchor=trigger,
            placement="bottom",
            position=position,
            on_dismiss=self._on_menu_dismiss,
        )
        self._menu_entry = next(
            entry for entry in overlays.entries if entry.handle == self._menu_handle
        )
        if not clock.reduced_motion:
            self._animate_menu_transition(True)
        if self.on_menu_click is not None:
            self.on_menu_click()


@dataclass
class ButtonGroup(WidgetComponent):
    buttons: tuple[LayoutNode, ...] = ()
    connected: bool = False

    def build(self):
        t = self.theme
        nodes = list(self.buttons)
        if not self.connected:
            return (_row(*nodes, spacing=t.space_2, key=self.key,
                        accessibility_role="group", accessibility_label="Actions"))
        outer_r = t.radius_large
        pad = 2.0
        inner_r = inner_radius(outer_r, pad, minimum=t.radius_small)
        grouped = []
        for idx, item in enumerate(nodes):
            item.shadow_elevation = 0
            item.radius = inner_r
            if idx > 0:
                grouped.append(LayoutNode.box(width=1, height=22, background=t.outline_variant))
            grouped.append(item)
        root = _row(*grouped, spacing=0, padding=Insets.all(pad),
                    background=t.surface_container_low,
                    border_color=t.outline_variant, border_width=1,
                    radius=outer_r, key=self.key,
                    accessibility_role="group", accessibility_label="Actions")
        return root
