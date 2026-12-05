# Yuktara UI Engineering Handbook

Welcome to the Yuktara UI engineering team.

This handbook explains how to understand, change, test and review this codebase. It is written for developers who are new to the project.

## 1. What this project does

Yuktara UI is a Python UI library. It lets application developers create interfaces using Python components. The native runtime measures those components, stores them in a UI tree, handles input and draws pixels through a rendering backend.

A simplified picture:

```text
Your Python application
        |
        v
Public Yuktara UI API
        |
        v
Widgets and modifiers
        |
        v
Composition, state and layout
        |
        v
Retained UI tree
        |
        v
Tree painter
        |
        v
Rendering backend (Skia)
        |
        v
Window and input platform (SDL3)
        |
        v
Screen
```

This is a learning map, not a claim that every operation always runs in one strict sequence. State updates, input and frame scheduling can trigger work at different points.

## 2. Where to start

If you are new, read these files in this order:

1. `README.md` — what the library is and how to install it.
2. `ARCHITECTURE.md` — the main system design.
3. `docs/README.md` — documentation index.
4. `docs/engineering/FILE_GUIDE.md` — what every tracked file is for.
5. `docs/ui-library-design-guidelines.md` — visual and component rules.
6. `yuktara_ui/__init__.py` and `yuktara_ui/native/__init__.py` — public APIs.
7. `examples/component_gallery.py` — real component usage.
8. The test file related to the feature you want to change.

## 3. Find the right place for a change

| If you are changing... | Start here |
|---|---|
| A public import or API | `yuktara_ui/__init__.py`, `native/__init__.py` |
| A button, card or input | `native/widgets/` |
| Spacing, size or positioning | `native/layout/` |
| Colors or color conversion | `native/colors.py`, `native/colorspace.py`, design tokens |
| Theme or typography | `native/core/theme.py`, `native/core/typography.py` |
| Shadows, blur or drawing | `native/rendering/`, `native/elevation.py` |
| Animation or state | `native/animations.py`, `native/compose/`, `native/reactivity/` |
| Keyboard or pointer events | `native/platform/` |
| Text shaping or measurement | `native/text/` |
| Accessibility | `native/accessibility.py`, `native/core/accessibility.py` |
| Window or application startup | `native/application.py`, `native/platform/` |

Use the complete file guide when the correct file is not obvious.

## 4. How a UI component works

A widget describes what should appear and how it behaves. Layout calculates its size and position. The retained node stores the result. The painter visits visible nodes and calls the renderer. The renderer turns drawing instructions into pixels.

Keep these jobs separate:
- A widget should describe component behavior and appearance.
- Layout should calculate geometry, not draw pixels.
- The painter should coordinate draw order and inherited state.
- The backend should implement drawing operations.
- The platform layer should handle windows and operating-system events.

Do not put Skia-specific calls inside a widget or layout algorithm.

## 5. Code readability rules

- Use descriptive names. Prefer `content_opacity` over `x` when the value represents content opacity.
- Add type hints to public functions and important internal boundaries.
- Add a module docstring explaining the module's responsibility.
- Add a class docstring explaining what the class represents.
- Add function docstrings for public functions and non-obvious algorithms. State purpose, important parameters, return value and side effects.
- Keep functions focused. Extract a helper when it makes a real concept easier to understand.
- Explain *why* a non-obvious decision exists; do not narrate obvious Python syntax.
- Prefer simple control flow over clever compact expressions.
- Validate values at public API boundaries.
- Avoid duplicate implementations of the same design rule.
- Do not add comments to every line. Comments should explain intent, constraints and trade-offs.
- Keep public APIs stable. If a breaking change is necessary, provide migration instructions.

## 6. Naming

- Classes: `PascalCase`, for example `LayoutEngine`.
- Functions and variables: `snake_case`, for example `measure_text`.
- Constants: `UPPER_SNAKE_CASE`, for example `DEFAULT_ELEVATION`.
- Private implementation details start with an underscore.
- Names should describe the concept, not the implementation author's temporary idea.

## 7. Design and rendering rules

- Use the canonical design tokens and design math. Do not introduce a second spacing, radius or color system.
- Keep color conversion explicit and testable.
- Keep superellipse and continuous-corner geometry consistent across fills, borders, clipping and shadows.
- Use logical units at the UI layer. Convert to physical pixels at the renderer boundary.
- Treat blur, transparency and shadows as rendering effects with measurable performance costs.
- Cache expensive rendering work only when invalidation is correct.
- Provide a predictable fallback when an optional backend capability is unavailable.
- Respect high-DPI scaling and reduced-motion preferences.

## 8. Threading and runtime

Follow the existing dispatcher and frame-scheduler contracts. Do not create a private timer or background thread inside a widget to animate it. Keep UI state changes on the correct runtime dispatcher. Keep renderer and GPU resources on the thread/context required by the backend. Never assume that arbitrary application code can safely call a renderer from any thread.

Before changing threading, read `native/compose/dispatchers.py`, `native/compose/runtime.py` and the relevant platform/rendering tests.

## 9. Tests

Every behavior change should have a test.

- Bug fix: add a regression test that fails before the fix.
- New API: test normal use, invalid input and documented edge cases.
- Layout change: test exact geometry and boundary conditions.
- Renderer change: add backend-independent tests and pixel tests where suitable.
- Platform change: test event mapping and lifecycle behavior.
- Accessibility change: test roles, labels, focus and reduced-motion behavior.

Run the smallest relevant test file first, then the broader suite. Follow the CI workflow for the final verification. A test that was added but not executed is not verified.

## 10. Safe change workflow

1. Start from an up-to-date branch.
2. Read the relevant module, its callers and tests.
3. Write down the intended behavior before editing.
4. Make a focused change.
5. Add or update tests and documentation.
6. Run formatting, static checks and relevant tests.
7. Review the diff for accidental API changes and unrelated edits.
8. Open a pull request with purpose, design decisions, tests run and known limitations.
9. Merge only after required checks and review pass.

Do not rewrite a large subsystem just to improve naming. Refactor in small, testable steps.

## 11. Pull request checklist

- [ ] The change has one clear purpose.
- [ ] Public API behavior is documented.
- [ ] Names and types are understandable.
- [ ] No duplicate design rule was introduced.
- [ ] Tests cover normal and invalid cases.
- [ ] Relevant tests were actually run.
- [ ] Examples still work.
- [ ] Performance and platform impact were considered.
- [ ] No unrelated files were changed.
- [ ] Migration notes exist if behavior changed.

## 12. Generated files and assets

Do not hand-edit generated token output. Update the canonical token source and generator, then regenerate and test. Keep font and icon licenses with their assets. Do not remove notices or silently replace assets with incompatible versions.

## 13. When you are stuck

Search for the public API first, then follow the call path into the widget, layout, painter, renderer or platform layer. Search for an existing test before writing a new implementation. Ask the module owner to explain the design constraint, not just to provide a line-by-line instruction.

**The goal:** any engineer should be able to understand the purpose of a module, trace its behavior, make a safe change and prove that the change works.
