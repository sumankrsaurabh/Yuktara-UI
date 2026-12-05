# OKLCH color and nested superellipse rules

## Canonical color authoring

Yuktara's palette authoring space is **OKLCH**, not HSL. OKLCH separates perceptual
lightness (L), chroma (C), and hue (H), making palette ramps easier to tune without
the large perceived-brightness jumps common in HSL. Native rendering remains sRGB
for predictable Skia/display output; convert at the token boundary with chroma
reduction when a requested color falls outside the sRGB gamut.

- L is normalized from 0 to 1; C is a non-negative OKLCH chroma value; H is degrees.
- Generate ramps by changing L while holding hue and a controlled chroma range.
- Do not assume equal numeric chroma is equally vivid for every hue; always gamut-map.
- Keep semantic roles (foreground, muted, outline, focus, success, warning, danger)
  separate from brand ramps.
- Audit final rendered sRGB pairs for WCAG contrast. OKLCH perceptual uniformity is
  not a replacement for contrast testing.
- Preserve alpha independently; composite translucent state layers in sRGB.

The native helper API is `OKLCH(L, C, H, alpha=1)`, `OKLCH.from_srgb(...)`,
`to_srgb()`, and `oklch_scale(hue, chroma, lightness_values)`.

## Nested superellipse geometry

All native rounded surfaces use the existing Lamé superellipse (exponent 4).
Corner radii are normalized proportionally when adjacent corners overlap.

For a child surface inset by padding p inside a parent radius R:

- If p is less than R/2, the child may follow the inset curve:
  `inner = min(child_declared, max(0, R - p))`.
- If p is greater than or equal to R/2, restore the child's declared/original
  radius. Do not keep shrinking it toward a square corner.
- The parent clip remains authoritative, so restoring a child's radius cannot
  paint outside the parent.
- Apply the same resolved geometry to fill, stroke, gradient, image clip, shadow
  mask and descendant clipping. Never calculate each layer independently.

The rule applies per corner, not only as a single uniform radius. Zero-radius edges
stay square and true circular primitives remain circles.
