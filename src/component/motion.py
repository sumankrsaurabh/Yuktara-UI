"""Motion components that expose stable, theme-aware transition surfaces."""
from __future__ import annotations

from dataclasses import dataclass

from layout import LayoutNode
from ._base import Component, _lerp_color
from ._catalog import component_type


@dataclass
class Shimmer(Component):
    width: float | str = 200
    height: float = 20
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
            from compose.animations import LocalAnimationClock
            clock = LocalAnimationClock.current
            if not clock.reduced_motion:
                def _tick(dt):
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
        return self.apply_modifier(node)


AnimatedVisibility = component_type("AnimatedVisibility", "surface")
AnimatedContent = component_type("AnimatedContent", "surface")
AnimatedContainer = component_type("AnimatedContainer", "surface")
Crossfade = component_type("Crossfade", "surface")
ExpandTransition = component_type("ExpandTransition", "surface")
FadeTransition = component_type("FadeTransition", "surface")
SlideTransition = component_type("SlideTransition", "surface")
ScaleTransition = component_type("ScaleTransition", "surface")
RotationTransition = component_type("RotationTransition", "surface")
SharedElement = component_type("SharedElement", "surface")
MotionLayout = component_type("MotionLayout", "surface")
Lottie = component_type("Lottie", "image")
AnimatedIcon = component_type("AnimatedIcon", "icon_button")
Ripple = component_type("Ripple", "utility")
SpringAnimation = component_type("SpringAnimation", "utility")
SwipeAnimation = component_type("SwipeAnimation", "utility")

__all__ = ["AnimatedContainer", "AnimatedContent", "AnimatedIcon", "AnimatedVisibility", "Crossfade", "ExpandTransition", "FadeTransition", "Lottie", "MotionLayout", "Ripple", "RotationTransition", "ScaleTransition", "SharedElement", "Shimmer", "SlideTransition", "SpringAnimation", "SwipeAnimation"]
