# Yuktara Clarity design language

The adopted requirements for all future design-system work are in
[UI Library Design Guidelines v1.0](ui-library-design-guidelines.md). That
document supersedes conflicting target values in this overview. This page
describes the current visual direction and existing implementation; it is not
a conformance claim.

Yuktara Clarity is an original native design system informed by the restraint,
legibility and platform coherence associated with high-quality operating-system
interfaces. It is not an Apple interface clone and does not use Apple's
proprietary fonts, icons, assets or implementation.

## Design principles

1. **Content first.** Surfaces and chrome should support content, not compete
   with it.
2. **Quiet hierarchy.** Use typography, spacing and surface roles before adding
   borders, shadows or accent colors.
3. **One accent at a time.** Reserve blue for primary actions, links, focus and
   selected states. Semantic colors communicate status only.
4. **Consistent geometry.** Components consume the shared radius, spacing and
   control-size tokens; avoid local magic numbers.
5. **Responsive by composition.** Reflow navigation and content at logical
   breakpoints; never distort text or controls to fit.
6. **Interaction is visible.** Hover, pressed, focused, selected, disabled,
   loading and destructive states must be deliberate and testable.
7. **Accessible by default.** Every actionable control has a meaningful name,
   role, state and keyboard path.

## Current typography direction

Inter is the only implicit typeface. Use the semantic display, headline, title,
body and label roles in NativeTheme. Do not silently substitute platform
fonts. Additional families are allowed only when an application explicitly
configures them. The theme and semantic Label roles now use the adopted
guideline sizes and line heights. Other text-producing components still need
component-level review to ensure they share those roles.

## Color

Use the 60/30/10 rule as a composition guide, not a per-widget quota: let the
canvas and open space dominate (about 60%), use layered neutral surfaces and
supporting borders for hierarchy (about 30%), and reserve the strongest color
for primary actions, focus and selected states (about 10%). Keep warning,
success and danger colors local to their semantic messages; do not use them as
general decoration or stack multiple competing accents in one view.

The light palette pairs a cool neutral canvas with white surfaces, deep slate
text and a restrained blue accent. The independently authored dark palette
uses layered blue-charcoal surfaces, soft near-white text and a lighter blue
accent. Components must consume theme roles rather than embedding palette
values. Contrast needs to be measured against the adopted guidelines; palette
names or semantic roles alone do not establish WCAG conformance.

## Current geometry and spacing

The shared theme now uses the specified spacing, radius, control, and touch
target foundations. Button density changes scale spacing without changing the
canonical 32/40/48 visual heights. Other components still need migration to
the shared density-aware rules; do not copy legacy token values into new
components or silently change existing components without regression coverage.

## Component acceptance checklist

A component is not design-system complete until it:
- uses theme tokens for color, typography, spacing and shape;
- defines all applicable default, hover, focus-visible, pressed, disabled,
  loading, error, success, selected and read-only states;
- exposes accessibility role, accessible name, state and keyboard behavior;
- handles constrained widths and window resizing without clipping or stretching;
- has regression coverage for configuration, pointer/keyboard behavior,
  accessibility semantics, layout, and relevant visual states;
- appears in light, dark, and high-contrast galleries as those themes become
  available.

## Rendering boundary

The current CPU Skia renderer does not yet provide a complete shadow compositor,
GPU acceleration, platform-native blur/material effects or certified OS
accessibility bridges. Do not simulate those capabilities with arbitrary
transparency or claim platform parity before those implementations and tests
exist. Yuktara's Aurora Prism finish expresses its identity through three
theme-driven teal, blue and violet edge facets over a translucent surface. It
does not claim backdrop blur or drop-shadow rendering. The optional glass surface uses a translucent tint and highlight stroke;
it does not claim backdrop blur or drop-shadow rendering.
