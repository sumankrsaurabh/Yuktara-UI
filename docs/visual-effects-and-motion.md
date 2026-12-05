# Visual effects and motion

Yuktara UI exposes visual effects through immutable `Modifier` chains. Effects are stored on retained layout nodes and painted by the backend-neutral tree painter; widgets do not import Skia or SDL3.

## Shadows

```python
from yuktara_ui import Modifier, ShadowStyle

card_modifier = Modifier().shadow(3)
card_modifier = Modifier().shadow(ShadowStyle(elevation=4, color=0x66334455))
```

Elevation levels 0–5 use the shared two-contribution ambient/key shadow model in `native/elevation.py`. The painter draws shadows before the surface fill. The Skia renderer applies the canonical continuous-corner path so shadow shape tracks the component's superellipse silhouette.

## Backdrop blur and glass

```python
from yuktara_ui import GlassStyle, Modifier, UI

frosted = Modifier().glass(blur=18, tint=0xBFFFFFFF, border_color=0x66FFFFFF, border_width=1, radius=22)
backdrop = Modifier().blur(14)
# Wrap a widget and apply the chain in one operation:
card = frosted.shadow(3).wrap(UI.Box(UI.Text("Frosted content")))
```

Backdrop blur samples the previously painted frame, clips it to the node's rounded/superellipse bounds, then paints the translucent tint and border. When a backend does not implement backdrop blur, the tint and border remain visible as a deterministic fallback. Blur sigma is expressed in logical pixels.

## Transparency

```python
Modifier().opacity(0.88)
Modifier().alpha(0.88)
```

Opacity composites the node and its descendants as one layer when the renderer supports layers. Values are in the closed interval 0–1.

## Natural motion

Use the existing host-clock animation engine instead of adding per-widget timers. `AnimationManager.animate_spring` accepts a `SpringSpec` and initial velocity; the declarative Compose runtime exposes `animate_float_as_state` with spring configuration and a shared `AnimationClock`.

```python
from yuktara_ui import AnimationManager, SPRING_RESPONSIVE

motion = AnimationManager()
motion.animate_spring(card_state, 'offset_y', 0.0, spec=SPRING_RESPONSIVE, initial_velocity=-240.0)
```

Spring motion uses mass, stiffness and damping ratio, retaining velocity when a new target is supplied. Prefer springs for gesture-driven movement and state transitions; use duration/easing tweens for deliberate, time-bounded sequences. Respect reduced-motion settings and keep all animation stepping on the runtime's frame clock.

## Backend contract

Effects are optional backend capabilities. The painter feature-detects shadow and backdrop-blur operations; CPU raster remains the fallback renderer. Do not call Skia from widgets or layout code. Keep expensive image-filter work inside the renderer, cache stable effect layers where possible, and invalidate caches when bounds, scale, clip geometry, content or effect parameters change.
