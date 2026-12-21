# Yuktara UI — Public API Specification

**Status:** Current experimental API contract.  
**Pre-publication policy:** redundant compatibility aliases and facades are removed.

See the [public API plan](PUBLIC_API_PLAN.md) for the complete ownership map,
Compose-inspired contracts, migration phases, and stability acceptance criteria.

The API favors ordinary Python functions and explicit node composition. It
does not require a custom parser, context-manager DSL, implicit global theme,
or call-site magic. Canonical APIs are used directly; unpublished compatibility
surfaces are not maintained.

## Application entry point

`run_app` is the canonical high-level entry point. The root builder is a
zero-argument callable returning a `LayoutNode`; current component factories
allow component instances as children:

```python
from component import Button, Label, column
from compose.application import run_app
from core.theme import NativeTheme


def App():
    return column(
        Label("Hello Yuktara", role="title"),
        Button("Continue", on_click=handle_continue),
        spacing=12,
    )


run_app(App, title="Example", theme=NativeTheme.light())
```

`DesktopApp` remains the configurable SDL3 window host. `NativeRuntime` remains
the lower-level lifecycle/layout/input/rendering engine; it is not the normal
application entry point. Do not add a second `application()` abstraction until
it provides a concrete improvement over `run_app`.

Class-based desktop applications may use `compose.activity.Activity` (also
exported as `ComponentActivity`) to own a window lifecycle and ViewModel store.
This API shares familiar Compose concepts but does not implement Android
activity or saved-state behavior. See the Activity and ViewModel example in
`examples/counter_activity.py`.

## Composable functions and identity

The intended declarative form is a normal Python function that returns a node.
`@composable` is available for state observation:

```python
from component import Button, Label, column
from compose.application import run_app
from compose.state import composable, mutable_state_of, remember


@composable
def Counter():
    count = remember(lambda: mutable_state_of(0))
    return column(
        Label(f"Count: {count.value}"),
        Button("Increment", on_click=lambda _event: count.update(count.value + 1)),
    )


run_app(Counter)
```

Nested decorated calls retain scopes by parent, Python call site, and optional
key. Unkeyed siblings at one call site retain by call order. These semantics
are implemented, but remain experimental until the focused compatibility
coverage described in the public API plan is complete.

`compose.dsl.UI` provides declarative node factories. State retention and
recomposition are provided by `compose.state.composable`.

## Component composition and content slots

- A component instance owns parameters and builds a `LayoutNode` through
  `build()`. It is not itself a runtime-mounted component instance.
- Layout helpers `row(...)`, `column(...)`, and `stack(...)` accept positional
  child values and return nodes. `Row` and `Column` component classes remain
  supported for existing callers.
- For new components, use one `content` slot for singular content and
  `children` for plural content. Named regions such as `header`, `footer`, or
  `actions` should be explicit rather than encoded in positional conventions.
- The target content type is a `LayoutNode` or a Yuktara widget component.
  Arbitrary values should not be silently stringified; use `Text`/`Label`.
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

- Use `core.theme.NativeTheme` as the canonical native theme type.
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
