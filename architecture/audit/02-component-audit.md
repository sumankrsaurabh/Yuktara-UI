# Component audit

## Inventory method

The complete `src/component` package was inventoried by module and class declaration. It contains 45 Python files and approximately 8,667 lines in the inspected tree. The table groups every component family; similarly named classes are not assumed equivalent.

| Family | Implementations inspected | Verified assessment |
|---|---|---|
| Foundation/display | `display.py`: `Text`, `Label`, rich/text scale variants, `Icon`, `Divider`, `Box`, `Center`, `Avatar`, `Image`, `AsyncImage`, `AspectRatio` | Broad primitives; `_as_node` silently converts unknown values to text. |
| Containers | `containers.py`: `Container`, `Spacer`, `FlowRow`, `FlowColumn`, `Grid`, `Row`, `Column`, `Stack`; `panes.py`: `SplitPane` | Useful coverage; child/content/children conventions and sizing defaults vary. |
| Buttons | `button.py`: `Button`, `IconButton`, `ToggleButton`, `SplitButton`, FAB, loading/link/media/close/back/overflow/expand variants, `ButtonGroup` | Rich surface; needs one shared state, semantics, and recipe contract. |
| Text/forms | `text_input.py`: text, area, secure/search/number/email/phone/URL/date/OTP/code; `forms.py` helpers | Breadth is high; validation, focus, IME, error, and labels need conformance tests. |
| Selection | `selection.py`: checkbox, switch, segmented, radio, slider, chips, rating, volume/brightness, selectable card/group | Strong breadth; keyboard, pointer, semantics, and disabled behavior need matrices. |
| Surfaces | `surfaces.py`: surface/cards/list tile/app bar/elevated/outlined/glass/profile/media/product/action/expandable/chart/disclosure | Visual hierarchy is broad but overlaps catalog roles. |
| Navigation/tabs | `navigation.py` and `tabs.py` | Needs one model for selection, focus, routing, semantics, and responsive adaptation. |
| Overlays | `overlays.py` dialogs/sheets/snackbar/toast/tooltip/popover/context/spotlight; `overlay_manager.py` | Focus trap, escape, dismissal, and accessibility need integration tests. |
| Data views | progress/badge/skeleton/scroll/accordion/table/tree/list/carousel modules | Several overlapping ownership and virtualization boundaries. |
| Media/charts | `media.py`, `charts.py` | Capability breadth exceeds current native and visual evidence. |
| Adaptive/lazy | `adaptive.py`, `lazy.py` | Important foundation; virtualization and cache behavior need measurement. |
| Patterns/pickers/activity | patterns, pickers, activity, dropdown, extended, motion modules | Should be layered above stable primitives, not define new core contracts. |

## Public API consistency

The package initializer uses star imports and aliases such as `ListItem=ListTile`, `SegmentedButton=SegmentedControl`, `BasicTextField=TextField`, `LazyGrid=LazyVerticalGrid`, and `NavigationHost=NavigationScaffold`. This preserves compatibility but makes ownership and deprecation difficult.

`component._component_base.Component` is widget configuration with `theme`, `key`, and `modifier`; `reactivity.component.Component` is lifecycle/reconciliation. The distinction is valid, but identical public names are a high-risk developer-experience issue.

`CatalogComponent` accepts broad keyword arguments and renders by role. Generated catalog names therefore do not necessarily represent specialized behavior.

## Issue register

### CMP-001 — P1 — duplicated component ownership

- **Affected files:** [component/_component_base.py](../../src/component/_component_base.py), [reactivity/component.py](../../src/reactivity/component.py), [component/__init__.py](../../src/component/__init__.py).
- **Current behavior:** two unrelated classes are named `Component`.
- **Why problematic:** imports, documentation, typing, and extension code can select the wrong abstraction.
- **Recommended solution:** reserve one public `Component` meaning and give the other explicit lifecycle/widget naming with a migration alias.
- **Dependencies:** API inventory, deprecation policy, compatibility tests.
- **Acceptance criteria:** every supported import resolves to one documented ownership model.
- **Testing requirements:** import compatibility, type-check examples, lifecycle and widget tests.

### CMP-002 — P1 — catalog shells overstate specialization

- **Affected files:** [component/_catalog.py](../../src/component/_catalog.py), [component/__init__.py](../../src/component/__init__.py), catalog modules.
- **Current behavior:** role-driven generic rendering and dynamic types provide many named components.
- **Why problematic:** developers infer interaction, semantics, validation, and visual guarantees that a role shell may not provide.
- **Recommended solution:** mark catalog APIs provisional and require a conformance checklist before promotion.
- **Dependencies:** component contract and token recipes.
- **Acceptance criteria:** each stable component has a defined state/layout/semantics contract.
- **Testing requirements:** API inventory, conformance tests, semantics snapshots.

### CMP-003 — P1 — composition values can fail silently

- **Affected files:** [component/display.py](../../src/component/display.py), `_as_node`.
- **Current behavior:** values without `build()` become `Text(str(value))`.
- **Why problematic:** misspelled or unsupported children become visible UI instead of deterministic errors.
- **Recommended solution:** accept only supported nodes/buildables/explicit text/`None`; raise an error with component path.
- **Dependencies:** compatibility decision and error model.
- **Acceptance criteria:** invalid children fail at composition; explicit text remains supported.
- **Testing requirements:** invalid-child and error-message tests.

### CMP-004 — P2 — component conformance is not centralized

- **Affected files:** all [component modules](../../src/component).
- **Current behavior:** constructor fields, slots, callback names, defaults, and modifier handling vary.
- **Why problematic:** developers learn component-specific rules and fixes do not propagate consistently.
- **Recommended solution:** define one contract for immutable configuration, key, modifier, slots, controlled state, semantics, enabled/focusable policy, and token recipe.
- **Dependencies:** node split and token consolidation.
- **Acceptance criteria:** representative components from every family pass the same contract suite.
- **Testing requirements:** signature, layout, semantics, state, and theme matrices.

