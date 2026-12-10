# Yuktara UI column and component alignment system

**Status:** Canonical layout contract  
**Scope:** Every built-in component, application screen, example, and component-gallery specimen  
**Coordinate space:** Logical pixels; device scale is applied only during rasterization

This document defines the shared page grid and the component-level geometry rules. It extends the existing Yuktara Clarity visual system; it does not replace the 4px spacing scale, typography tokens, or component-specific intrinsic sizing.

## 1. Base spatial unit

Let the base unit be U = 4 logical pixels.

Use the shared spacing scale:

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

Component padding, layout gaps, page margins, and section spacing use these values unless a documented optical or platform constraint requires otherwise. Density may alter whitespace through `LayoutRules`; it must not reduce minimum interactive targets.

## 2. Responsive page grid

The page grid uses 4, 8, or 12 columns. Breakpoints are taken from the existing design tokens: 600, 905, 1240, and 1600 logical pixels.

| Width class | Viewport width | Columns | Base outer margin | Gutter |
|---|---:|---:|---:|---:|
| xs | 0–599 | 4 | 16 | 16 |
| sm | 600–904 | 8 | 24 | 16 |
| md | 905–1239 | 12 | 24 | 24 |
| lg | 1240–1599 | 12 | 32 | 24 |
| xl | 1600+ | 12 | 32 | 24 |

Wide content is centered and capped at 1200px in the lg range and 1440px in the xl range. The profile's base margin and gutter are 4px-grid multiples. When a capped content width is centered in an arbitrary viewport, the effective margin can be fractional or not divisible by four; keep it exact and snap its shared edges only at render time.

### Exact track equations

Let W be the viewport width, N the resolved column count, G the gutter,
M0 the profile's base outer margin, and Cmax the optional content-width cap.

```
C = max(0, W - 2 * M0)
if Cmax exists:
    C = min(C, Cmax)

M = (W - C) / 2
T = (C - (N - 1) * G) / N
column_x(i) = M + i * (T + G)
span_width(s) = s * T + (s - 1) * G
span_bounds(i, s) = (column_x(i), span_width(s))
```

M is the effective centered margin and T is the equal logical track width. If an
extremely narrow viewport cannot fit the profile gutters, the runtime reduces
the gutter only as much as needed to keep the grid within its content bounds.

### Fractional track widths are intentional

Do not round every track width independently. At arbitrary viewport widths, equal columns may be fractional logical pixels. Independent rounding would accumulate error and create uneven final gutters. Keep the layout equations exact in logical coordinates; snap shared rectangle edges to the physical device-pixel grid during rendering.

The 4px base grid governs margins, gutters, padding, and deliberate component spacing. It does not require every text baseline, glyph bound, border stroke, or fractional column track to be a multiple of four.

## 3. Component geometry contracts

All built-in components use the same spatial and interaction rules:

| Component family | Visual geometry | Alignment contract |
|---|---|---|
| Buttons | 32 / 40 / 48 high | Shared control baseline; horizontal padding from control metrics |
| Text fields and selects | 40 high by default | Same leading/trailing inset and baseline as medium buttons |
| Icon buttons | Minimum 48 × 48 target | 16 / 20 / 24 / 32 optical icon centered in target |
| Checkbox, radio, switch | 20px indicator; minimum 48px target | Indicator centered on the row's text line |
| Chips | 32px visual height | Centered in a minimum 48px interactive target |
| Cards and surfaces | 16px standard padding; 12px dense | Nested content follows the same 4px spacing scale |
| Lists and navigation | 48px minimum interactive row | Leading icon, label baseline, and trailing accessory share stable columns |
| Menus and tree items | 48px minimum row height and width | Option labels align to a common leading edge; disabled rows retain geometry |\n| Breadcrumbs and progress steps | 48 × 48 hit region | Text and 32px step indicators remain visually compact inside the target |
| Tables | 48px default row; 32px compact row | Header and body share the same column tracks; numeric content is trailing-aligned |
| Calendar | 48 × 48 date cells; 376px minimum surface | Seven equal columns with 4px gutters; date targets remain square |
| Dialogs and popovers | Tokenized widths and padding | Title, body, and actions use consistent content edges |
| Tabs and segmented controls | Shared control height and target rules | Labels and indicators are centered within equal or explicitly weighted tracks |

The calendar surface is 376px wide so seven 48px date targets and six 4px gutters fit inside its 8px side padding. The date-entry field remains 280px by default; its calendar popup uses the wider calendar surface.

A visual control may be smaller than its interactive target. Every built-in touch target is at least 48 × 48 logical pixels; documented desktop pointer-only utilities may use the compact pointer target. Never shrink the target to make a layout fit—reflow, wrap, scroll, or change the composition instead.

## 4. Alignment rules

1. Use a single page-grid origin for each screen. Do not calculate independent left margins for neighboring sections.
2. Align card edges, section headings, form fields, tables, and navigation content to the same grid columns or declared spans.
3. Use shared spacing tokens between components. Avoid arbitrary per-widget gaps.
4. Align control text by typography baseline, not by the visual center of glyph bounds.
5. Center icons optically inside their allocated slots; do not let icon artwork change the width of adjacent text columns.
6. Keep table header and body columns on identical tracks. Use explicit spans or weighted columns when data requires them.
7. Use intrinsic component dimensions by default. A card or button does not become full-width unless its parent layout assigns that span.
8. On resize, recompute the grid from logical viewport width. Do not scale the whole UI non-uniformly.

## 5. Runtime API

Use `Grid.for_viewport` when building a real page layout. It applies the resolved margins, column count, and gutters to the existing grid layout node. It preserves the full 4/8/12 track count even when a screen has fewer child components. Call it again when the logical viewport width changes:

```python
from yuktara_ui.native import Grid, LayoutRules

page_grid = Grid.for_viewport(
    children=components,
    viewport_width=window_width,
)
root = page_grid.build()

# Use the same metrics when an explicit column span is needed.
metrics = LayoutRules().column_grid(window_width)
x, width = metrics.span_bounds(start=2, span=3)
```

`ColumnGridMetrics` exposes the resolved breakpoint, column count, effective margin, gutter, content width, track width, column positions, and span bounds. The result is immutable and expressed in logical pixels.

## 6. Verification requirements

Every component family must be checked at the xs, sm, md, lg, and xl profiles, including exact breakpoint boundaries. The component gallery must be inspected at 100%, 125%, 150%, and 200% display scale where available.

Required checks:

- Grid equations and span bounds are tested at each breakpoint.
- Adjacent spans share the exact same boundary; no accumulated rounding drift.
- Component padding and gaps use the common spacing scale unless an exception is documented.
- Interactive targets remain at least 48 logical pixels for touch.
- Typography baselines remain aligned when controls have different visual heights.
- Layout reflows without clipping, horizontal overflow, or distorted aspect ratios.
- Light/dark themes and all component states preserve the same geometry.
- Skia golden images cover representative controls, surfaces, tables, navigation, and overlays.

A grid helper or a passing mathematical unit test does not by itself mean every component is visually aligned. Completion requires the component inventory, real gallery review, and regression coverage.
