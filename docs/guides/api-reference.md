# Public API map

This reference lists the canonical public owners. Pre-publication aliases and
compatibility facades have been removed.

| API | Canonical owner | Status |
|---|---|---|
| `run_app` | `compose.application` | Experimental desktop entry point |
| `DesktopApp`, `NativeRuntime` | `compose.runtime` | Experimental host/runtime |
| `Activity`, `ComponentActivity` | `compose.activity` | Experimental desktop lifecycle |
| `ViewModel`, `ViewModelStore`, `ViewModelProvider` | `compose.lifecycle` | Experimental |
| `NavController`, `NavHost`, `NavBackStackEntry` | `compose.navigation` | Experimental |
| `SavedStateHandle` | `compose.saved_state` | Experimental in-memory snapshots |
| `State`, `DerivedState`, effects, `remember`, `composable` | `compose.state` | Experimental |
| Widget configuration base | `component.WidgetComponent` | Experimental |
| Mounted lifecycle/reconciliation base | `reactivity.ComponentInstance` | Experimental |
| `Modifier` | `compose.modifier` | Experimental; supported operations listed in the [modifier guide](modifiers.md) |
| Widget components | `component` and `component.*` | Mixed; generated shells are listed in the audit |
| `LayoutNode`, constraints, geometry | `layout` | Backend-neutral foundation |
| Render protocols and painter | `rendering` | Experimental backend contract |
| SDL3 and platform adapters | `integrations` | Platform-dependent |

The [API specification](../architecture/API_SPECIFICATION.md) and
[Phase 1 audit](../architecture/PHASE_1_AUDIT.md) provide catalog and
implementation details. Names in this table are not a claim of stable release
guarantees.
