# Yuktara UI declarative API audit and delivery plan

**Historical baseline.** The [combined upgrade plan](UI_UPGRADE_PLAN.md)
supersedes this audit's proposed signatures, compatibility policy and rollout.
The original counts and failure probes below describe the pre-migration tree.
See the [current inventory](DECLARATIVE_WIDGET_INVENTORY.md) for the live API.

## Scope and evidence

The original inventory covered every name in `yuktara.ui.material3.__all__`. It comes from Python signature inspection of the current checkout, including uncommitted edits. The review also scanned all 11 Python examples, traced representative composition, input, layout and host paths, and ran the unit suite. The internal `components` package exports 378 names including helpers. That count is not a widget or readiness count. Internal controls, individual native targets and all visual states have not been individually exercised.

The [current specification](API_SPECIFICATION.md) describes the replacement API. The earlier recommendation to preserve class constructors was superseded by the breaking migration.

### Reproduced failures

Use the following probe with the project installed. Substitute one expression at a time for the body of the column and call `Probe()`.

```python
import yuktara.ui.compose as ui
from yuktara.ui.lifecycle import composable

@composable
def Probe():
    with ui.Column():
        ui.AlertDialog(title="X", content=ui.Text("body"))
```

| Priority | Expression | Observed | Acceptance test |
|---|---|---|---|
| P0 | `ui.Button(ui.Text("Save"))` | Raises `Button.content must be a Text component`. Functional Text already emitted a node. | One button, one accessible label, one click, no sibling label. Preserve the existing styled Text contract. |
| P0 | `ui.AlertDialog(title="X", content=ui.Text("body"))` | Outer children have kinds `['text', 'column']`. The body escapes the dialog. | Exactly one outer child. Body appears once inside it, including after recomposition. |
| P0 | `ui.Column(ui.Row())` | Materialization rejects `_ContainerScope`. | Empty Row works alone, nested, and as a context manager. An empty filtered list is valid. |

In `src/yuktara/ui/compose.py`, Text builds immediately, Button requires a component, and generic wrappers pass no adopted children to `_emit`. The collector in `src/reactivity/_composition.py` already supports `consumed`. Row and Column use it for positional children. Extend that mechanism to declared slots. Avoid treating every callback or list as UI content. A lazy item builder must stay lazy.

### Other findings

| Priority | Area | Evidence and consequence |
|---|---|---|
| P0 | Measurement | `src/layout/engine.py::_measure_text` rounds width to two decimals and omits resolved font path from its cache key. The existing test observes one measurement for widths 100.001 and 100.004 followed by a font change. Incorrect reuse can change wrapping. |
| P1 | State ownership | `Checkbox` in `selection.py`, selection in `button.py` and editing in `text_input.py` mutate instance values before notifying callers. A caller rejecting an edit needs predictable display and semantics even when no state change triggers recomposition. |
| P1 | Type information | 63 of 77 functional wrappers use generic forwarding. All 77 class constructors declare key and theme. Only 74 explicitly declare modifier. DateRangePicker and both lazy grids accept dynamic options via `_catalog.py`. Test modifier behavior as well as signature presence. |
| P1 | Interaction | 33 constructors declare disabled, five declare enabled, and Button accepts both. Its inactive condition also includes loading. 21 expose on_change, while selection and click callbacks have different meanings. Document argument types, event order and disabled behavior by family. |
| P1 | Public usage | All 11 examples import at least one internal module. Eight contain a combined 100 explicit `.build()` calls. Galleries and custom layout exercises need separate expectations from starter apps. The composition guide imports `compose.state` and denies multi-state transactions even though `yuktara.ui.lifecycle.snapshot_transaction` exports commit and rollback behavior. |
| P1 | Coverage | `test_compose_api.py` verifies catalog inclusion and callability and exercises Badge, but those checks miss the failures above. Module-level skips in `test_window_chrome.py` and `test_yuktara_namespaces.py` hide unrelated tests when `examples.borderless_design` is absent. |
| P2 | Visual and platform consistency | `_component_base.py` wraps builds for modifiers and mobile capture. `_base.py` supplies text defaults, while individual widgets also set sizes and colors. Check final bounds, contrast, focus and semantics across hosts before consolidating defaults. No visual parity claim is made here. |

Baseline from `python -m pytest tests/unit -q --disable-warnings --tb=line` was **430 passed, 1 failed, 2 skipped**. The failure was `tests/unit/test_units_api.py::test_layout_text_cache_keys_full_font_configuration_and_exact_width`. Both skips reference the missing example above.

## Resolution

The current public API replaces the class constructors in the original audit.
Use the [component guide](../guides/components.md) for runnable examples.
The [combined plan](UI_UPGRADE_PLAN.md) retains the state, native validation
and performance work and records the changes that superseded the proposals.
