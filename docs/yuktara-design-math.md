# Yuktara UI design math

This document is the canonical mathematical contract for native UI geometry.
All values are logical pixels until the renderer maps them to device pixels.

## Base grid and scale

- Base unit: `U = 4 px`.
- Spacing: `space(n) = U × n`, where `n ∈ {1, 2, 3, 4, 6, 8, 12, 16, 24}`.
- Logical snapping: `snap(v) = U × round(v / U)`.
- Device snapping: `pixel_snap(v, s) = round(v × s) / s`.

## Responsive column grid

The canonical page grid is 4 columns below 600px, 8 columns from 600px,
and 12 columns from 905px. At 1240px and 1600px, content is capped at
1200px and 1440px respectively. Profile margins and gutters are 4px-grid
multiples. See [Yuktara UI column and component alignment system](yuktara-grid-system.md)
for the exact profile table, span equations, and component contracts.

For a resolved grid with content width C, N columns, and gutter G:

```
track_width = (C - (N - 1) * G) / N
column_x(i) = effective_margin + i * (track_width + G)
span_width(s) = s * track_width + (s - 1) * G
```

Track widths remain fractional when required by the viewport. Snap shared
rectangle edges at the device scale; never round each track independently.

## Device-pixel geometry

For display scale s, snap logical coordinates with
`pixel_snap(v, s) = round(v × s) / s`. Snap rectangle edges independently
and derive dimensions from the snapped edges, rather than rounding x/y/width/
height independently; this prevents one-pixel gaps from accumulated rounding.

For a stroke of logical width w, compute its physical width
`wₚ = w × s`. When wₚ is integral, align the stroke center to a half-pixel
for odd physical widths and a whole pixel for even physical widths. Fractional
physical widths use ordinary coordinate snapping. This keeps crisp 1 px
strokes at 1× and 2× scales without distorting non-integral strokes.

## Control metrics

Canonical heights are 32, 40 and 48 px. For a height H:

```
font   = round(0.375 H)
line   = snap(1.4 font)
padX   = snap(0.4 H)
padY   = (H - line) / 2
icon   = line
gap    = padX / 2
radius = 0.3 H
hit    = max(H, 48)
```

**Specification correction:** the supplied table says horizontal padding is 12/16/20 px, but the accompanying formula says `snap(0.1 H)`. That formula evaluates to 4/4/4 px on a 4 px grid, not the table values. Using `snap(0.375 H)` also fails at 48 px because 18 px is a half-step under Python's ties-to-even rounding. This implementation preserves the table's 12/16/20 px values with `snap(0.4 H)`. The table is treated as the intended visual contract.

## Typography

```
font_size(n) = round(16 × 1.2ⁿ),  -2 ≤ n ≤ 6
line_height(f, n) = snap(f × (1.5 - 0.1 × clamp(n, 0, 5)))
tracking_em(f) = -0.0223 + 0.185 × exp(-0.1745 f)
baseline(top, H, capHeight) = top + (H + capHeight) / 2
```

## Elevation and shadow tokens

Elevation levels are integers e ∈ {0, 1, 2, 3, 4, 5}. Each non-zero
level uses two black shadow contributions:

```
ambient: sigma = 2√e,     offsetY = 0,       alpha = min(0.12, 0.024e)
key:     sigma = 1.25√e,  offsetY = 0.5e,    alpha = min(0.18, 0.036e)
```

Level 0 emits no shadow. Sigma and offset are logical pixels and scale with
the renderer's uniform content transform. Alpha is composited independently
for each layer. The renderer draws both layers using the same N=5 superellipse
path used for surface fills and clipping.

## Shape geometry

- Superellipse exponent: `N = 5`.
- Smoothing: `SIGMA = 0.6`.
- Corner extent: `e = min(r × (1 + SIGMA), min(w, h) / 2)`.
- Parametric corner points follow the approved squircle equation:
  `dx = e × (1 - cos(t)^(2/N))`,
  `dy = e × (1 - sin(t)^(2/N))`, for `0 ≤ t ≤ π/2`.
- Border paths must be inset by the stroke width and use the same centerline geometry. Fill, stroke, focus, clip and image-mask paths must share this geometry.
- Nested radius helper: `inner_radius(R, p) = max(R - p, U)`. Parent clipping remains authoritative.
- Card radii: 12, 16, 24 and 28 px.

The renderer samples the curve with 24 segments per corner. This is a deterministic approximation of the parametric curve; the sampling density can be increased if pixel-difference tests show visible faceting at high display scales.

## Renderer contract

All coordinates remain in logical units through layout. Before rasterization, edges are snapped using the active device scale. The shared Skia path uses N=5 and SIGMA=0.6 for fills and rounded clips; no circular RRect is used for rounded component corners.

## Implementation status

- [x] Canonical mathematical token module and public exports.
- [x] N=5, sigma=0.6 shared Skia superellipse path.
- [x] Unit coverage for spacing, control metrics, type scale, radii and pixel snapping.
- [x] CPU raster coverage for actual superellipse corner pixels.
- [x] Button and TextField use shared control metrics; Card and Surface use shared spacing and shape tokens.\n- [ ] Complete the built-in component geometry audit and visual regression pass across all grid profiles.
- [ ] Generate semantic light/dark OKLCH tonal palettes from source brand colors.
- [ ] Standardize elevation/shadow tokens and render shadows from shared masks.
- [ ] Apply device-pixel snapping to every renderer primitive and text baseline.
