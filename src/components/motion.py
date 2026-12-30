"""Motion components that expose stable, theme-aware transition surfaces."""
from __future__ import annotations

from . import button as _buttons
from ._component_base import LayoutDimension
from dataclasses import dataclass

from layout import LayoutNode
from ._base import WidgetComponent, _lerp_color
from ._catalog import CatalogComponent
from .display import _as_node


@dataclass
class Shimmer(WidgetComponent):
    width = LayoutDimension(200)
    height = LayoutDimension(20)
    radius: float | None = None
    title: str | None = None

    def build(self):
        t = self.theme
        base = t.surface_container_high
        highlight = t.surface
        node = LayoutNode.box(
            width=self.width,
            height=self.height,
            background=base,
            radius=t.radius_small if self.radius is None else self.radius,
            key=self.key,
            accessibility_hidden=True,
        )
        phase = [0.0]
        try:
            import weakref
            from compose.animations import LocalAnimationClock
            clock = LocalAnimationClock.current
            if not clock.reduced_motion:
                node_ref = weakref.ref(node)

                def _tick(dt):
                    if node_ref() is None:
                        return False
                    phase[0] = (phase[0] + dt * 0.8) % 1.0
                    return True

                clock.register(_tick)
        except Exception:
            pass

        def _paint(r, target):
            draw_lg = getattr(r, "draw_linear_gradient_rect", None)
            if not callable(draw_lg):
                return
            b = target.bounds
            p = phase[0]
            c_mid = _lerp_color(base, highlight, 0.75)
            colors = (base, c_mid, base) if p < 0.5 else (c_mid, base, c_mid)
            draw_lg(b.x, b.y, b.width, b.height, colors, radius=target.radius)

        node.paint_callback = _paint
        return node


class _Transition(CatalogComponent):
    duration = 0.25

    def build(self):
        from compose.animations import LocalAnimationClock
        from math import isfinite
        if not isfinite(self.duration) or self.duration < 0:
            raise ValueError("Duration must be finite and nonnegative")
        child = _as_node(getattr(self, "child", getattr(self, "content", getattr(self, "title", ""))))
        node = LayoutNode.column(child, key=self.key)
        clock = LocalAnimationClock.current
        if hasattr(self, "_clock"):
            self._clock.cancel(self._handle)
        self._clock = clock
        elapsed = 0.0
        def apply(p):
            self.frame(node, p)
            if getattr(self, "on_frame", None):
                self.on_frame(p)
        def tick(dt):
            nonlocal elapsed
            elapsed += dt
            if elapsed >= self.duration:
                return False
            apply(elapsed/self.duration)
            return True
        def finish():
            apply(1.0)
            if getattr(self, "on_finish", None):
                self.on_finish()
        self._handle = None
        if self.duration and not clock.reduced_motion:
            apply(0.0)
            self._handle = clock.register(tick, on_finish=finish)
        else:
            finish()
        return node

    def cancel(self):
        if hasattr(self, "_clock"):
            self._clock.cancel(self._handle)


class FadeTransition(_Transition):
    def frame(self, node, p):
        node.opacity = p if getattr(self, "visible", True) else 1-p


class AnimatedVisibility(FadeTransition):
    def frame(self, node, p):
        super().frame(node, p)
        if p == 1 and not node.opacity:
            node.children.clear()
            node.accessibility_hidden = True


class Crossfade(_Transition):
    def frame(self, node, p):
        if p == 0 and hasattr(self, "previous"):
            node.kind = "stack"
            node.children.insert(0, _as_node(self.previous))
        node.children[-1].opacity = p
        if len(node.children) == 2:
            node.children[0].opacity = 1-p
            if p == 1:
                node.children.pop(0)


class AnimatedContent(Crossfade):
    def build(self):
        if hasattr(self, "builder"):
            self.content = self.builder(self.value)
        if hasattr(self, "_last"):
            self.previous = self._last
        self._last = getattr(self, "content", getattr(self, "child", ""))
        return super().build()


class AnimatedContainer(_Transition):
    def frame(self, node, p):
        for name in ("width", "height", "radius", "opacity"):
            if hasattr(self, name):
                start = getattr(self, "start_"+name, 0)
                setattr(node, name, start+(getattr(self, name)-start)*p)
        if hasattr(self, "background"):
            node.background = _lerp_color(getattr(self, "start_background", self.theme.surface), self.background, p)


class ExpandTransition(AnimatedContainer):
    height = 120
    def frame(self, node, p):
        node.clip_children = True
        super().frame(node, p if getattr(self, "expanded", True) else 1-p)


class MotionLayout(_Transition):
    start = (0, 0, 1, 0)
    end = (0, 0, 1, 0)

    def frame(self, node, p):
        node.paint_transform = tuple(a+(b-a)*p for a,b in zip(self.start, self.end))


class SlideTransition(MotionLayout):
    start = (-48, 0, 1, 0)


class ScaleTransition(MotionLayout):
    start = (0, 0, 0.5, 0)


class RotationTransition(MotionLayout):
    start = (0, 0, 1, -90)


class SharedElement(MotionLayout):
    def frame(self, node, p):
        if hasattr(self, "source_bounds") and hasattr(self, "target_bounds"):
            a, b = self.source_bounds, self.target_bounds
            self.start = (a.x-b.x+(a.width-b.width)/2, a.y-b.y+(a.height-b.height)/2,
                          a.width/max(1, b.width), 0)
        super().frame(node, p)


class SpringAnimation(ScaleTransition):
    duration = 0.6
    def frame(self, node, p):
        from math import exp, cos
        super().frame(node, 1-exp(-6*p)*cos(12*p) if p < 1 else 1)


class AnimatedIcon(RotationTransition):
    def build(self):
        self.child = _buttons.IconButton(
            lambda action=getattr(self, 'on_click', None): action(None) if action else None,
            getattr(self, 'icon', 'check'),
            content_description=getattr(self, 'title', 'Icon'),
            theme=self.theme,
        )
        return super().build()


class SwipeAnimation(SlideTransition):
    def build(self):
        from .gestures import SwipeToDismiss
        self.child = SwipeToDismiss(child=self.child, on_dismiss=getattr(self, "on_dismiss", None),
                                    theme=self.theme)
        return super().build()


class Ripple(_Transition):
    def frame(self, node, p):
        def paint(renderer, target):
            b = target.bounds
            color = (self.theme.primary & 0xffffff) | (int(48*(1-p)) << 24)
            renderer.draw_circle(b.x+b.width/2, b.y+b.height/2, min(b.width,b.height)*p/2, color)
        node.paint_callback = paint if p < 1 else None


class Lottie(_Transition):
    """Drive a host Lottie renderer accepting renderer, bounds and normalized progress."""
    def frame(self, node, p):
        draw = self.draw_frame
        node.width = getattr(self, "width", 160)
        node.height = getattr(self, "height", 160)
        node.paint_callback = lambda renderer, target: draw(renderer, target.bounds, p)

__all__ = ["AnimatedContainer", "AnimatedContent", "AnimatedIcon", "AnimatedVisibility", "Crossfade", "ExpandTransition", "FadeTransition", "Lottie", "MotionLayout", "Ripple", "RotationTransition", "ScaleTransition", "SharedElement", "Shimmer", "SlideTransition", "SpringAnimation", "SwipeAnimation"]
