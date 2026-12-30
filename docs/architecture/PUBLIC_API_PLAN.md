# Yuktara UI public API plan

For current implementation status and the breaking migration, see the
[combined declarative UI upgrade plan](UI_UPGRADE_PLAN.md).

**Status:** Historical implementation plan; canonical API cleanup accepted
before publication on 2026-12-16. This document records original proposals;
compatibility-retention proposals below are superseded. Only canonical names
and import paths are supported, and removed legacy surfaces will not return.
**Baseline:** current `3.3.0.dev0` source and public imports.

This plan defines a Compose-inspired authoring API for Yuktara's native Python
UI framework. It uses composable Python functions, observable state, immutable
modifiers, explicit themes, and content slots. The framework continues to
build retained `LayoutNode` trees, lay them out with its existing engine, and
render through its native host. “Compose-inspired” describes the programming
model; it does not promise Android Compose compatibility.

## Goals

- Make the normal application path easy to find and consistent: compose
  widgets from `yuktara.ui` and pass the root to `AppWindow.set_content`.
- Give state, identity, keys, effects, modifier order, themes, and content
  ownership precise behavior that users can rely on.
- Keep ordinary Python typing, callables, exceptions, and debugging usable.
- Keep backend-neutral UI contracts separate from SDL3 and Skia adapters.
- Export only the Material 3 widget catalog from the application-facing
  `component` and `yuktara` packages; keep implementation modules internal.

## Non-goals

- Replacing the retained layout engine, Skia, or SDL3.
- Requiring a builder DSL, custom syntax, global theme, or application wrapper.
- Claiming that every catalog name is a fully implemented specialized widget.
- Exposing Android APIs or guaranteeing source compatibility with Jetpack
  Compose.

## Authoring shape

The intended end state is ordinary Python functions and explicit imports:

```python
from yuktara import NativeTheme
from yuktara.ui import Arrangement, Button, Column, Text
from yuktara.ui.lifecycle import remember_state
from yuktara.ui.window import AppWindow, set_content
from compose.state import composable


@composable
def Counter():
    count = remember_state(0)
    return Column(
        content=(
            Text(f"Count: {count.value}", role="headline"),
            Button(lambda: count.update(lambda n: n + 1), "Increment"),
        ),
        verticalArrangement=Arrangement.spacedBy("12dp"),
    )


window = AppWindow(title="Counter", theme=NativeTheme.light())
set_content(window, Counter)
window.run()
```

Nested `@composable` calls now retain scopes by parent, call site, and optional
key. The object DSL (`compose.dsl.Composable` and `UI`) remains supported and
uses the same `RecomposeScope` and `remember` implementation. Identity and
cleanup behavior remain subject to focused compatibility coverage before being
called stable.

## Public ownership and import map

Import application widgets from the curated `component` or `yuktara` surface.
Use framework implementation packages only when working on Yuktara itself;
they are not supported application imports.

| Public concern | Canonical owner | Contract |
|---|---|---|
| Application entry | `yuktara.ui.window.AppWindow` / `set_content` | High-level window host; root UI is built from supported widget instances. |
| Activity owner | `compose.activity.Activity` / `ComponentActivity` | Optional class-based desktop window owner with lifecycle callbacks and an activity-scoped ViewModel store. |
| ViewModels and lifecycle | `compose.lifecycle` / `compose.viewmodel` | `ViewModel`, typed store/provider, owner protocols, and host lifecycle events; models clear when their activity is destroyed. |
| Navigation | `compose.navigation` | Explicit route builders, observable back stack, destination lifecycle, and destination-scoped models. |
| Saved state | `compose.saved_state` | Validated serializable state handles and caller-managed activity/navigation snapshots. |
| Window host | `compose.runtime.DesktopApp` | Configurable SDL3/renderer host used by `run_app`. |
| Runtime engine | `compose.runtime.NativeRuntime` | Lower-level layout, dispatch, rendering, and lifecycle API. |
| Composable functions and state | `compose.state` / `reactivity.state` | Composition-facing state and functions; implementation ownership may move without removing existing imports. |
| Material 3 widgets | `yuktara.ui` / `yuktara.ui.material3` | Curated app-facing widget catalog; low-level layout and renderer types are not re-exported. |
| Runtime component lifecycle | `reactivity.ComponentInstance` | Canonical lifecycle wrapper name; no `Component` alias is exported. |
| Modifiers | `compose.modifier.Modifier` | Immutable, ordered decoration of a component's outer node. |
| Native theme | `core.theme.NativeTheme` and `compose.composition_local.LocalTheme` | Explicit native styling and scoped theme lookup. |
| Geometry and layout | Internal `layout` package | Backend-neutral nodes and geometry used by widget implementations. |
| Rendering contracts | Internal `rendering` package | Backend protocol, capabilities, painter, and concrete Skia implementation. |
| Platform integration | Internal `integrations` package | SDL3, event, clipboard, dialog, and platform adapters. |

Widget construction and runtime lifecycle remain separate concerns; neither
the internal widget base nor the runtime lifecycle wrapper is exported from
the app-facing component catalog.

## Core behavioral contracts

### Composition identity and keys

- A composition is a tree of scopes. A nested composable scope is identified
  by its parent scope, stable Python call site, and optional explicit key.
- Recomposition at the same identity retains that scope's remembered slots.
- Reordering keyed siblings preserves state by key; inserting an unkeyed item
  follows documented positional identity for that sibling group.
- Changing a key creates a new identity. Removing a scope disposes its slots
  and effects exactly once.
- Duplicate sibling keys fail clearly in development instead of silently
  transferring state.
- Root builders passed to `run_app` retain their current callable contract.

These semantics require a composition context and deterministic bookkeeping.
Do not promise them until tests cover nested calls, conditional insertion and
removal, keyed reorder, changed keys, exceptions, and disposal.

### State and recomposition

- `State[T]` is observable; reads in a composing scope subscribe that scope.
- `mutable_state_of(value)` creates mutable observable state. Equality policy
  controls whether an assignment schedules work; the default suppresses equal
  values.
- `remember(factory, *keys)` stores one value per composition slot and key
  tuple. Key changes replace the value and dispose it only when it participates
  in a documented disposable contract.
- State mutation may occur from worker threads, but UI composition and tree
  mutation run on the runtime owner thread through its scheduler.
- A batch groups notifications into one scheduled recomposition pass; it does
  not promise transactional multi-state snapshots unless separately designed.
- `derived_state_of(calculation)` tracks the states read by its calculation,
  refreshes when those inputs change, and is read-only. Inside composition it is
  remembered and disposed with the scope; outside composition the caller owns
  the returned `DerivedState` and must call `close()` when finished.
- Snapshot transactions remain a future addition, not implied by these
  contracts.

`State` and its `MutableState` alias, `mutable_state_of`, `derived_state_of`,
`remember`, and the owner-thread scheduler form the current state API. Snapshot
transactions are not implemented and must not be implied by ordinary state
updates.

### Lifecycle effects

Scope-owned effects are implemented behind `compose.state`; their behavior
still needs focused cleanup and exception coverage before being called stable.

- `side_effect(callback)` runs after a successful composition commit.
- `disposable_effect(*keys, effect=...)` runs after commit, returns or registers
  cleanup, restarts when keys change, and cleans up when its scope is removed.
- Failed composition does not publish effects from the failed pass. Cleanup
  errors are surfaced through a defined runtime error path and do not prevent
  remaining cleanup callbacks from running.

`launched_effect(*keys, effect=..., on_error=...)` starts an awaitable after
commit on a dedicated daemon event-loop thread. Key changes and scope disposal
request task cancellation; cancellation is cooperative. Errors go to
`on_error` or asyncio's standard loop exception handler; `on_error` runs on the
effect thread and should dispatch UI changes through the runtime's main
dispatcher. Do not add effect APIs to widget constructors or imply that
`remember` disposes arbitrary values.

### Components, slots, and children

- A widget owns immutable-ish configuration and produces a `LayoutNode` from
  `build()`; runtime subscriptions and mount/unmount resources belong to the
  composition/runtime layer.
- `LayoutNode` and a Yuktara widget are the supported child values. Arbitrary
  Python values are not silently stringified; use `Label`/`Text` explicitly.
- Singular regions use `content`; plural regions use `children`; semantic
  regions such as `header`, `footer`, and `actions` are named.
- Composition lambdas/slot callables are accepted only when evaluated inside
  a valid composition scope with a defined identity. Until then, keep current
  eager child construction behavior.
- The supported constructor forms are documented per component; removed
  compatibility aliases and forwarding modules are not part of the API.

### Modifier

`Modifier` is an immutable chain. Each operation returns a new chain, and
operations apply in declaration order to the component's outer node. Layout,
drawing, interaction, and semantics operations must each have a defined
place in that order. Padding remains a layout wrapper; it must not be
implemented as an invisible drawing-only inset.

New or migrated widgets accept `modifier: Modifier | None` as a keyword-only
argument and apply it consistently after their default style is built. Add
operations only when layout/draw/input semantics exist and are covered by
component-level conformance checks. Existing support is uneven, so no blanket
claim of modifier support is made for the entire current catalog.

`Modifier.align()` is implemented for the existing parent cross-axis alignment
contract. Component builds now apply their configured modifier at the outer
node as a base-class contract; migrated components that already apply it
explicitly are protected from double application. `offset`, transforms, and
pointer-input modifiers remain planned because the layout and renderer
contracts do not yet define their behavior.

### Theme and locals

- `NativeTheme` is the canonical native theme and the default can be resolved
  from `LocalTheme`.
- Apps and components may receive an explicit theme; nested providers shadow
  the value for their composition subtree and restore the parent afterward.
- No new native widget reads process-global theme state.
- Only `NativeTheme` and scoped `LocalTheme` are supported. The old global
  theme bundle and listener APIs were removed before publication.

### Application, runtime, and rendering

`run_app` remains the one normal high-level entry point. It accepts the
existing root-builder call pattern and owns setup/teardown through
`DesktopApp`. `DesktopApp` owns window and renderer hosting;
`NativeRuntime` owns the lower-level UI lifecycle. No new mandatory
`application().run()` builder is planned.

For class-based apps, `Activity` (also exported as `ComponentActivity`) owns
one `DesktopApp`, a `LifecycleRegistry`, and a `ViewModelStore`. Its lifecycle
follows the desktop host: create before opening, start/resume when the runtime
starts, pause/resume on window focus changes, then stop/destroy during teardown.
`ViewModelProvider.get(ModelType)` retains one model per activity store key;
`ViewModel.on_cleared()` runs once when replaced or when the activity is
destroyed. `Activity.build()` or `set_content()` supplies the root builder.
This is a Python desktop lifecycle API with familiar Compose/Android concepts,
not an Android `Activity` implementation or saved-state/configuration-change
contract. `run_app` remains the concise function-based entry point.

`NavController` owns a stack of `NavBackStackEntry` values. `NavHost` composes
the active route from an explicit route-to-screen mapping. Each entry owns its
own lifecycle, `ViewModelStore`, and `SavedStateHandle`; the Activity remains
the owner of the controller itself. `view_model()` resolves from the current
owner, `saved_state_view_model()` passes the current handle to a model factory,
and `current_nav_controller()` exposes the active host to a screen. Popped
entries are destroyed and their models are cleared. Controller snapshots can
be restored through an Activity `SavedStateHandle`; disk persistence remains
the application's responsibility.

`RenderBackend` remains the painter/runtime boundary and Skia remains the
default. Optional capabilities (measurement, resize, shaped text, images,
effects) should be explicit injectable contracts. SDL3 window/event ownership
stays in integrations. Headless fake backends remain possible.

### Events, semantics, and accessibility

Input handlers receive normalized framework event objects, not raw SDL event
structures. Widget semantics remain backend-neutral data on the retained tree.
The semantic tree and keyboard/focus model are public foundations; native OS
accessibility providers are separate platform adapters and are not implied by
semantic metadata alone.

## API status vocabulary

Every API reference and example should distinguish:

- **Stable:** behavior is documented, implemented, and covered by compatibility
  tests for supported imports and semantics.
- **Experimental:** implemented and usable, with behavior or platform support
  subject to change; label it at the API and docs entry point.
- **Planned:** contract is described but no implementation guarantee exists.
- **Catalog shell:** generated generic component surface without the specialized
  behavior suggested by its name.

Do not use catalog membership or successful construction as evidence of
specialized behavior. The Phase 1 audit is the source inventory for current
shells and duplicate/alias risks.

## Migration plan and gates

### Phase A: publish and inventory

- [x] Publish this contract and link it from the README and architecture docs.
- Maintain an import inventory for documented examples and currently tested
  public names; preserve existing import paths.
- [x] Annotate the component catalog as specialized, adapter, or shell.
- Decide versioning policy separately; keep `3.3.0.dev0` unchanged here.

### Phase B: stabilize composition core

- [x] Implement nested call-site/key identity and deterministic scope disposal
  behind the existing `compose.state`/`reactivity.state` imports.
- [x] Keep the object DSL on the same scope and remember implementation without
  removing its import path.
- Characterize state threading, batching, exceptions, and owner-thread rules.
- [x] Implement dependency-tracked derived state with scope cleanup.
- [x] Implement launched effects with cooperative cancellation and explicit
  error delivery.

### Phase C: converge component and modifier contracts

- [x] Expose `ComponentInstance` as the sole lifecycle owner name and remove
  the ambiguous short-name alias.
- [x] Apply modifiers consistently at the component base build boundary while
  preserving explicit applications without duplication.
- Add modifier conformance coverage for representative foundation, layout,
  and interactive widgets.
- Standardize slots for new/migrated APIs; adapt old constructor forms.
- Replace catalog shells family by family with real behavior and semantic
  tests. Generated classes now record their declaring module; preserve module
  exports and constructor compatibility during each specialized replacement.
  The first migrated collection family includes grid/gallery, image carousel,
  selectable list item, table structure, and chart plot/support primitives.

### Phase D: formalize runtime capabilities

- [x] Inject text measurement and formalize text-measurement/resize renderer
  capabilities.
- Preserve the Skia default and current explicit GPU option.
- Keep OS-specific behavior in adapters and use fake backends for pure tests.

### Phase E: document and release

- [x] Add user-facing guides for composition/state, components/catalogs,
  modifiers, lifecycle/navigation, rendering, themes, layout, events/semantics,
  and the canonical API map. These describe experimental status and native
  validation limits.
- Add pure-Python API/behavior coverage and a separately provisioned native
  integration lane for SDL3/Skia/platform behavior.
- Publish migration notes and only propose deprecations after tested adapters
  and examples exist. Any removal requires separate major-release approval.

## Required documentation set

Once the corresponding contracts are implemented, maintain these user-facing
guides under `docs/`:

1. Getting started and platform/dependency setup.
2. Composables, state, identity, keys, and lifecycle effects.
3. Components, content slots, and catalog status.
4. Modifier behavior and ordering.
5. Themes, composition locals, typography, and design tokens.
6. Layout, constraints, scrolling, and responsive behavior.
7. Events, focus, semantics, and accessibility support by platform.
8. Rendering backends, capabilities, and native runtime lifecycle.
9. API reference generated from canonical public modules.
10. Migration and compatibility policy.

Do not document planned APIs as working examples until their gates pass. The
existing README, architecture audit, API specification, ADRs, compatibility
plan, and development log remain the baseline documents; update them together
when a contract changes.

## Acceptance criteria

The public API is ready to call stable when a user can determine from the docs
and source:

1. Which canonical import path owns each concept.
2. How state survives recomposition, keyed reorder, and conditional removal.
3. When effects start, restart, cancel, and clean up.
4. How modifiers compose and which components apply them.
5. How themes are provided through `NativeTheme` and `LocalTheme`.
6. Which controls are implemented, adapters, experimental, or shells.
7. Which renderer/platform features are available and what native validation
   covers.

Each guarantee must have focused tests and a runnable documented example.
Canonical API tests must pass before publication. The
proposal itself changes no runtime behavior and does not select a release
version.
