# Yuktara UI — Public API Specification

**Status:** Current experimental API contract.  
**Pre-publication policy:** redundant compatibility aliases and facades are removed.

See the [public API plan](PUBLIC_API_PLAN.md) for the complete ownership map,
Compose-inspired contracts, migration phases, and stability acceptance criteria.

The app-facing widget API is the curated Material 3 catalog exported by
`yuktara.ui` and `yuktara.ui.material3`. Applications compose those widgets; layout nodes,
geometry, and renderers are internal implementation details, not supported
application imports. The API does not require a custom parser, context-manager
DSL, implicit global theme, or call-site magic.

## Application entry point

`AppWindow` and `set_content` provide the canonical high-level entry point. The root builder is a
zero-argument callable returning a built widget tree. Applications create the
tree through component instances and do not construct or manipulate the
internal `LayoutNode` directly:

```python
from yuktara import NativeTheme
from yuktara.ui import Button, Column, Text
from yuktara.ui.window import AppWindow, set_content


def App():
    return Column(
        children=(
            Text("Hello Yuktara", role="title"),
            Button("Continue", on_click=handle_continue),
        ),
        spacing=12,
    ).build()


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
        children=(
            Text(f"Count: {count.value}"),
            Button("Increment", on_click=lambda _event: count.update(count.value + 1)),
        ),
    ).build()


window = AppWindow(title="Counter")
set_content(window, Counter)
window.run()
```

Nested decorated calls retain scopes by parent, Python call site, and optional
key. Unkeyed siblings at one call site retain by call order. These semantics
are implemented, but remain experimental until the focused compatibility
coverage described in the public API plan is complete.

Use the `Column`, `Row`, and other supported component classes for layout;
state retention and recomposition are provided by `compose.state.composable`.

## Component composition and content slots

- A component instance owns parameters and `build()` returns the framework's
  internal tree representation. Applications should pass component instances
  through documented content slots and should not inspect or mutate that tree.
- `Row`, `Column`, `Box`, `Spacer`, and the lazy layouts are the supported
  application layout components.
- For new components, use one `content` slot for singular content and
  `children` for plural content. Named regions such as `header`, `footer`, or
  `actions` should be explicit rather than encoded in positional conventions.
- Use a Yuktara widget component for content. Arbitrary values should not be
  silently stringified; use `Text`.
- Deferred content callables remain unsupported until their slot identity,
  invocation timing, and disposal behavior are specified and covered. Use
  eager nodes and widget instances in component content parameters.

Use `content` for singular content, `children` for plural content, and named
regions for semantic slots. Component-specific constructors should follow this
contract directly.

## Modifier integration

New or migrated component constructors accept a keyword-only
`modifier: Modifier | None = None`. Apply the chain to the component's outer
node after its default style is built. Keep modifier operations immutable and
order-sensitive; the existing chain applies operations in order, and padding
creates a layout wrapper.

Every component subclass's `build()` now applies its configured modifier to
the returned outer node. Existing explicit `apply_modifier()` calls are
recognized to avoid applying the same chain twice. `Modifier.align()` sets the
child cross-axis alignment supported by the layout engine. Modifier behavior
still needs component-level conformance coverage. Operations such as `offset`
and graphics transforms remain planned.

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
must call `close()`. Transaction/snapshot semantics are not current APIs.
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

- A widget's `build()` creates/updates declarative content; it does not mount
  resources or own subscriptions.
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
