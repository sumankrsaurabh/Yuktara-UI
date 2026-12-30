# Yuktara UI — Public API Specification

**Status:** Current experimental API contract.  
**Pre-publication policy:** redundant compatibility aliases and facades are removed.

See the [combined upgrade plan](UI_UPGRADE_PLAN.md) for the complete ownership map,
Compose-inspired contracts, migration phases, and stability acceptance criteria.

The app-facing widget API is the curated Material 3 catalog exported by
`yuktara.ui` and `yuktara.ui.material3`. Applications compose those widgets; layout nodes,
geometry, and renderers are internal implementation details, not supported
application imports. The API does not require a custom parser, context-manager
DSL, implicit global theme, or call-site magic.

## Application entry point

`AppWindow` and `set_content` provide the canonical high-level entry point. The root builder is a
zero-argument callable returning a built widget tree. Applications create the
tree through composable functions and do not construct or manipulate the
internal `LayoutNode` directly:

```python
from yuktara import NativeTheme
from yuktara.ui import Arrangement, Button, Column, Text
from yuktara.ui.window import AppWindow, set_content


def App():
    return Column(
        content=(
            Text("Hello Yuktara", role="title"),
            Button(lambda: print("Continue"), "Continue"),
        ),
        verticalArrangement=Arrangement.spacedBy("12dp"),
    )


window = AppWindow(title="Example", theme=NativeTheme.light())
set_content(window, App)
window.run()
```

`AppWindow` wraps the configurable desktop window host. `NativeRuntime` remains
the lower-level lifecycle/layout/input/rendering engine; it is not the normal
application entry point. Do not add a second `application()` abstraction until
it provides a concrete improvement over `AppWindow`.

Class-based desktop applications may use `compose.activity.Activity` (also
exported as `ComponentActivity`) to own a window lifecycle and ViewModel store.
This API shares familiar Compose concepts but does not implement Android
activity or saved-state behavior. See the Activity and ViewModel example in
`examples/counter_activity.py`.

## Composable functions and identity

The intended declarative form is a normal Python function that returns a node.
`@composable` is available for state observation:

```python
from yuktara.ui import Button, Column, Text
from yuktara.ui.lifecycle import remember_state
from compose.state import composable
from yuktara.ui.window import AppWindow, set_content


@composable
def Counter():
    count = remember_state(0)
    return Column(
        content=(
            Text(f"Count: {count.value}"),
            Button(lambda: count.update(lambda n: n + 1), "Increment"),
        ),
    )


window = AppWindow(title="Counter")
set_content(window, Counter)
window.run()
```

Nested decorated calls retain scopes by parent, Python call site, and optional
key. Unkeyed siblings at one call site retain by call order. These semantics
are implemented, but remain experimental until the focused compatibility
coverage described in the public API plan is complete.

## Composition, slots and modifiers

The public catalog is defined in yuktara.ui.compose. All public widget
names resolve to these functions. Direct calls return content that a parent
can adopt. A scoped container collects emitted children in order. A callable
slot runs during the parent composition and may return content or emit it.
An explicit result wins. An exception restores the previous collector.
Lazy item builders remain deferred until layout requests a visible item.

Button accepts exactly one of text or content, and activation receives no
event argument. Toggle callbacks receive the requested next value. Fields
accept value and on_value_change. See the [signature inventory](DECLARATIVE_WIDGET_INVENTORY.md)
for per-family options.

The immutable modifier chain applies once after the component is built.
Padding and scrolling create new layers, so parents and content may have
different dimensions. See the [modifier guide](../guides/modifiers.md).

## Theme access

- Use `yuktara.NativeTheme` as the canonical native theme type.
- Accept `theme: NativeTheme | None` at app/component boundaries.
- Resolve omitted component themes through `LocalTheme`; do not read mutable
  process-global theme state in new native components.

## State and recomposition

Current supported primitives are `State[T]`, `mutable_state_of`,
`State.value`, `State.update()`, `remember(factory, *keys)`, and
`@composable`. Equality suppresses unchanged writes; state itself is
thread-safe, while recomposition is constrained to the scope's owner thread.

`derived_state_of(calculation)` and `DerivedState` track observable inputs and
recompute when those inputs change. A derived value created in composition is
remembered and closed with its scope; callers creating one outside composition
must call `close()`. Use snapshot_transaction for grouped updates and rollback.
`side_effect()` and `disposable_effect()` are available through `compose.state`;
they run after successful composition and dispose by slot/key.
`launched_effect(*keys, effect=..., on_error=...)` starts its awaitable after
composition commits on a dedicated daemon event-loop thread. Key changes and
scope disposal request cooperative cancellation. Failures go to `on_error`,
or asyncio's default loop exception handler when no callback is supplied. The
error callback runs on the effect thread; use the runtime main dispatcher for
UI changes.

Current class-based app APIs include `Activity`/`ComponentActivity`,
`LifecycleRegistry`, `ViewModel`, `ViewModelStore`, and `ViewModelProvider`.
`view_model()` resolves a model from the current Activity or navigation-entry
owner; `saved_state_view_model()` passes that owner's `SavedStateHandle` to its
factory. Saved state accepts only serializable primitive/list/mapping values.
`Activity.save_state()` returns a detached snapshot for application-managed
persistence; the framework does not write it to disk.

`NavController` and `NavHost` are available from `compose.navigation`. Routes
map to builders that receive a `NavBackStackEntry`; each entry owns a lifecycle,
model store, and saved-state handle. See `examples/navigation_app.py` for the
composable screen pattern.

## Component and runtime lifecycle

- A public composable describes content. Retained widgets handle internal
  construction. Composition scopes own subscriptions and effects.
- The runtime lifecycle wrapper owns mount, reconciliation, state bindings,
  and unmount cleanup. Its canonical import is `reactivity.ComponentInstance`;
  `ComponentInstance` is the lifecycle type.
- `NativeRuntime.start()` and `stop()` own the root runtime lifetime.
- Do not add effect APIs to widget constructors. Effects belong to a composed
  scope and must define commit timing, restart keys, cancellation, and disposal
  before implementation.

## Pre-publication API policy

Use one owner and one canonical import for each public concept. Remove
duplicate aliases, old facade modules, and obsolete object-oriented entry
points before publication. This package has no external compatibility
guarantee while it remains unpublished.
