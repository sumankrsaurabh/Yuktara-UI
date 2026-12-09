# Design tokens, theming and layout rules

Yuktara UI's look is defined once, in `yuktara_ui/native/design_tokens.json` (W3C
Design Tokens Community Group format). Everything else is derived from it. The default brand is Teal; Blue is available as a complete alternative palette.

```
design_tokens.json ──► tools/generate_design_tokens.py ──► _generated_design_tokens.py
                                                              │
                              ┌───────────────────────────────┼──────────────────────┐
                        theme_colors.py                  layout_rules.py          theme.py
                  (Color, ThemeColors, schemes,       (grid, targets, breakpoints,  (NativeTheme, ARGB ints
                   contrast audit, state layers)       radii, pane widths)           used by widgets)
```

## Changing a token

1. Edit `design_tokens.json`.
2. Run `python tools/generate_design_tokens.py` (CI runs it with `--check` and fails if the
   generated file is stale).
3. Run the tests. `test_theme_colors.py` audits every color scheme for WCAG contrast, and
   `test_design_tokens.py` checks the scales against the guidelines.

Constants are named `TOKEN_<GROUP>_<PATH>`: `color.light.on-primary` becomes
`TOKEN_COLOR_LIGHT_ON_PRIMARY`. Dimensions are floats in px, durations floats in ms.

## Color schemes

`NativeTheme.for_scheme(...)` builds the `light`, `dark`, `light-high-contrast` or
`dark-high-contrast` theme. `NativeTheme.resolve(appearance, system_dark=..., high_contrast=...)`
picks one from the user's choice and OS settings. The high-contrast sets are derived in
`theme_colors.py` (`_HIGH_CONTRAST_OVERRIDES`); move them into the token JSON when the design
is final.

Use `outline` (3:1) for anything a user must perceive as a control boundary. `border` is for
decorative dividers only and is intentionally below 3:1.

`theme_colors.audit_contrast(colors)` checks the pairs in `CONTRAST_PAIRS`; extend that list when
you add a role.

## Brand palettes

The default light and dark themes use the **Teal / Fresh** palette. Applications can
select the **Blue / Clear** palette without changing component code:

```python
from yuktara_ui.native import NativeTheme

theme = NativeTheme.for_palette("teal", "light")
blue_dark = NativeTheme.for_palette("blue", "dark")
```

Both palettes include light, dark, and high-contrast variants. Their semantic roles
(primary, secondary, tertiary, focus, selection and on-colors) are defined in the
`palettes` section of `design_tokens.json`; generated Python constants are committed
and checked against the source. Success, warning, danger and informational states
remain semantically distinct from brand accents.

Palette choices are contrast-audited against the same WCAG AA text and UI pairs as
the default theme. Bright palette swatches are used as accents or soft surfaces
where white text would not meet contrast requirements.

## Metrics

| Concern | Token / rule |
|---|---|
| Spacing | 0, 4, 8, 12, 16, 24, 32, 48, 64, 96 (`space_*` on `NativeTheme`; `space_5` and `space_10` are legacy off-scale steps) |
| Shape geometry | All rounded surfaces use a Lamé superellipse (exponent 4) for continuous curvature; size tokens remain none 0, sm 4, md 8, lg 12, xl 16, full capsule. Fill, stroke, image clipping and child clipping share the same path. |
| Controls | visual heights 32/40/48; touch target 48; compact pointer target 32 |
| Icon-only controls | always 48 x 48 |
| Table rows | 48 default, 32 with `compact=True` |
| Toast | 5000 ms by default; `None` is persistent |
| Type | nothing below 12px; roles via `NativeTheme.type_role("body")` |

## Corner geometry\n\nThe native Skia renderer uses a single superellipse path for every rounded surface. This replaces conventional circular-arc rounded rectangles with a squarer shoulder and softer, continuously changing curvature. The same path is used for solid fills, gradients, outlines, image masks, backdrop blur and clipped child content, preventing mismatched edges. Radius values still control the corner scale; the default layout-node surface radius is the shared `md` token (8px), and an explicit zero radius intentionally remains a square edge. Circular primitives (avatars, indicators and icon artwork) remain true circles when drawn as circles.\n\n## Known gaps

- Chips, switches and checkboxes are still smaller than the 48px target in their hit area;
  the framework has no hit-slop support yet.
- The renderer is a CPU raster path with no shadow compositor, so elevation is expressed as tinted
  surfaces only.
- The import name is still `yuktara_ui`.
