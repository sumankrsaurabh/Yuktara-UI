# Yuktara Portfolio Design System and Upgrade Plan

**Status:** planning baseline  
**Owner:** Yuktara UI  
**Scope:** Yuktara UI, Wordix, PySheet, and Yuktara Media

## Product direction

These products share one Yuktara identity and design language. They do not share one screen layout: each keeps the interaction model people expect from its product category.

| Product | Role | Product experience |
| --- | --- | --- |
| Yuktara UI | Python UI framework | A dependable, documented toolkit for building native and cross-platform apps. |
| Yuktara Writer (current repository: Wordix) | Word-style word processor | A focused document workspace with familiar editing, review, page, and export workflows. |
| PySheet | Excel-style spreadsheet alternative in Python | A keyboard-friendly grid for entering, calculating, formatting, and working with workbook files. |
| Yuktara Media | Media player | A media-first library and playback surface with clear transport, timeline, volume, and playback state. |

Keep repository and package names stable during the visual upgrade. The word processor's product name is **Yuktara Writer**; `Wordix` remains the repository/package identity during the transition. PySheet can use **PySheet by Yuktara** while its product identity is reviewed. The standalone brand is **Yuktara Media** and the framework is **Yuktara UI**.

For the Writer rename, update visible branding first (window title, About, startup, installer-facing copy, and documentation). Preserve existing file associations, settings locations, command names, and user data paths until a separate compatibility plan is approved. Add a migration note and retain “formerly Wordix” in release notes during the transition.

## Shared brand foundations

Use Yuktara UI's existing semantic theme system as the starting point. The active in-progress palette uses indigo `#4F46E5` as its light brand accent; older generated defaults still contain blue `#0088FF`. Resolve this split as part of the token migration, using the active palette as the initial brand direction and keeping neutral surfaces, semantic status colors, spacing, shape, and typography behind semantic roles. Do not spread raw hex values through product code.

### Brand use

- Use the Yuktara wordmark in app identity surfaces: startup, About, help, and product website or download surfaces. Keep it compact in working app chrome.
- Give Wordix and PySheet a small, consistent “by Yuktara” endorsement. Keep their names visible so users can identify the app quickly.
- Use the same accent, focus, selection, status, typography, spacing, and corner rules across products.
- Keep platform conventions for title bars, menus, keyboard behavior, touch targets, and accessibility. Shared identity must not make desktop and mobile controls feel foreign.
- Product-specific color may identify data or media states, but it must not replace the shared brand and semantic roles.

### Token contract

Yuktara UI remains the canonical source. Extend the existing versioned token export into a platform-neutral design-token contract, then generate or validate adapters for Python/Qt, Kotlin/Compose, and web CSS. Product repositories should consume the contract through generated adapters or a pinned token version, rather than maintain hand-copied palettes.

The contract covers:

- **Color:** brand, text, background, surface levels, border, focus, selection, success, warning, danger, and information in light and dark modes.
- **Typography:** platform font role, size, weight, line height, and compact/comfortable density. Preserve native font rendering and readable scaling.
- **Space and shape:** a 4 px base spacing rhythm, semantic spacing names, control heights, corner sizes, and touch/pointer minimums.
- **Elevation and motion:** restrained surface levels and short, purposeful state transitions, with reduced-motion behavior.
- **Icons and brand assets:** consistent stroke and optical sizing; one source for the Yuktara wordmark and app icon variants once approved assets are available.

No new logo geometry or font should be invented as part of this migration. First inventory the existing approved Yuktara assets; record missing assets as explicit brand work.

## Product UI principles

### Yuktara Writer (Wordix)

- Keep the document page and editing canvas visually central; use Yuktara tokens for application chrome, ribbon, side panes, dialogs, and feedback.
- Preserve familiar word-processing conventions: editable document area, clear save state, predictable shortcuts, and visible page/export settings.
- Protect document content from accidental destructive actions. Make unsupported-format and read-only states understandable before editing.

### PySheet

- Treat the worksheet grid as the primary surface. Preserve high information density, clear row/column headers, selection, formula entry, and keyboard navigation.
- Use brand color for active selection, focus, and primary actions, not as a broad grid fill. Keep gridlines, edited cells, errors, and calculated values distinguishable in both themes.
- Make workbook/file actions and sheet navigation easy to locate without crowding the grid.

### Yuktara Media

- Let artwork and playback content lead. Keep transport controls, current time, seek position, volume, and playback status legible at a glance.
- Share Yuktara typography, focus treatment, controls, and feedback while allowing the media surface to use richer dark presentation where it supports viewing.
- Keep playback controls usable by keyboard and accessible labels; communicate buffering, errors, and unavailable media in the player.

### Yuktara UI

- Provide the reusable tokens, themes, components, and examples that make the three product directions possible.
- Make platform adaptation explicit: shared semantics and component behavior, with native layout and input affordances where needed.
- Keep public APIs small and documented. Examples should show a complete themed application and demonstrate customization without requiring private modules.

## Upgrade sequence

### Phase 0 — Baseline and protection

1. Record the current public APIs, supported platforms, components, themes, examples, and known regressions in Yuktara UI.
2. Map the visual primitives already present in Wordix, PySheet, and Yuktara Media to the token contract.
3. Preserve and review the current working changes in each repository before broad edits. Yuktara UI currently has extensive in-progress file changes, so the upgrade must be split into reviewable commits and avoid overwriting that work.
4. Agree the brand asset set and product naming treatment before changing icons, installers, or package metadata.

### Phase 1 — Complete the Yuktara UI foundation

1. Stabilize the token schema and versioning; add the platform-neutral export and generated adapters.
2. Finish the theme contract for color, typography, layout, density, focus, and reduced motion.
3. Define component states and accessibility behavior for buttons, inputs, selection, navigation, dialogs, menus, tables/grids, notifications, and empty/error states.
4. Review component APIs for consistent naming, composition, lifecycle, and platform behavior. Migrate examples to supported public APIs.
5. Complete the documentation, migration notes, and examples; mark experimental APIs and platform support clearly.
6. Set an API compatibility policy and release a stable baseline before product migrations depend on it.

### Phase 2 — Yuktara Writer adoption

1. Map Wordix light/dark tokens to the canonical contract.
2. Apply Yuktara identity to app chrome, dialogs, preferences, About, and application icon surfaces.
3. Refine ribbon hierarchy and side panes while preserving the document canvas and existing editing behavior.
4. Check keyboard navigation, focus visibility, scaling, contrast, and long-document layouts.

### Phase 3 — PySheet adoption

1. Establish the spreadsheet token adapter and reusable grid interaction states.
2. Apply consistent Yuktara shell, menus, dialogs, toolbar, status feedback, and settings.
3. Refine worksheet density, formula bar, cell selection, row/column headers, sheet tabs, and workbook status as a coherent Excel alternative.
4. Check keyboard-first workflows, large worksheets, frozen/hidden regions, editing, and light/dark distinction.

### Phase 4 — Yuktara Media adoption

1. Apply shared themes and reusable controls to library, playback, settings, and feedback surfaces.
2. Tune the player around media artwork, timeline, transport, and compact/expanded layouts.
3. Check keyboard and pointer control, resize behavior, playback-state communication, and contrast over media.

### Phase 5 — Portfolio rollout

Use the same token pipeline for the remaining projects (AURA, PDF Question Generator, Weather, Phone, WordForge, and Python Productivity Toolkit) after Writer, PySheet, and Media establish working adapters. Keep their product-specific workflows and native conventions.

## Definition of done

- Product repos use the same versioned semantic token contract and have no unexplained duplicate brand palettes.
- Each app has consistent light/dark behavior, visible keyboard focus, accessible names, readable scaling, and clear loading/empty/error states.
- Brand placement is consistent without obscuring product identity or workspace content.
- Core interactions remain intact: document editing, spreadsheet grid work, and media playback.
- Yuktara UI documentation explains the public theme/component APIs and shows each supported platform path.
- Every migration is reviewable and verified with the project's existing checks and manual UI review at supported sizes.

## First implementation slice

Start in Yuktara UI with the token contract and a small themed showcase that demonstrates shared typography, buttons, fields, navigation, dialogs, and light/dark modes. Use that showcase as the visual reference for Wordix and PySheet. Avoid changing all three applications in one pass; establish the contract and migration seam first.
