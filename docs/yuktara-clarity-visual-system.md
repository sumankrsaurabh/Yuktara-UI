# Yuktara Clarity — unified component visual system

**Status:** Implementation standard for the component redesign  
**Scope:** Every built-in native component, example, and component-gallery specimen  
**Compatibility:** Preserve the public Python component API unless a separately reviewed API change is required

This document turns the existing design-token foundation into enforceable visual and interaction contracts. It is the single visual reference for component work. Components must not invent local visual systems.

## 1. Product direction

Yuktara Clarity is a quiet, precise desktop interface system: clear typography, neutral surfaces, deliberate spacing, restrained brand color, crisp controls, and fast feedback. It is not a Material clone, an Apple clone, or a web component library.

- Content and task hierarchy take priority over decoration.
- Brand color identifies actions, selection, and meaningful status; it does not paint every surface.
- Shape is consistent and purposeful. Avoid random radii, pill-shaped everything, ornamental gradients, and excessive glass.
- Prefer a one-pixel boundary or a subtle surface step. Do not combine a border and shadow to make the same edge.
- Components must look intentional at compact, regular, and spacious window sizes.
- All component examples must use the same theme and tokens as production widgets.

## 2. Brand palettes

The palettes are alternative brand themes, not colors to mix in one screen. Both use the same neutral, semantic, geometry, and typography system.

| Role | Teal / Verdant | Ocean / Blue |
|---|---|---|
| Brand 900 | `#22577A` | `#03045E` |
| Brand 700 | `#38A3A5` | `#0077B6` |
| Brand 500 | `#57CC99` | `#00B4D8` |
| Brand 300 | `#80ED99` | `#90E0EF` |
| Brand 100 | `#C7F9CC` | `#CAF0F8` |

**Default theme:** Teal / Verdant. Ocean / Blue is a first-class alternate theme. A theme maps its palette to semantic roles; components never reference palette hex values directly.

### Semantic color contract

| Token role | Use | Do not use for |
|---|---|---|
| `background` | Application/page canvas | Cards or input fills |
| `surface` | Primary component surface | Page-wide backgrounds |
| `surface_container_low` | Quiet grouped regions | Primary actions |
| `surface_container` | Input wells, table bands, subtle grouping | Selected state by itself |
| `surface_container_high` | Raised/active surface | Decorative elevation |
| `foreground` | Primary text and icons | Disabled content |
| `muted` | Supporting text | Critical labels |
| `outline` | Strong control boundary | Decorative separators |
| `outline_variant` | Quiet separators and default outlines | Focus ring |
| `primary` | Primary action, active indicator, focus accent | Large decorative fills |
| `on_primary` | Content on primary fill | General body text |
| `primary_soft` | Selected/active supporting surface | Error or warning |
| `success`, `warning`, `danger`, `info` | Semantic status | Brand decoration |
| `disabled_surface`, `disabled_text` | Disabled controls | Low-priority active content |
| `focus` | Keyboard focus ring | Persistent component border |

Text contrast target is at least 4.5:1 for normal text and 3:1 for large text. Meaningful control boundaries and icons target 3:1. Status must include a text, icon, shape, or semantic cue; never rely on hue alone. Dark mode remaps semantic roles instead of inverting the light palette.

## 3. Visual hierarchy

### 3.1 Page and surface hierarchy

Use no more than four nested visual levels in a typical view:

1. **Canvas:** application background.
2. **Section:** spacing and typography establish grouping; usually no enclosing border.
3. **Surface:** card, panel, popover, or table region.
4. **Control:** input, button, selector, or data item.

Do not wrap every section in a card. A card is justified only when content is a distinct unit, can be scanned or acted on independently, or needs separation from surrounding content.

### 3.2 Typography hierarchy

| Role | Size / line height | Weight | Typical use |
|---|---:|---|---|
| Display | 48 / 56 | Semibold | Rare hero or empty-state statement |
| H1 | 36 / 44 | Semibold | Page title |
| H2 | 28 / 36 | Semibold | Major section |
| H3 | 22 / 30 | Semibold | Subsection |
| H4 | 18 / 26 | Semibold | Panel heading |
| Body large | 16 / 24 | Regular | Primary reading text |
| Body | 14 / 20 | Regular | Dense desktop content |
| Label | 14 / 20 | Medium | Form labels and controls |
| Caption | 12 / 16 | Regular | Supporting metadata only |

Use one clear heading per region. Do not skip hierarchy levels for visual effect. Keep paragraph width readable; use muted text only for supporting information. Never use caption text for essential instructions, critical status, or primary data. Do not use text smaller than 12 logical pixels.

### 3.3 Action hierarchy

- **Primary:** one dominant action per dialog, form, card group, or toolbar region.
- **Secondary:** outlined or quiet filled action for an alternative.
- **Tertiary:** text/ghost action for low-emphasis navigation or utility.
- **Destructive:** danger styling only for destructive intent; use confirmation/undo according to reversibility.
- **Link:** visually identifiable as navigation, not as a button.

Do not place two equally strong filled actions next to each other unless both are genuinely co-primary. Keep action order consistent: primary at the trailing/right edge on desktop; destructive actions separated from routine actions.

## 4. Geometry and density

All measurements are logical pixels. The token source remains the single source of truth.

| Property | Fixed standard |
|---|---|
| Base spacing | 4px grid: 0, 4, 8, 12, 16, 24, 32, 48, 64, 96 |
| Control heights | Small 32px, medium 40px, large 48px |
| Touch/keyboard target | Minimum 48px; visual control may be smaller inside the target |
| Compact pointer target | 32px only for documented desktop pointer-only utilities |
| Radii | 0, 4, 8, 12, 16px, pill |
| Focus ring | 2px, semantic focus color, visible against adjacent surface |
| Standard icon sizes | 16, 20, 24, 32px |
| Default card padding | 16px |
| Dense card padding | 12px |
| Standard control gap | 8px |
| Related form field gap | 8px label-to-control; 4px helper/error gap |
| Section gap | 24px |
| Major section gap | 32px |


### Responsive page columns

All screens and gallery sections use the shared responsive page grid defined in
[Yuktara UI column and component alignment system](yuktara-grid-system.md):

| Viewport | Columns | Margin | Gutter |
|---|---:|---:|---:|
| xs: below 600px | 4 | 16px | 16px |
| sm: 600–904px | 8 | 24px | 16px |
| md: 905–1239px | 12 | 24px | 24px |
| lg: 1240–1599px | 12 | 32px | 24px |
| xl: 1600px and above | 12 | 32px | 24px |

The content cap is 1200px at lg and 1440px at xl. Components retain their
intrinsic size; parent layouts assign their column spans. Shared edges are
snapped at render time, while equal logical track widths may remain fractional.
\nDensity may change whitespace and row spacing; it must not silently shrink the minimum target size or make controls harder to operate. Custom dimensions remain supported as explicit caller overrides.

## 5. Component anatomy and contracts

### 5.1 Actions

**Button**
- Anatomy: optional leading icon, label, optional trailing icon; loading indicator replaces the leading icon.
- Variants: primary, secondary, tertiary/ghost, outline, danger, link.
- Sizes: 32/40/48px visual heights; medium is default.
- Label: verb + object, concise and specific.
- States: default, hover, focus-visible, pressed, disabled, loading.
- Loading preserves width, prevents duplicate activation, and exposes busy semantics.
- Icon-only buttons require an accessible name and tooltip.

**IconButton**
- Same state and semantic rules as Button; icon centered in its hit target.
- Optical icon size follows the 16/20/24/32px scale.
- No unlabeled icon-only action.

**SplitButton / MenuButton**
- One primary action plus a clearly separated menu affordance.
- Menu trigger has its own accessible name and keyboard behavior.
- Do not make the whole control ambiguously open a menu and activate an action.

### 5.2 Form controls

**Shared field anatomy:** label → control → helper or validation message. The label is always visible when the field needs identification. Placeholder is an example or input hint, never a replacement for a label.

**TextField / TextArea**
- Medium field height 40px; multiline grows by content or explicit rows.
- Default: quiet neutral fill, 1px outline-variant boundary.
- Hover: stronger outline; focus-visible: 2px focus ring; invalid: danger border and message; disabled: disabled surface and text.
- Prefix/suffix icons do not reduce text inset or accessible name.
- Clear, counter, and reveal controls have independent names and hit targets.
- Error message replaces helper copy while invalid; do not show contradictory helper and error text together.

**Checkbox / Radio / Switch**
- 20px visual indicator inside a minimum 48px row target.
- Checkbox: independent, submitted choice; supports checked, unchecked, indeterminate.
- Radio: mutually exclusive choice; group has one tab stop and arrow-key navigation.
- Switch: immediate on/off setting, not a submitted choice.
- Full-row activation is preferred where the row is the option; do not create nested interactive targets.
- Selected state uses indicator geometry plus color, not color alone.

**Select / Dropdown / ComboBox**
- Same field anatomy as TextField.
- Closed control matches the 40px field geometry.
- Popup aligns to trigger, has clear selected/hover/focus states, and does not clip to the parent surface.
- Keyboard contract: open, type/search where supported, arrows, Home/End, Enter/Space, Escape, and focus restoration.
- Use a listbox for a finite selection; use a searchable combobox for large collections. Do not disguise a menu of actions as a value selector.

**Slider**
- Label and current value remain visible and associated.
- Track is quiet; active track and thumb use primary.
- Thumb is visually clear and hit area is larger than the thumb.
- Keyboard arrows change by step; Home/End go to bounds; page keys use a larger increment.
- Pointer dragging updates without lag; parent scrolling must not steal an active drag.

**DatePicker / TimePicker**
- Use shared field anatomy and validation behavior.
- Calendar/time popup has clear today, selected, focused, disabled, and range-limited states.
- Date navigation uses predictable keyboard commands and restores focus to trigger on dismissal.
- Do not overload a single-date picker with range-selection behavior.

### 5.3 Surfaces and grouping

**Card**
- Default is non-interactive content; use neutral surface with 1px outline or no border depending on context.
- Variants: outlined, filled, flat, elevated. Glass is exceptional and must not be a default.
- Default padding 16px, dense 12px; radius 12px. Nested radius follows the inset rule.
- Clickable cards expose one button action and cannot contain nested interactive controls.
- Selected cards show a border/surface treatment plus a non-color marker or semantic state.
- Avoid fixed heights unless a grid explicitly requires matched cards.

**Container / Panel**
- Layout primitive, not automatically a card.
- No border, fill, or radius unless requested; preserve content-first composition.
- Use semantic surface tokens when styled.

**Divider**
- 1px outline-variant, used only where spacing alone cannot establish grouping.
- Never divide every item in a list if whitespace is sufficient.

**Accordion / Disclosure**
- Header is a single keyboard-operable control with expanded state.
- Content spacing remains consistent with section spacing; expansion must not cause focus loss.

### 5.4 Navigation

**Tabs / SegmentedControl**
- Tabs switch between distinct content views; segmented controls switch a compact setting or mode.
- Do not use either for long labels or many choices.
- Selected indicator and semantic selected state must agree.
- Keyboard focus and selection are distinct where the pattern requires manual activation.

**NavigationDrawer / NavigationRail / Breadcrumbs**
- Current location is visibly and semantically identified.
- Icon and label alignment is consistent; badges do not shift label baselines.
- Navigation is not styled as a row of primary buttons.

**Pagination**
- Current page, previous/next, and disabled boundaries are explicit.
- Page changes preserve logical focus and announce updated results where supported.

### 5.5 Data display

**Table / DataGrid**
- Header, body, row hover, selected row, sort, and focus have separate roles.
- Default row height 48px; compact 32px.
- Numeric columns align trailing; text columns align leading.
- Use sticky headers only when scrolling makes them useful.
- Narrow windows use horizontal scrolling or a card presentation; never squeeze text until unreadable.

**List / TreeView**
- Repeated rows share one baseline, hit area, and leading/trailing alignment.
- Expand, select, and activate are separate actions when semantics differ.
- Selected, expanded, disabled, and focused states remain distinguishable.

**Badge / Chip / StatusIndicator**
- Badge communicates short metadata or count, not an action.
- Chip is interactive only when it has a clear action and accessible name.
- Status always includes text or semantic state, not color alone.

**ProgressBar / Skeleton / EmptyState**
- Progress exposes a value or indeterminate state and accessible label.
- Skeleton mirrors the shape of the content being loaded; decorative skeletons are hidden from accessibility.
- Empty state explains what is absent and offers one relevant next action when possible.

### 5.6 Overlays and feedback

**Dialog / AlertDialog**
- Modal max width 560px; title, body, and action area have distinct spacing.
- Modal owns focus while open, closes on Escape where appropriate, and restores focus to trigger.
- Primary action is trailing/right on desktop; narrow layouts stack actions.
- Destructive confirmation is reserved for irreversible or high-impact actions.

**Popover / Tooltip / ContextMenu**
- Popover is anchored supporting content; tooltip is brief non-interactive description; context menu is an action list.
- Each has distinct dismissal and keyboard behavior.
- Tooltip never contains essential instructions or the only accessible name.

**Toast / Banner / Callout**
- Toast is brief, non-blocking status; default duration at least 5000ms, persistent when duration is None.
- Critical errors must also appear in the relevant workflow, not only as a transient toast.
- Banner is persistent context and is dismissible only when non-critical.
- Callout uses icon + title/body + optional action, with semantic status roles.

## 6. Interaction state model

Every interactive component declares only applicable states, but must use the same meaning and precedence:

1. **Disabled** overrides all interaction states.
2. **Loading** blocks duplicate activation and communicates busy status.
3. **Invalid/error** is semantic feedback and does not remove focus visibility.
4. **Focus-visible** is always visible when keyboard focus is active.
5. **Pressed** is temporary activation feedback.
6. **Selected/checked/expanded** represents persistent component state.
7. **Hover** is pointer-only enhancement.
8. **Default** is the resting state.

State feedback must not cause layout shifts. Hover must never be the only indication of interactivity. Focus must not be replaced by hover. Use a consistent 2px focus ring and preserve it over error/selected borders.

## 7. Motion

| Motion token | Duration | Use |
|---|---:|---|
| Instant | 75ms | Reduced, direct state change |
| Fast | 150ms | Hover, press, focus feedback |
| Base | 250ms | Menus, small transitions |
| Slow | 400ms | Large surface or layout transition |

Use ease-out cubic for entry and standard transitions. Avoid overshoot on utility controls. Honor reduced-motion settings by snapping to the final state. Do not animate layout properties when opacity or a small transform communicates the change.

## 8. Responsive rules

- Reflow before controls become cramped; do not scale text or controls non-uniformly.
- Preserve full labels and critical actions; move secondary actions into an overflow menu only when their discoverability remains clear.
- Tables may scroll horizontally or convert to cards below the useful minimum width.
- Dialog actions stack on narrow widths.
- Side navigation may collapse to a drawer; do not shrink the navigation hit target.
- Layout uses logical pixels; display scale is applied at rendering, not by rewriting component dimensions.
- Every gallery specimen is checked at 100%, 125%, 150%, and 200% display scale where the test environment permits.

## 9. Quality gate for every component

A component is not complete until all applicable checks pass:

- [ ] Uses semantic theme tokens; no local palette hex or arbitrary one-off typography/spacing defaults.
- [ ] Has documented anatomy, intended use, variants, states, and content guidance.
- [ ] Matches the shared type, spacing, radius, control-height, and focus rules.
- [ ] Pointer and keyboard interaction are both tested.
- [ ] Accessible role, name, value, state, hint, and disabled semantics are tested as applicable.
- [ ] Disabled/loading/error/selected/focus-visible states do not conflict.
- [ ] Constrained layout and text overflow are tested.
- [ ] Light and dark themes are visually inspected.
- [ ] Teal and Ocean brand themes are visually inspected.
- [ ] Skia visual regression is added for meaningful rendering changes.
- [ ] Gallery example demonstrates the intended hierarchy and real component behavior.
- [ ] No unnecessary shadow + border, decorative gradients, or excessive glass.

## 10. Migration order

The redesign proceeds in dependency order to avoid inconsistent partial restyles:

1. Theme presets, semantic color roles, typography, spacing, shape, elevation, motion, and focus primitives.
2. Shared component helpers and state-layer rendering.
3. Buttons, icon buttons, text fields, text areas, selection controls, dropdowns, sliders, and pickers.
4. Cards, containers, dividers, chips, badges, status, progress, skeleton, and empty states.
5. Tabs, navigation, breadcrumbs, pagination, lists, tree, tables, and data views.
6. Dialogs, popovers, tooltips, context menus, toasts, banners, and callouts.
7. Advanced/product patterns and complete component-gallery review.

Keep public constructors and behavior compatible wherever possible. If a component API must change, add a deprecation path and migration note rather than silently removing it.

## 11. Definition of done

The library is visually redesigned only when every built-in component is inventoried, mapped to these contracts, implemented with shared tokens, represented in the gallery, and covered by interaction/accessibility/layout tests plus visual regression. A token document alone is not completion; component-by-component adoption and review are mandatory.
