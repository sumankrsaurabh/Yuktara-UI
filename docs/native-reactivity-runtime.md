# Yuktara UI native reactivity and runtime lifecycle

This module provides pure-Python state, a keyed invalidation scheduler,
component lifecycle primitives and `NativeRuntime` orchestration.

## Observable state

```python
from yuktara_ui.native.reactivity import State

count = State(0)
subscription = count.subscribe(lambda new, old: print(old, "->", new))
count.update(lambda value: value + 1)
subscription.cancel()
```

`State` suppresses notifications when equality says a value has not changed.
Subscriptions can be cancelled directly or used as context managers.

## Batching and scheduler ownership

```python
from yuktara_ui.native.reactivity import Scheduler, State

scheduler = Scheduler()
a = State(0)
b = State(0)
with scheduler.batch():
    a.value = 10
    b.value = 20
```

A standalone scheduler is synchronous by default. `NativeRuntime.start()` binds
its scheduler to the thread that owns the native window. State values are protected by per-state locks. State changes on that
thread rebuild synchronously, including state read directly by `@composable`
functions, and trigger layout and paint before returning. Worker-thread state
changes are safe to publish; their scopes are invalidated and recomposed only
when the owning UI thread calls `runtime.process_pending()`. Each composition
scope is pinned to the thread that first composed it, and dirty scopes belonging
to another window/thread are never drained by this runtime. `bind_state(..., apply=...)` callbacks are marshalled through the same
scheduler. Calling `flush()` from a non-owner thread raises `RuntimeError`. If
a scheduled callback raises, later callbacks from the drained batch remain
queued for the next flush.

## Main/UI and background dispatchers

Yuktara follows the Compose threading model: the thread that starts the native
runtime owns the window and is the **main/UI thread**. Composition,
recomposition, state-driven tree reconciliation, layout, input dispatch,
animation advancement and Skia drawing run on that thread. The UI thread is
not a second application thread; it is the application's main thread.

Expensive work is opt-in and runs on bounded worker pools. Use the runtime
dispatchers to keep disk/network work on `io` and CPU-heavy work on
`default`, then deliver the result to the main/UI thread:

```python
runtime.start()

runtime.dispatchers.launch(
    lambda: load_records_from_disk(),
    dispatcher="io",
    on_result=lambda records: apply_records_to_state(records),
    on_error=lambda error: show_error(str(error)),
)
```

`runtime.dispatchers.main.dispatch(callback)` runs immediately when already
on the main/UI thread and queues callbacks posted from workers. The SDL3 host
drains queued callbacks through `process_pending()` before its next frame.
Workers must return data; they must not mutate `LayoutNode`, renderer,
dispatcher, overlay, or animation objects. State results are applied on the
main/UI thread in the example above. The `io` pool is bounded at 8 workers;
the `default` pool is bounded by `min(32, CPU count)`. Worker pools are
closed with the runtime and recreated on a supported restart.

## Component lifecycle and retained-tree reconciliation

A `Component` owns its builder, current `LayoutNode` and state subscriptions.
`mount()` builds and reconciles its node tree; `bind_state()` subscribes to a
state; `unmount()` deactivates bindings and cancels subscriptions. Compatible
keyed nodes are updated in place. Declarative fields and callbacks are refreshed
from the next build, while live focus and scroll offsets are retained. Derived
layout geometry is invalidated for the next measure pass. Detached nodes are
removed from dispatcher capture, hover, touch-scroll and focus-history state.

## Runtime orchestration

```python
from yuktara_ui.native import NativeRuntime, SkiaRenderer, RenderSize
from yuktara_ui.native.layout import LayoutNode
from yuktara_ui.native.reactivity import State

message = State("Ready")
renderer = SkiaRenderer(RenderSize(800, 600))
app = NativeRuntime(
    lambda: LayoutNode.column(
        LayoutNode("text", text=message.value, font_size=24),
        background="#FFFFFF",
        padding=16,
    ),
    renderer,
    800,
    600,
)
app.component.bind_state(message)
app.start()
# message.value = "Updated" triggers rebuild, layout and paint.
app.stop()
```

`NativeRuntime` coordinates build, layout, paint, overlays, animation time and
input dispatch. Its rendering, input, resize, lifecycle and scheduler flush
operations are restricted to the owner thread after start. Runtime start/stop
can be repeated on the same owner thread. Background state updates are applied
with `process_pending()`. `runtime.diagnostics` returns an immutable snapshot
with frame and resize counts, re-entrant render request and limit counters, and
the latest/total/max frame and phase timings in nanoseconds. If rendering keeps
invalidating itself for more than eight passes in one call, `render()` raises a
`RuntimeError` and leaves the pending-render flag set for the host to handle.
Hosts can use `runtime.batch_events()` around a set of input events to coalesce
state recomposition and rendering; the SDL3 loop uses this while draining each
event batch.

Each runtime owns its frame animation clock. `animate_float_as_state()` uses
that clock when composed under the runtime, so multiple windows advance
independently and animation-driven state is recomposed and painted in the same
host frame. Standalone compositions can pass an explicit `AnimationClock` or
advance the exported `DEFAULT_CLOCK` themselves.

## Motion and physics

`NativeRuntime.animate()` supports named easing curves (`linear`, `ease_in`,
`ease_out`, `ease_in_out`, sine and quintic curves, `ease_out_back`, and
`ease_out_bounce`). For motion driven by physical parameters, use
`animate_spring()` with a `SpringSpec` or one of the `SPRING_GENTLE`,
`SPRING_RESPONSIVE`, `SPRING_BOUNCY`, and `SPRING_STIFF` presets. Spring specs
include damping ratio, stiffness, mass, and settling thresholds. Use
`animate_decay()` with a `DecaySpec` to continue a drag or scroll at a supplied
velocity; optional `minimum` and `maximum` bounds constrain its destination.

```python
from yuktara_ui.native import SPRING_BOUNCY, DecaySpec

runtime.animate_spring(panel, "translation_x", 0.0, spec=SPRING_BOUNCY)
runtime.animate_decay(
    scroller, "scroll_offset", initial_velocity=-900.0,
    spec=DecaySpec(friction=5.5, minimum=0.0, maximum=1200.0),
)
```

`animate_float_as_state()` accepts the same `spring_spec` presets, optional
`initial_velocity`, and named `easing` curves. Set the runtime animation
manager's reduced-motion preference to finish active and future animations
immediately.

The runtime also applies shared spring-driven opacity feedback to interactive
components on pointer hover and press, and restores their authored opacity when
the interaction ends. This covers controls identified by their accessibility
role or interaction callbacks; reduced motion makes these transitions
immediate. Focus remains fully opaque and uses the control's normal focus
indicator.

For an SDL3-managed application loop, use `SDL3Window.run_runtime()`; see
[`native-runtime-stabilization.md`](native-runtime-stabilization.md).

## Current boundaries

- The scheduler marshals state invalidations; it is not a general async task
  executor and does not provide an OS wake event. Custom hosts must call
  `process_pending()` during their event loop.
- Reconciliation updates `LayoutNode` trees; it is not a general virtual-DOM
  reconciler with arbitrary per-widget component-local state or effects.
- Runtime tests use injected renderers and platform doubles. Real SDL3/Skia
  lifecycle and platform-specific behavior still require desktop smoke tests.
