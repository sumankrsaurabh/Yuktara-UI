# Composition and state

Use `@composable` for a screen or a nested function that reads observable
state. A scope retains values created with `remember()` and subscribes to state
read through `.value` during composition.

```python
from yuktara.ui import Button, Column, Text
from yuktara.ui.lifecycle import remember_state
from compose.state import composable


@composable
def Counter():
    count = remember_state(0)
    return Column(
        children=(
            Text(f"Count: {count.value}"),
            Button("Increment", on_click=lambda _event: count.update(lambda n: n + 1)),
        ),
        spacing=12,
    ).build()
```

Nested composable identity follows parent scope, Python call site, and optional
`key`. Repeated unkeyed calls at a site use call order; use stable keys when
inserting or reordering siblings. Removed scopes release subscriptions and
effects.

`State[T]` is a mutable observable value.
`derived_state_of(fn)` is read-only and tracks states read by `fn`. In a
composition it is remembered and closed with its scope. Outside composition,
the caller must close the returned `DerivedState`. A composed derived value
recomputes on its scope's owner thread when an input changes on a worker.

`side_effect(fn)` runs after a successful commit. `disposable_effect(*keys,
effect=...)` runs after commit and cleans up when its keys change or scope ends.
`launched_effect(*keys, effect=..., on_error=...)` runs an awaitable on an
owner-managed event loop. Effects in a native runtime share its loop; a
standalone composition scope owns its own loop. Tasks are cancelled when their
scope is removed, and the loop is shut down with its owner. Cancellation is
cooperative; use `finally` in coroutines to release resources. Under
`NativeRuntime`, `on_error` is dispatched to the UI owner thread and failures
are recorded in runtime diagnostics. Outside a runtime, `on_error` runs on the
effect loop thread.

Composition and tree updates run on the scope's owner/UI thread. State may be
updated from workers; runtime scheduling returns recomposition to the UI
thread. Multi-state snapshot transactions are not provided.
