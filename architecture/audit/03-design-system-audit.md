# Design-system audit

## Current token architecture

The canonical-looking theme is frozen `NativeTheme` in [core/theme.py](../../src/core/theme.py), with semantic colors, spacing, shapes, control metrics, typography, and motion. [core/design_rules.py](../../src/core/design_rules.py) separately defines `LayoutRules` for density, grid units, touch targets, control heights, icon sizes, radii, pane widths, app bars, breakpoints, and content caps. [themes/theme.py](../../src/themes/theme.py) retains a legacy global `Theme` and listeners.

## Strengths

- Light and dark semantic theme factories exist.
- Components can resolve local theme context through `LocalTheme`.
- Typography has a named configuration and bundled Source Sans 3 assets.
- Semantic roles are preferable to component-local raw colors when used.
- Motion and reduced-motion concepts are represented.

## Findings

### DS-001 — P1 — two theme systems

- **Affected files:** [core/theme.py](../../src/core/theme.py), [themes/theme.py](../../src/themes/theme.py), [compose/composition_local.py](../../src/compose/composition_local.py).
- **Current behavior:** `NativeTheme`/`LocalTheme` coexist with legacy global theme APIs.
- **Why problematic:** a component can read a different theme by import path or call context.
- **Recommended solution:** one canonical immutable value and provider; legacy APIs become explicit adapters.
- **Dependencies:** compatibility matrix and migration guide.
- **Acceptance criteria:** one documented precedence chain for app, subtree, component, and legacy callers.
- **Testing requirements:** light/dark/high-contrast inheritance and adapter tests.

### DS-002 — P1 — overlapping metric owners

- **Affected files:** [core/theme.py](../../src/core/theme.py), [core/design_rules.py](../../src/core/design_rules.py), [themes/_generated_design_tokens.py](../../src/themes/_generated_design_tokens.py).
- **Current behavior:** spacing, radius, control metrics, and related values appear in multiple layers.
- **Why problematic:** visual drift and density changes require finding multiple sources.
- **Recommended solution:** versioned token schema: primitives, semantic roles, recipes, and platform/density transforms; `LayoutRules` consumes tokens.
- **Dependencies:** token inventory and visual baseline.
- **Acceptance criteria:** every public metric has one owner.
- **Testing requirements:** token schema, light/dark, and component visual tests.

### DS-003 — P2 — recipes are not universal by evidence

- **Affected files:** component modules, [rendering/tree_painter.py](../../src/rendering/tree_painter.py), theme modules.
- **Current behavior:** centralized values exist, but broad components and catalog roles make universal state-token use difficult to verify.
- **Why problematic:** pressed, focused, selected, error, loading, and high-contrast states can drift.
- **Recommended solution:** define recipes for foundational components and require every visual state to resolve semantic tokens.
- **Dependencies:** DS-001 and DS-002.
- **Acceptance criteria:** no undocumented foundational visual literals.
- **Testing requirements:** token checks, state snapshots, contrast checks.

### DS-004 — P2 — typography/accessibility policy incomplete

- **Affected files:** [core/typography.py](../../src/core/typography.py), [core/theme.py](../../src/core/theme.py), [core/accessibility.py](../../src/core/accessibility.py).
- **Current behavior:** typography and semantic data exist, but locale, scaling, truncation, RTL, and platform behavior are not established by tests.
- **Why problematic:** text drives layout, localization, accessibility, and visual hierarchy.
- **Recommended solution:** publish type scale, dynamic text scale, fallback/locale, baseline, and truncation contracts.
- **Dependencies:** text measurement and layout contracts.
- **Acceptance criteria:** supported text scales and fallback behavior are documented and tested.
- **Testing requirements:** font, wrapping, baseline, scaling, and RTL tests.

## Recommended hierarchy

```text
primitive tokens -> semantic roles -> component recipes -> platform/density transform
```

Preserve Yuktara's semantic palette and Source Sans identity; the goal is deterministic ownership, not copying Material or Apple.

