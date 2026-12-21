# Implementation status

## Native mobile preview

Mobile work has resumed. The current Android and iOS builders compile the
[portable example](../../examples/portable.py) into native controls. The
[mobile guide](../../README.md#native-mobile-preview) lists the supported subset.

- On a physical V2338 running Android 16 and an Android emulator, the native
  debug APK installed and launched. The [device smoke test](../../scripts/smoke_android.py)
  verified the counter, switch, checkbox, text entry and live text binding.
- The APK contains Android widgets and a screen description without a WebView
  or browser runtime. The local Python suite passed 145 tests. Chrome retained
  touch, keyboard, editing and high-DPI behavior in the shared example.
- The generated iOS project and wheel contents were checked on Windows.
  Xcode compilation and iOS device checks remain open. The mobile compiler
  supports a single declarative screen and portable actions. It does not run
  arbitrary Python callbacks or the complete gallery on the phone.

See the [remaining delivery plan](13-remaining-work.md) for the newer local
baseline, reproduced bugs, platform work and release checks. The linked
[component checklist](13-component-checklist.csv) covers all 310 gallery exports.

## Local fix verification, 17 December 2026

- All four phase 1 regressions have automated coverage. Numeric commits validate
  the whole replacement. Shift selection keeps its anchor across graphemes.
  The queue advances in filtered order and preserves drafts. A desktop file
  lock and browser Web Locks serialize read, merge and write operations.
- Windows/Python 3.15.2 passed 142 tests, compileall, Ruff and staged mypy.
  Tests cover simultaneous desktop processes, interrupted writes, malformed
  files, dirty deletion, review conflicts, sorted queues, SDL event-buffer
  lifetime, IME replacement, read-only selection and password semantics.
- The Windows SDL3 + Skia smoke exercised selection and numeric replacement
  through injected SDL events. Chrome exercised selection and replacement,
  two-tab merges, conflict recovery and reload. Physical IME testing remains open.
- The component package explicitly lists its exports. All 367 existing public
  names retained their original objects. The 310 gallery widgets form a subset.
  Dependency resolution now pins Hypothesis separately on Python 3.10 and
  includes Cocoa. The offline lock check passed.
- Outstanding gates include a clean-install CI matrix, real macOS and Linux
  window checks, browser coverage beyond Chrome, native accessibility providers,
  component contract reviews and performance baselines.

This status records what has been implemented from the audit plan and which
exit gates still need work. “Local pass” means the current Windows/Python 3.15
workspace only; it is not a cross-platform CI or native certification claim.

| Work package | Status | Remaining exit gates |
| --- | --- | --- |
| WP-00 Validation baseline | Partial | Obtain a clean-checkout green CI artifact across the declared matrix; add lock-file/reproducibility policy and native, visual, and performance lanes. |
| WP-01 Public API ownership | Partial | Define stable/provisional status for the explicit exports and complete the non-widget ownership inventory. Pre-publication compatibility aliases and forwarding modules have been removed. |
| WP-02 Composition identity | Partial | Cover conditional slot insertion and remaining identity paths; preserve rollback semantics through nested composition failures. |
| WP-03 Effects and lifecycle | Partial | Add Activity stop/resume suspension policy and longer shutdown/task-leak stress coverage; cancellation remains cooperative. |
| WP-04 Node/layout model | Partial | Move declarative configuration out of `LayoutNode`; verify geometry/runtime ownership and migrate internal callers from transitional node-level accessors. `Modifier.offset()` now preserves the original parent slot while shifting child layout and hit testing. |
| WP-05 Component contracts | Partial | Add shared conformance coverage for foundational families, slots, and states. Public export inspection found 107 classes inheriting `CatalogComponent`. Audit each role and replace generic shells where specialized behavior is promised. |
| WP-06 Theme/tokens | Partial | Color tokens now export/import as versioned JSON. Eliminate duplicate metric ownership, define density/platform transforms, and add broad high-contrast and visual-state snapshots. |
| WP-07 Input/accessibility | Partial | Drag capture, pointer cancellation, double-click and long-press dispatch are implemented. General event propagation, IME/platform tests, and native UIA, NSAccessibility, and AT-SPI providers remain open. |
| WP-08 Runtime performance | Partial | All four lazy list/grid orientations virtualize item-builder collections with fixed extents and overscan. Implement composition/layout/paint invalidation classes, dirty regions, safe caches, and measured budgets. |
| WP-09 Testing/docs/tooling | Partial | Add fake-backend goldens, property tests, per-platform native smoke, and executable CI coverage for all documented examples. |
| WP-10 Production readiness | Blocked | Depends on prior correctness, native, accessibility, performance, release, and support-matrix gates. |

## Earlier local evidence

- 99 tests pass on Windows/Python 3.15 with Skia installed.
- `compileall` passes for `src`, `tests`, and `examples`.
- Ruff passes for `src`, `tests`, and `examples`.
- Staged mypy passes for 17 modules.
- `examples/custom_layout.py` runs, and an isolated wheel build succeeds.
- The Windows SDL3 gallery window completed a three-frame launch. All eight
  gallery pages rendered with Skia. Chrome ran the Pyodide/Canvas gallery
  through navigation, form editing and dark mode. The portable example
  passed browser touch, keyboard and high-DPI resize checks.
- The GitHub matrix has not run in this work session. macOS and Linux
  window testing, visual goldens, performance budgets and desktop accessibility
  provider validation remain open.

## Vision implementation update

- Replaced all 15 generated gesture entries and the swipeable and reorderable
  list entries with concrete controls. Dispatcher tests cover nested scroll
  handling, cancellation, removal during drag, keyboard navigation, and
  pointer activation. Gallery tests build and lay out each gesture preview.
  Pinch zoom, animated snapping, and native device checks remain open.

- Added viewport-based lazy item builders for vertical/horizontal lists and
  both grid orientations; sequence-based inputs remain eager. Tests cover
  visible item limits, overscan, scroll offsets, and bounded viewports.
- Added versioned JSON import/export for all semantic color roles in
  `ColorTheme`. Typography and layout metrics remain outside this color-token
  format.
- Added `Modifier.offset()` and `Modifier.pointer_input()`; normalized pointer
  dispatch now supports double-click and clock-testable long-press callbacks.
- Searchable dropdowns support keyboard and pointer selection, filtering,
  empty results, Escape, and focus restoration. Arrow navigation reaches
  virtualized rows beyond the initial viewport.
- Replaced the `DataGrid` alias with a fixed-header grid with virtualized
  rows, sortable columns, and selection by source index.
- Deferred item builders retain scoped providers. Lazy collections use
  measured children when their cross axis is unconstrained.
- Added `Modifier.scrollable()` for one or both axes and
  `Modifier.foreground()` for text in the built subtree.
- The gallery, navigation, and weather examples pass import checks.
  The experimental web target packages a single Python application file
  with framework sources and local runtime assets. Mobile work is paused.

## Pre-publication API cleanup

Removed the old global theme package, lifecycle/widget short-name aliases,
forwarding component modules, object-oriented `Composable` DSL, duplicate
component names, and button/icon input aliases. Canonical imports and styles
are covered by public API tests. `LayoutNode` still has transitional
node-level accessors for its geometry/runtime sidecars; those are an internal
model migration and remain an open WP-04 task, not a supported legacy API.
