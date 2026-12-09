# Kavryn — quick start

Kavryn is the concise Python-facing API for the native Yuktara UI foundation.
The API is intentionally small: functions compose layout nodes, state drives
updates, and the native runtime owns windowing and rendering.

## First application

```python
from kavryn import (
    Button, Column, Composable, Text,
    remember_state, run_app,
)

@Composable
def App():
    count = remember_state(0)

    return Column(
        Text(f"Count: {count.value}", "title"),
        Button(
            "Increment",
            lambda _event: count.update(lambda value: value + 1),
        ),
        spacing=12,
        padding=24,
    )

run_app(App, title="My Kavryn App")
```

## Basic components

```python
from kavryn import Button, Card, Column, Row, Text, TextField

form = Card(
    Text("Create account", "title"),
    TextField(placeholder="Your name"),
    Button("Continue"),
)

screen = Column(form, Row(Text("Terms"), Text("Privacy")))
```

## State

Use `remember_state(initial)` inside a `@Composable` function for state that
survives recomposition. Use `mutable_state_of(initial)` for observable state
outside composition.

## Rust extension

The Rust workspace contains the platform-independent runtime and layout
foundation. The optional PyO3 bridge is kept small and exposes only primitives
that benefit from native execution.

Build the extension from this directory:

```bash
cd crates/kavryn-python
python -m pip install maturin
maturin build --release
```

Install the resulting wheel alongside the main Python package to enable
`kavryn.native_engine_available()`, `kavryn.snap_to_pixel()`, and\n`kavryn.native_layout_column()`. The layout helper delegates to the Rust\n`yuktara-layout` crate and returns logical-pixel child bounds in one batched call.

The Python UI remains usable without the extension during development. The
bridge is optional until the Rust runtime reaches feature and platform parity.

## Current scope

- Python facade: composables, layouts, text, buttons, cards, text fields, state.
- Rust foundation: geometry, retained layout, runtime, event routing, CPU
  reference renderer and the first desktop host.
- Not yet complete: Python-to-Rust runtime ownership, production GPU renderer,
  full platform parity, mobile hosts and developer preview tooling.
