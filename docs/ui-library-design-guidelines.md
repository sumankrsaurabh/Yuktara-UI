# UI Library Design Guidelines v1.0

**Status:** Adopted working standard; implementation and platform decisions are
tracked below.
**Audience:** Designers, engineers, product, and QA.

This is the product standard for Yuktara UI's appearance, behavior, and
implementation. It adapts established ideas from Apple HIG, Material 3,
Fluent 2, Carbon, Polaris, WCAG 2.2, and the WAI-ARIA Authoring Practices to
Yuktara's Python, SDL3, and Skia stack. These references inform the work; they
do not imply certification or platform parity.

## Principles

- **Clarity first:** every element supports a user task.
- **Consistent and predictable:** shared patterns behave consistently.
- **Accessible by default:** semantics, keyboard behavior, contrast, and target
  sizes are part of component implementation, not optional decoration.
- **Content over chrome:** use neutral surfaces and hierarchy before accents.
- **Responsive and adaptive:** preserve content and controls across supported
  window sizes, input methods, themes, and display scales.
- **Fast and light:** interactions respond promptly; motion is useful and
  reduced when requested.
- **Composable:** build larger patterns from small, typed primitives.

## Tokens and foundations

Tokens are the source of truth. Components consume semantic or component
tokens, not local colors, sizes, fonts, or timings. Brand and appearance
changes remap semantic values; they should not require per-widget edits.

| Foundation | Standard |
|---|---|
| Token source | W3C Design Tokens Community Group JSON; generate typed Python and tooling JSON from the same source. Keep Figma variable names aligned. |
| Naming | `category-role-variant-state`, such as `color-bg-surface-hover`. |
| Color | Semantic primary, secondary, success, warning, danger, info, surface, text, border, and focus roles. Support light, dark, and high contrast. Text contrast: 4.5:1 normal, 3:1 large; meaningful control boundaries and icons: 3:1. Never communicate status through color alone. |
| Typography | Inter with platform/system fallbacks; monospace uses a code-oriented face. Type roles: display 48/56, h1 36/44, h2 28/36, h3 22/30, h4 18/26, body 16/24, body-sm 14/20, caption/overline 12/16. Do not use text below 12px or mobile body text below 14px. |
| Spacing | 4px base grid: 0, 4, 8, 12, 16, 24, 32, 48, 64, 96. Related content is closer than unrelated content. |
| Responsive layout | xs 0+, sm 600+, md 905+, lg 1240+, xl 1600+. Reflow instead of compressing controls or losing content; cap wide content at 1200px (lg) and 1440px (xl). |
| Shape | none 0, sm 4, md 8, lg 12, xl 16, full pill. Nested radii account for padding. |
| Elevation | Five semantic levels, 0-4. Separate surfaces with either borders or shadows, not both. Prefer tinted surfaces over heavy shadows in dark mode. |
| Motion | 75ms instant, 150ms fast, 250ms base, 400ms slow. Motion communicates feedback or hierarchy; honor reduced motion and avoid decorative animation. |
| Icons and images | One bundled icon family on a 24px grid, with 16/20/24/32px sizes. Icon-only actions need an accessible name and tooltip. Informative images need alt text; decorative images use an empty description and reserve their aspect ratio. |

Use logical pixels for desktop layout and apply display scale only while
rendering. Do not claim Dynamic Type, safe-area, or mobile behavior until the
platform supplies and the library consumes those settings.

## Fixed component behavior

These are the defaults for built-in components, not restrictions on custom
application layouts. Custom values remain explicit overrides; built-ins must
use tokens and must not introduce one-off defaults.

| Concern | Fixed rule |
|---|---|
| Spacing | Use `LayoutRules.space(units)` on the 4px base grid; regular density is the default. Density changes spacing, never minimum control heights or hit targets. |
| Control size | Small/medium/large button surfaces remain 32/40/48px high, centered within an interactive hit target of at least 48px. Small buttons use tighter vertical insets to preserve their 32px visual size. Compact pointer controls may use a 32px target. |
| Icons | Use the 16/20/24/32px optical-size scale. Icon-only controls center the icon in a minimum 48px hit target; the visual icon remains sized by its control variant. |
| Alignment | Layout containers default to start on the main axis and stretch on the cross axis. Component control rows explicitly center their contents. Text is start-aligned; standalone icons are centered. |
| Color | Use the active `NativeTheme` semantic role. Light-theme defaults are only fallbacks for theme-independent primitives; controls must pass their theme colors explicitly. |
| Motion | Tween defaults use the 250ms base duration and `ease_out_cubic`; use 75/150/250/400ms for instant/fast/base/slow feedback. Honor reduced motion by completing transitions immediately. |
| Feedback | Toasts remain visible for at least 5000ms by default; `None` means persistent until dismissed. |

Built-in widgets created inside a composition inherit `LocalTheme.current`
unless their caller passes an explicit theme. The native frame loop honors
display VSync; if synchronization is unavailable, it caps rendering to the
active display refresh rate (or 60Hz when that rate cannot be queried).
Interactive chips use a pill-shaped 32px visual inside a 48px minimum hit
target. Default table rows are 48px high; explicit row dimensions remain
supported. For nested surfaces, calculate the outer corner radius as the
inner radius plus the inset between them, using the smallest inset when sides
differ. Inputs gain a restrained outline hover state and a 2px focus outline.
Switch visuals stay compact inside a 48x48px interactive target, and
navigation items provide the same minimum target and visible keyboard focus.

## Interaction and accessibility

Interactive components define the applicable states: default, hover,
focus-visible, pressed, disabled, loading, error, success, selected, and
read-only. Hover must never be the only indication of interaction. Disabled
controls remain understandable and expose disabled semantics; provide a nearby
explanation when the reason is not obvious.

- Minimum touch target: 48 logical units; keyboard focus is visible, at least
  2px, and contrasts with its surroundings. Desktop pointer-only compact
  controls may use a documented compact density, but must still satisfy WCAG
  target-size requirements.
- Every action is keyboard reachable and operable in a logical order. Follow
  WAI-ARIA Authoring Practices behavior for tabs, menus, dialogs, and
  combobox-like controls.
- Modal surfaces trap focus, close on Escape where appropriate, and restore
  focus to their trigger.
- Every actionable control exposes a meaningful role, accessible name, state,
  and value as applicable. Never rely on color alone.
- Acknowledge actions within 100ms. For long work, use a spinner after 1s and
  progress feedback after 4s; prefer skeletons for content loading. Prefer undo
  over confirmation for reversible actions.
- Target WCAG 2.2 AA, with AAA where practical. Automated tree checks and
  manual assistive-technology testing are both required; passing tests alone
  is not certification.

## Component contracts

| Component | Required contract |
|---|---|
| Button | Primary, secondary, tertiary/ghost, danger, and link intent; sm/md/lg heights 32/40/48. Medium horizontal padding is 16px. Labels use a verb and object. Loading preserves width and exposes busy state. |
| Text input | 40px medium height; visible label, helper/error message, invalid semantics, and prefix/suffix/clear/counter support where relevant. Placeholder is not a label. |
| Checkbox, radio, switch | 20px visual control within a 48px target. Use switches for immediate settings and checkbox/radio for submitted choices. |
| Modal and drawer | Modal max width 560px; drawer max width 400px. Provide title, body, and actions. Desktop primary action is on the right; narrow layouts stack actions. |
| Toast and banner | Toast is a polite status, visible at least 5 seconds, pausable on hover/focus, and not the sole channel for critical information. Persistent banners are dismissible only when non-critical. |
| Table | Sticky header, numeric alignment, sortable semantics, compact 32px and default 48px rows. Under 600px use horizontal scrolling or cards. |
| Navigation | Desktop side/top navigation; narrow layouts use a drawer or a bottom bar of at most five items. Always expose the current location. |

Every component's documentation includes purpose, use/non-use guidance,
anatomy, variants, states, token specs, accessibility and keyboard behavior,
content guidance, examples, and related components.

## Engineering and quality gates

- Keep SDL, Skia, layout, and retained-tree mutation on the UI thread.
  Background work posts results to the UI thread and never blocks it.
- Components use typed, declarative, keyword-friendly APIs and a shared
  reactive state mechanism. Lifecycle cleanup releases owned resources.
- Measure before optimizing. Target 60fps (16.6ms frame budget); profile
  startup, memory, and frame-time distributions.
- Tests cover state transitions, pointer/keyboard events, accessibility
  semantics, constrained layouts, and relevant themes/scales. Maintain Skia
  golden images with reviewed diffs.
- Run strict type checks, lint/format, and platform CI as tooling and supported
  targets are established.
- Screen-reader bridges and custom text input/IME are platform engineering
  requirements; an accessibility semantic tree alone is not an OS bridge.

## Platform adaptation

The shared tokens and component API remain consistent. Navigation, gestures,
back behavior, sheets, dialogs, pickers, text scaling, and input adapt to each
platform. Desktop is the current implementation target. iOS and Android
require a packaging/rendering spike and device verification before being
considered supported; web is out of scope unless leadership changes that
decision.

## Adoption status and open decisions

The foundation migration is in place: the DTCG-style source is
`yuktara_ui/native/design_tokens.json`, and
`tools/generate_design_tokens.py` produces the typed Python constants consumed
by the theme, layout rules, adaptive breakpoints, and motion defaults. Core
button sizing, density-aware spacing, standard radii, semantic label
typography, animation easing, and default toast duration use the adopted
values. Component adoption is still being audited; remaining hardcoded visual
values must be removed in component-level slices with regression coverage.
Neither gallery coverage, headless tests, nor native accessibility semantics
establish full WCAG conformance or platform support.

Open decisions are the primary brand hue/typeface, desktop release matrix,
mobile timeline, web scope, layout engine, visual density/personality, and
white-label requirements. Keep those as explicit decisions rather than
inventing product requirements.

For each component change, use this sequence: update semantic tokens and
component implementation together; add interaction, accessibility, layout,
and visual regressions; inspect the gallery in light and dark appearances;
document deviations or platform-specific behavior; then validate the
supported platform matrix. Add a component only when there is demonstrated
reuse across products; otherwise keep it product-local.

## Reference map

- Apple Human Interface Guidelines: clarity, touch targets, typography, and
  platform conventions.
- Material Design 3: semantic color, state layers, elevation, and motion.
- Fluent 2, Carbon, and Polaris: adaptive behavior, token systems, enterprise
  data patterns, and content guidance.
- W3C Design Tokens Community Group: interoperable token source format.
- WCAG 2.2 and WAI-ARIA Authoring Practices: accessibility outcomes and
  interaction patterns.
