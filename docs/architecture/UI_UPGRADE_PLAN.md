# Declarative UI upgrade plan

This plan combines the [initial audit](DECLARATIVE_UI_AUDIT.md) and the
action-first Compose reference. It supersedes compatibility and signature
proposals in the earlier audit and [historical plan](PUBLIC_API_PLAN.md).
The migration is breaking. The [widget inventory](DECLARATIVE_WIDGET_INVENTORY.md)
tracks the public catalog. Implementation classes in `components` remain
private to the renderer, developer tools and native adapters.

The [new component plan](NEW_COMPONENTS_PLAN.md) covers proposed additions,
their dependencies and release checks. The inventory tracks shipped APIs only.

## Implementation status

The public migration adds IconToggleButton and consolidates SegmentedControl into SegmentedButton. The galleries, internal controls and mobile compiler use the same button functions as apps.
The Windows checkout passed 566 unit tests without skips. This includes
gallery raster tests, the mobile export fixture and per-widget construction
and layout. The README and guide examples were exercised without launching
a native window.

| Area | Implemented and verified | Remaining checks |
|---|---|---|
| Public API | All 77 names share functions across namespaces. Each has an explicit signature and keyword-only modifier, key and theme. | Recheck the signature inventory when adding or removing controls. |
| Layout | Numeric dimensions reach internal parts. The outermost widget build applies modifiers once, including inherited cards and outlined fields. | Check percentage sizing with nested editor, popup and slider geometry after resizing. |
| Slots | Eager slots isolate child emission, support explicit results, and restore the collector on exceptions. Lazy lists defer item builders. | Exercise keyed item movement under scrolling and native focus traversal. |
| Actions | String shorthand, composed labels, named button styles, icon actions, interaction state and disabled clicks have regression coverage. | Check screen-reader announcements for composed labels on each target. |
| State | Toggles, sliders, tabs, segments, dropdowns and carousel controls can request new values without immediately writing them back. | Complete rejection, cursor, selection and IME tests for editable fields and pickers. |
| Tools and examples | The studio uses public signatures, snippets and previews for the entire app catalog. Low-level developer examples still exercise retained classes. | Validate the interactive gallery on each supported OS. |
| Native and performance | Existing rendering and mobile compiler tests pass. | Native device execution, complete visual comparison and the 1 ms target remain unverified. The mobile compiler accepts only its supported widget and action subset. |

Use `python -m pytest tests/unit -q` to rerun the baseline. The catalog
contract lives in `tests/unit/test_widget_constructors.py`. Action and state
examples live in `tests/unit/test_public_actions.py`. Studio tests execute the
generated Python snippets in `tests/unit/test_studio.py`.

## Authoring contract

Use the same functions from `yuktara.ui`, `yuktara.ui.compose`,
`yuktara.ui.material3`, `component` and named imports from `yuktara`.
A screen can return composed content or emit it in a container scope.
Application code needs no manual build step.

```python
from yuktara.ui import Arrangement, Button, Checkbox, Column, Icon, Modifier, Text, TextField
from yuktara.ui.lifecycle import composable, remember_state

@composable
def Profile(save):
    name = remember_state("")
    alerts = remember_state(False)
    with Column(verticalArrangement=Arrangement.spacedBy("12dp"), modifier=Modifier().padding("16dp")):
        TextField(name.value, lambda v: setattr(name, "value", v), label="Name")
        Checkbox(alerts.value, lambda v: setattr(alerts, "value", v), label="Alerts")
        Button(
            lambda: save(name.value, alerts.value),
            enabled=bool(name.value.strip()),
            content=lambda: (Icon("check"), Text("Save")),
        )
```

| Family | Primary arguments and responsibilities |
|---|---|
| Buttons, chips and icon actions | Action first, a string for simple labels, or a slot for composed content. Use named styles, explicit icon descriptions and zero-argument activation. |
| Toggles, sliders, fields, pickers | Value or checked state followed by a typed change callback. Keep field editing options and decorations in separate typed objects. |
| Navigation, tabs and choices | Items, selection and selection callback. Preserve destination identity across updates. |
| Layout, cards and surfaces | Positional children, a content slot or a scope. Use content padding for internal insets. Apply outer layout through Modifier. |
| App bars, scaffolds and overlays | Named slots own their children. Isolate emission, preserve focus and dismiss once. |
| Lists, rows and grids | Separate eager items from deferred item builders. Preserve virtualization, overscan and keys. |
| Text, images, icons, canvas and feedback | Primary data first. Preserve text scaling, decorative icon semantics, progress state and drawing callbacks. |

## Delivery sequence and release gates

1. **Baseline and sizing.** Fix exact text measurement caching. Remove direct
   dimensions and flex from constructors. Resolve numeric dimensions for
   composite children before wrapping. Check modifier order, percentages,
   minimum touch bounds and Python/Rust layout equivalence.
2. **One public catalog.** Replace class exports and arbitrary forwarding with
   explicit functions. Expose modifier, key and theme as keyword-only options.
   Replace disabled with enabled. Verify namespace identity, signature shape,
   construction, one modifier pass and layout for every public name.
3. **Actions and slots.** Implement focused filled, tonal, outlined, elevated,
   text, icon, toggle and floating actions. Keep loading in content. Test
   string and slot exclusivity, conditional content, disabled activation,
   accessibility, interaction state and recomposition. Verify empty scopes
   and failed slot cleanup.
4. **Consumers.** Migrate starter applications, mobile screen capture, guides,
   gallery snippets and tests together. Keep low-level renderer demonstrations
   explicitly separate. Run snippets, examples and the complete unit suite.
5. **Controlled state and identity.** Verify that rejected changes leave every
   controlled value unchanged. Exercise IME, focus, selection, external resets,
   keyed reorder and removal, navigation restore, effect disposal and rollback.
6. **Visual and native validation.** Compare light/dark, high contrast,
   disabled, loading, focus, error and large-text states at narrow and wide
   sizes. Pair screenshots with keyboard, pointer and semantics assertions.
   Exercise native mobile export, desktop SDL, renderer fallbacks and Rust
   acceleration. Record unsupported combinations and skipped fixtures.
7. **Performance and release.** Capture per-frame build, measure, render and
   allocation measurements on a named machine, with warmup and p50/p95/p99
   for fixed scenes. Treat the 1 ms engine target as unverified until measured.
   Publish supported targets and migration examples with the breaking release.

## Migration checklist

| Previous form | New form |
|---|---|
| `Button(Text("Save"), on_click=handler)` | `Button(save, "Save")` where save accepts no event |
| `variant="outline"` | `OutlinedButton(save, "Save")` |
| `loading=True` | Disable the action and emit a progress indicator in content |
| Destructive button role | `ButtonDefaults.button_colors(container_color=theme.danger, content_color=theme.on_danger)` |
| Icon and label positional arguments | `IconButton(close, "x", content_description="Close")` |
| `disabled=busy` | `enabled=not busy` |
| `on_change` | `on_value_change`, `on_checked_change` or the documented selection callback |
| `width`, `height`, `flex` | `Modifier().width(...)`, `.height(...)`, `.weight(...)` |
| SegmentedControl | Use SegmentedButton for single or multiple selection. |
| LoadingButton or ToggleButton | Use Button with a progress slot or IconToggleButton with hoisted state. |
| BackButton, CloseButton, ExpandButton, MediaButton or OverflowButton | Use IconButton with an explicit content_description. |
| LinkButton | Use TextButton with a text or icon slot. |
| Old Button full_width | `.weight(1)` preserves its old allocation. Use `.fillMaxWidth()` for a full parent width. |
| Box decoration | `modifier=Modifier().background(color, radius=8)` |
| Text weight | `font_weight="semibold"` sets the type weight. `Modifier().weight(1)` allocates layout space. |
| Field styling and edit behavior | Pass `FieldDecoration` and `TextFieldOptions` to the field. |
| Internal imports under `component.*` | Import public widgets from `yuktara.ui`. Framework code uses `components` directly. |
| `child=`, `children=` | `content=`, positional children or a container scope |
| `widget.build()` | Return the public composable result directly |
