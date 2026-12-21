# Yuktara desktop and web delivery plan

Snapshot from 17 December 2026. This plan covers the current pre-publication library, Component Studio and the web host. Mobile stays paused. Keep the canonical API and avoid restoring removed compatibility aliases. The [master plan](11-master-change-plan.md) defines the work packages. The [component checklist](13-component-checklist.csv) identifies each export, its actual build method, source and family checks.

**First milestone** — protect saved work and entered values. **Second milestone** — make the same controls predictable across input methods and platforms. **Release decision** — advertise only the capabilities backed by repeatable tests on the named targets. A green local suite is one piece of evidence.

## Evidence and scope

Windows with Python 3.15.2 passed 125 tests, Ruff and the configured 17-module mypy check. Earlier local runs exercised Windows DWM and Chrome, including form editing, storage, the glass frame, fullscreen and high-DPI resizing. The current working tree has pending changes. No clean-checkout matrix, physical Mac or Linux desktop result is assumed.

The gallery contains 310 component exports across 21 families. Of 107 subclasses of `CatalogComponent`, 84 inherit its build method unchanged and 23 override it. The other 203 use other builders. Sharing a builder is valid when its behavior satisfies the public contract. A preview that lays out establishes only that it can be built and measured. These counts exclude non-widget API exports.

## 1. Reproduced failures and regression coverage

The four fixes below are implemented in the working tree. See the
[implementation status](12-implementation-status.md) for local verification
and outstanding platform checks. The reproduction column records the original failures.

P0 means a risk of silent data loss or corruption. P1 means broken interaction. Each row below was reproduced with isolated local Python probes. Add the failing regression before changing the implementation.

| ID | Reproduction and observed result | Fix and acceptance test |
| --- | --- | --- |
| P0-1 | In [NumberField](../../src/component/text_input.py), select all of `1.5` and commit `2.75`. Result is `275`. With negatives enabled, pasting `--1` or `1-2` preserves invalid signs. | Validate the candidate value after replacing the selection. Allow one leading sign and one decimal where configured. Preserve valid intermediate edits. Test typed, pasted and IME commits, partial replacements, limits, caret and callback count. Never silently change the magnitude. |
| P0-2 | Open two [gallery](../../examples/component_gallery.py) instances on one store before either writes. A pins Button, B pins Slider. Reopening shows only Slider. Verified on desktop. Browser tabs share the same whole-document write pattern and need a separate test. | Serialize read, conflict check and commit per workspace. Merge independent edits, flag same-record conflicts and retain unsaved input. Use process-safe desktop coordination and a transactional browser strategy. Test simultaneous processes and tabs, interrupted writes, denied storage, malformed data, export and recovery. Atomic rename alone cannot prevent stale saves. |
| P1-1 | In `TextField("abcd")` with caret at 0, Shift+Right three times leaves selection at 0–1. | Keep a stable selection anchor and move the active end by grapheme. Assert 0–3, reverse direction, cross the anchor, Home/End, combining marks, emoji, deletion and focus restoration. |
| P1-2 | In Studio press **Next pending** twice without saving. Both calls pick AccessibilityHeading. The action scans from the beginning and ignores the filtered queue. | Advance from the current item in the visible order, wrap once and skip reviewed items. Retain drafts. Test pinned-only, no matches, one remaining item, save then advance, and deletion. |

**Exit** — all four probes run as automated tests. Repeat numeric edits through actual desktop and Chrome input events. Demonstrate recovery after competing writes without losing unrelated records. Keep this batch independent of visual redesign.

## 2. Resolve consistency and interaction gaps

These are planned checks and changes. Validate behavior before filing additional defects.

| Priority and work package | Work | Passing evidence |
| --- | --- | --- |
| P1 · WP-01, WP-05 | Replace package star imports with explicit public exports. Record owner, supported targets, stability, slots, value ownership, event payloads, disabled/read-only behavior and fallback per component. Finish invalid child checks across DSL, builders and deferred content. | Export snapshot and documented imports agree. Invalid children fail with the offending slot and type. Controlled and uncontrolled controls each emit one change per action. |
| P1 · WP-06 | Consolidate color, spacing, type, radii, density, elevation, focus and motion tokens. Extend token round trips beyond colors. Establish one input design with a floating border label, consistent notch, placeholder timing, prefix/suffix spacing, help, counter and validation. | Approved light, dark and high-contrast images for empty, filled, focused, invalid, successful, disabled and read-only states. Test long labels, multiline fields, RTL and 200% text. No clipped glyphs, doubled rings or overlapping labels. |
| P1 · WP-07 | Align keyboard focus visibility, Tab and reverse Tab, arrows, Enter, Space and Escape. Specify capture, target, bubble, cancellation and nested scrolling. Restore focus after menus and stacked dialogs. | Same event traces across hosts. One visible focus indicator, no activation after cancelled drag, modal focus stays inside and returns to the opener. Test toolbar-to-canvas keyboard travel. |
| P1 · WP-07 | Finish text selection, copy, cut, paste, undo, redo, password protection, native IME positioning and composition. Verify browser beforeinput and keydown cannot double-commit. | Exercise real Windows, macOS, Linux and browser input. Cover dead keys, Indic and CJK composition, emoji, multiline navigation and read-only copy. |
| P1 · WP-07 | Connect semantics to UI Automation, NSAccessibility, AT-SPI and a browser accessibility tree. Define one focus owner between native HTML and canvas. | Inspect role, name, value, state, errors, live regions and actions. Complete a review using only keyboard and a screen reader on each claimed target. |
| P1 · WP-09 | Make Studio actions and labels match their effects. Check draft loss on delete, filter state, save failures, long paths, reset versus revert, narrow panels and gallery search. Replace inert demo callbacks with visible outcomes or label illustrative previews. | Complete search → pin → edit → save → restart → revise → export → delete. Cover cancellation, corrupt files, unavailable capabilities and failed exports. Resetting appearance preserves reviews. |

## 3. Finish component contracts

Use the CSV as a review queue. For every row add a behavior test, an example and a support decision. Classify the result as verified, provisional, unsupported on a named target, or removed from the public catalog. Give shared builders priority where a name implies specialist behavior. Record the test path and evidence before promotion.

1. **Forms, selection and data** — start with Form, MultiSelect, date ranges, date/time pickers, keyboard actions and sliders. Test validation, localization, bounds, reset, sort stability, empty states and virtualized selection.
2. **Accessibility, navigation and layout** — all 13 accessibility/utility entries use the shared builder. Verify actual focus requests and announcements, then back handling, adaptive panes, sticky rows, grids, tooltips and error boundaries. Assign the 31 Additional components to owners.
3. **Motion and gestures** — all 16 motion entries use the shared builder. Verify real intermediate frames with a controlled clock, interruption, disposal and reduced motion. Finish pinch zoom and snapping with capture and cancellation tests.
4. **System, media and visualization** — 13 of 14 system/device entries use the shared builder. Check capability and permission handling before advertising camera, biometric, sharing or embedded web support. Test playback, missing assets, QR/barcode output, charts with empty or extreme data and accessible equivalents. Defer mobile-only implementations.

## 4. Complete platform support

Start the platform proof work alongside phase 2. Keep optional features behind explicit choices until verified.

| Target | Remaining work and acceptance |
| --- | --- |
| Windows | Test supported and rejected DWM attributes, caption reset, contrast mode, DPI moves, resize and fullscreen. Verify actual appearance as well as return codes. Exercise real file dialogs and clipboard denial. |
| macOS | Install the Cocoa extra on real hardware. Verify Liquid Glass, vibrancy fallback, missing bindings, Reduce Transparency, theme changes, title truncation, accessory cleanup and fullscreen. Check repeated switches leave a single title and working window controls. |
| Linux | Test SDL under Wayland and X11, scaling, fonts, clipboard, portal dialogs, cancellation, fullscreen and standard-frame fallback. Track desktop environments tested. |
| Browser host | Keep Full, Card and Glass working with custom CSS, dynamic resizing, zoom, keyboard focus, high DPI, reduced motion/transparency and forced colors. Test denied clipboard/fullscreen, storage quota, downloads, reload, history restoration and teardown. Run Chrome, Firefox and WebKit, then Safari on a Mac before claiming Safari coverage. |
| Web components | CSS currently reaches the HTML frame and toolbar. Prototype opt-in DOM text fields, buttons and links with native selection, autofill, keyboard, labels and form submission. Compare them with canvas under scroll, clipping, overlays, RTL and zoom. Require one semantic node and one action per control. Decide on broader DOM rendering only after measuring parity and cost. |
| Developer APIs | Keep `DesktopApp`, `run_app`, activity options, runtime changes, gallery code generation and docs aligned. Verify CSS feature queries, system scheme changes, unsupported modes, permission errors and cancellation. Document requested versus accepted settings and one-shot versus live preferences. |

## 5. Stabilize internals and measure performance

| Sequence | Work and exit gate |
| --- | --- |
| WP-02 → WP-03 | Test keyed reorder, conditional slots, nested failure rollback and sibling recomposition counts. Define Activity stop/resume effects. Stress repeated start, cancellation, unmount and shutdown. No callbacks after disposal or accumulating threads. |
| WP-04 after identity tests | Separate authored configuration, geometry, runtime state, semantics and paint caches. Migrate internal callers before removing forwarding accessors. Verify custom layouts, bounded constraints, offset hit testing, retention and reconciliation. |
| WP-08 after baseline capture | Record startup, first paint, frame-time percentiles, allocation, resident memory, layout passes and recompositions for typing, scrolling, dialogs, resizing and theme changes. Compare Skia CPU, experimental GPU and Canvas on fixed environments. Publish baselines before setting thresholds. |
| WP-08 optimization | Separate composition, layout and paint invalidation. Prove dirty regions and cache invalidation against full repaint images. Cover font/theme/DPI changes, lazy collection limits, image eviction and long sessions. Require measured improvement without stale pixels or selection loss. |

## 6. Verification and release gates

- **WP-00** — the refreshed lock includes Cocoa and a compatible Python 3.10 Hypothesis pin. Verify a frozen install and an installed-wheel launch outside the repository. Capture commit, dependency versions, OS, graphics backend and test skips.
- **WP-09 continuously** — retain the existing CI matrix, Skia raster and Chrome jobs. Add behavioral regressions, property tests, per-backend image comparisons with reviewed diffs, actual desktop window runs, browser matrix, packaged examples, performance reports and failure artifacts. Expand type checking beyond the current 17 modules. Replace fragile fixed-coordinate smoke steps with stable controls or measured bounds.
- **WP-10 before publishing** — close P0 and supported-path P1 items. Provide clean CI artifacts, platform evidence, an API inventory, tested sample code, support matrix, known limitations, versioned release notes and a reproducible installation. Narrow unsupported claims explicitly. Keep experimental GPU and DOM paths opt-in.

Run the following from the checkout after each batch. Browser checks require the local web tools described in the [README](../../README.md).

```powershell
python -m pytest -q -p no:cacheprovider tests --tb=short
python -m ruff check src tests examples
python -m mypy
python -m compileall -q src tests examples
python -m dependencies.cli build web examples/component_gallery.py --output build/gallery
node scripts/smoke_web.cjs build/gallery/web --gallery
python -m dependencies.cli build web examples/portable.py --output build/portable-check
node scripts/smoke_web.cjs build/portable-check/web
```

For each change record the issue ID, affected files, before/after evidence, tested targets, skipped targets and remaining risks in the implementation status. Reconcile the checklist against the live gallery whenever exports or builder ownership change.
