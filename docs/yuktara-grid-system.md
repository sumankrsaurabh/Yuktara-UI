# Yuktara UI — Responsive grid and component alignment

**Status:** Implementation contract  
**Coordinate space:** Logical pixels. Device scale is applied at rasterization.

This is the shared layout contract for built-in components, application screens, and the component gallery. It extends the existing Yuktara Clarity visual system and preserves component-specific intrinsic sizing.

## 1. Spatial scale

The base unit is (U = 4) logical pixels.

| Token | Value |
|---|---:|
| space-0 | 0 |
| space-1 | 4 |
| space-2 | 8 |
| space-3 | 12 |
| space-4 | 16 |
| space-5 | 24 |
| space-6 | 32 |
| space-7 | 48 |
| space-8 | 64 |
| space-9 | 96 |

Use this scale for page margins, component padding, layout gaps, and section spacing. Component-specific dimensions such as a 1px border, text baseline, or icon optical size are not artificially rounded to this scale.

## 2. Responsive page grid

| Width class | Viewport | Columns | Base margin | Gutter |
|---|---:|---:|---:|---:|
| xs | below 600 | 4 | 16 | 16 |
| sm | 600–904 | 8 | 24 | 16 |
| md | 905–1239 | 12 | 24 | 24 |
| lg | 1240–1599 | 12 | 32 | 24 |
| xl | 1600 and above | 12 | 32 | 24 |

Content width is capped at 1200px for lg and 1440px for xl. The grid is centered when capped.

### Exact geometry

Let (W) be the viewport width, (N) the column count, (G) the gutter, (M_0) the profile's base margin, and (C_{max}) the optional content cap.

```
C = max(0, W - 2 * M0)
if Cmax exists:
    C = min(C, Cmax)

M = (W - C) / 2
G_effective = min(G, C / (N - 1))   # when N > 1
T = (C - (N - 1) * G_effective) / N

column_x(i) = M + i * (T + G_effective)
span_width(s) = s * T + (s - 1) * G
span_bounds(i, s) = (column_x(i), span_width(s))
```

If the viewport is narrower than the nominal gutter budget, the effective gutter is reduced to at most C / (N - 1), so tracks never become negative. Equal track widths may be fractional. Do not round each track independently: keep logical geometry exact and snap shared rectangle edges at the device scale to prevent accumulated drift.

### Python API

```python
from yuktara_ui.native import Grid, LayoutRules

metrics = LayoutRules().column_grid(window_width)
x, width = metrics.span_bounds(start=2, span=3)

page = Grid.for_viewport(
    children=(header, content, sidebar),
    width=window_width,
)
```

`ColumnGridMetrics` is immutable and exposes the resolved breakpoint, number of columns, effective margin, gutter, content width, track width, and span calculations. `Grid.for_viewport` applies those same values to a native grid container.

## 3. Component alignment contracts

Components share the same grid and spacing tokens, but retain their correct intrinsic dimensions.

| Family | Geometry contract | Grid alignment |
|---|---|---|
| Buttons | 32 / 40 / 48 visual heights; minimum 48px touch target | Text baseline and action edges align with fields |
| Text fields / selects | 40px visual height; minimum 48px touch target | Shared leading/trailing insets and baseline |
| Icon buttons | 48 × 48 target | Icon optically centered in target |
| Checkbox / radio / switch | 20px indicator; 48px target | Indicator centered against label line |
| Chips | 32px visual pill; 48px target | Label and icon centered; wrapping uses shared gaps |
| Cards / surfaces | 16px standard content inset; 12px dense | Content aligns to declared parent column spans |
| Lists / navigation | 48px interactive row | Leading icon, label, and trailing action use stable tracks |
| Tables | 48px default row; 32px compact row | Header and body use identical column tracks |
| Dialogs / popovers | Tokenized widths and content padding | Title, body, and action edges align |
| Tabs / segmented controls | Shared control and target rules | Labels and indicators centered within equal or weighted tracks |

A control's visual shape may be 32px or 40px high while its hit target remains 48px. Do not shrink interactive targets to fit a narrow layout; reflow, wrap, scroll, or change the composition instead. Density may change whitespace, not the minimum touch target.

## 4. Alignment rules

1. Each screen has one page-grid origin. Neighboring sections must not invent independent left margins.
2. Align section headings, cards, fields, tables, and navigation to shared grid columns or explicit spans.
3. Use spacing tokens between components; avoid arbitrary one-off gaps.
4. Align text by typography baseline, not glyph bounding-box center.
5. Reserve stable icon slots so changing icon artwork does not shift labels.
6. Table header and body tracks must be identical; numeric values are trailing-aligned.
7. Components keep intrinsic sizes unless the parent explicitly assigns a span or stretch rule.
8. Recompute from logical viewport width on resize; never scale the whole UI non-uniformly.
9. Snap common edges, not each width independently, at the active display scale.

## 5. Verification gate

A component family is not considered aligned merely because it uses a token or passes a geometry unit test. Completion requires:

- Mathematical tests at every breakpoint and immediately around each boundary.
- Span-boundary tests proving no accumulated rounding error.
- Real gallery review at 320, 390, 600, 768, 905, 1024, 1240, 1366, 1600, and 1920 logical pixels.
- Visual regression screenshots at 100%, 125%, 150%, and 200% scale where supported.
- Light and dark theme checks, including hover, pressed, focused, disabled, selected, error, and loading states.
- No clipped content, accidental horizontal overflow, distorted aspect ratios, or inaccessible hit targets.

This contract defines the grid and the measurable component rules. The remaining visual audit must inspect every gallery component against these rules before declaring the system complete.
