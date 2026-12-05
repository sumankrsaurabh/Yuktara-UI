# Yuktara Declarative UI Language (YDL) — Draft Specification

Status: proposal for implementation; not a stable public API yet.

## 1. Purpose

YDL is an indentation-based declarative UI syntax that sits on top of Python and the existing Yuktara native widget/runtime APIs. It is not a replacement for Python and does not introduce a package manager.

UI source files use the `.ykt` extension. Ordinary application logic, data models, services, and event handlers remain Python modules.

## 2. Canonical authoring style

```python
from yuktara import *

@screen
def Profile():
    Column:
        Text("My Profile", title)

        Card:
            Text("Account settings")
            Button("Edit profile", edit)
```

Indentation defines component ownership. A component block contains its direct children. Leaf components are expression statements.

## 3. File and runtime model

- `.ykt` files are parsed by the Yuktara DSL compiler.
- The compiler produces a Python AST/module representation; it must not use string concatenation plus `eval`.
- The generated module calls existing Yuktara component factories/adapters.
- Python imports and expressions in the file retain normal Python name-resolution semantics.
- Event handlers are normal Python callables.
- The runtime remains responsible for layout, rendering, accessibility, input, state, and recomposition.
- A development loader may support importing `.ykt` modules; production builds may precompile them to Python source or bytecode.
- Compiler errors must report the original `.ykt` filename, line, and column.

## 4. Initial grammar

The first release supports:
- Python import statements.
- Function declarations used as screens or reusable components.
- Decorators such as `@screen` and later `@component`.
- Component block statements ending in a colon.
- Leaf component calls.
- Nested component blocks.
- Python expressions as component arguments.
- Blank lines and comments.
- Explicit component properties through keyword arguments.

The initial release does not add custom control-flow syntax. Use Python helper functions for conditional data and computed values until a later grammar version adds a formally specified construct.

## 5. Component mapping

The compiler must resolve component names against an explicit registry, not guess from arbitrary identifiers.

Initial block-capable components:
- `Column:` → native vertical layout factory.
- `Row:` → native horizontal layout factory.
- `Stack:` → native overlay layout factory.
- `Card:` → branded card adapter.
- `Box:` → native box adapter.

Initial leaf components:
- `Text(...)`
- `Button(...)`
- `Icon(...)`
- `Image(...)`
- `Spacer(...)`
- `Divider(...)`

The registry is versioned. A component is added only after its argument mapping, child policy, accessibility semantics, and tests are defined. Existing public widget APIs remain supported.

## 6. Style names

Names such as `title`, `body`, and `caption` are style tokens resolved through a documented style registry. They must not be silently treated as strings or arbitrary globals. The first implementation should support a small, explicit set and provide a clear error for unknown tokens.

## 7. Event binding

Callbacks are ordinary Python callables. The compiler passes the callable through without executing it during composition.

Example:

```python
def edit():
    print("Edit profile requested")

@screen
def Profile():
    Column:
        Button("Edit profile", edit)
```

The widget adapter is responsible for connecting the callback to the native event system and preserving existing callback conventions.

## 8. Compiler and runtime requirements

- No `eval`, `exec` of generated strings, or arbitrary code execution introduced by the compiler.
- Parse expressions with Python's parser and preserve their AST.
- Enforce deterministic indentation and reject mixed or inconsistent indentation.
- Reject unknown component names and invalid child placement with source-located diagnostics.
- Keep imports lazy where optional native dependencies are involved.
- Do not block the UI thread during compilation, file I/O, or background work.
- Keep state mutation and rendering ownership aligned with the existing UI-thread dispatcher.
- Cache compiled modules using source content and compiler version as cache keys.
- Never silently fall back to a different component or style when resolution fails.

## 9. Compatibility and migration

- Existing Python APIs remain first-class and continue to work.
- YDL compiles to the same LayoutNode/widget model; it does not create a parallel renderer.
- Developers can migrate screen-by-screen.
- Public APIs are not renamed solely to match DSL spelling.
- Generated output is an implementation detail, but a debug option should display it for troubleshooting.

## 10. Delivery sequence

1. Grammar and diagnostics tests, without runtime integration.
2. Parser that produces a typed intermediate representation (IR).
3. Lowering from IR to existing widget factory calls.
4. Component registry and style-token resolution.
5. Screen decorator and `.ykt` module loader.
6. Source maps, editor support, formatter, and live preview.
7. Performance benchmarks against equivalent hand-written Python component trees.

## 11. Acceptance criteria

- The canonical Profile example parses into the expected nested tree.
- Nested blocks preserve exact parent-child ordering.
- Python expressions and callback references are preserved, not invoked at compile time.
- Invalid indentation, unknown components, malformed arguments, and unknown style tokens produce actionable source-located errors.
- The generated tree is structurally equivalent to a hand-written Python composition.
- Existing Python UI tests continue to pass unchanged.
- Compilation overhead is measured and cached; no performance claim is made until benchmarked.
