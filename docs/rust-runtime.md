# Rust runtime milestone

This milestone introduces the first executable reactive runtime layer in the Rust workspace.

## Crate responsibilities

- `yuktara-core`: logical geometry and stable retained-node identities.
- `yuktara-layout`: backend-independent measurement and arrangement primitives.
- `yuktara-renderer`: immutable scene commands and renderer contract.
- `yuktara-runtime`: observable state, cancellable subscriptions, keyed task scheduling, UI-thread ownership, persistent remember slots, stable-ID retained-tree reconciliation, frame composition, layout and renderer submission.

## Runtime flow

1. A platform host creates `UiRuntime` with a component-tree builder that receives a persistent `Composer`, a scene painter, renderer, logical viewport and UI scale.
2. The host calls `start()` on the UI thread.
3. Application state is observed with `watch(&state)`. State can be updated from worker threads; callbacks enqueue a coalesced invalidation.
4. The host calls `render_frame()` on the UI thread. Pending work is flushed, the tree is rebuilt only when dirty, layout is computed in logical pixels, a backend-neutral scene is generated, and the renderer receives the scene.
5. `Composer::remember` preserves typed values by stable call order between rebuilds. Keep remember call order stable; conditional stateful branches should be split into their own composable functions.
6. On resize, the host calls `resize()` with the new logical viewport and scale factor.
7. On shutdown, call `shutdown()` to cancel subscriptions and release the retained tree.


## Event callback example

```rust
use yuktara_core::NodeId;
use yuktara_runtime::{EventControl, EventKind, EventPhase};

// Register after the first composition has created the node.
let handler = runtime.add_event_handler(
    NodeId(42),
    EventKind::PointerDown,
    EventPhase::Target,
    |context| {
        // context.target and context.current_target identify the event nodes.
        let _event = context.event;
        EventControl::default()
    },
);

// Feed normalized host input into the runtime.
if let Some(result) = runtime.dispatch_event(&input_event) {
    if result.default_prevented {
        // The framework must not run that event's default action.
    }
}
```

Handlers execute on the UI thread in capture, target and bubble order. A handler can stop propagation or prevent the default action. Handlers are automatically pruned when their node disappears from the retained tree. Tab focus traversal is a preventable default action.

## Deliberate constraints

- No platform or GPU dependencies are selected by this crate.
- State notifications run outside the state mutex.
- Subscription handles cancel automatically on drop.
- Scheduler tasks are coalesced by key; UI work must be flushed on the bound thread.
- The runtime currently uses a framework-provided scene painter. The platform crate defines normalized input contracts, and the runtime resolves events to retained-node routes with keyboard focus, tab traversal and pointer capture. Concrete winit/SDL3/mobile/browser adapters and component event callbacks are not yet implemented. It provides positional `remember` slots and stable-NodeId tree reconciliation, but does not yet provide the final declarative Rust DSL, effects/disposal scopes, coroutine dispatchers, or the full animation clock.
- The initial layout engine is a baseline. It is not yet feature-equivalent to the Python engine's grid, wrap, intrinsic text, adaptive breakpoint, scrolling, clipping, and advanced constraints.

## Validation

The runtime tests cover state notification/cancellation, task coalescing and batching, initial composition/layout/render, scale conversion, and state-driven rebuild scheduling. Accessibility bridge actions, full platform service adapters, and real GPU rendering remain separate integration milestones.
