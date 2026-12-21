# ADR-005: RenderBackend Is the Runtime Boundary; Skia Remains the Default

**Status:** Proposed for Framework 2.0; incremental implementation required.  
**Date:** 2026-12-13

## Context

`RenderBackend` defines basic immediate drawing and
`LayoutTreePainter` consumes it. Optional renderer methods are generally
detected with `getattr`; shaped glyph runs require a concrete optional method.
`NativeRuntime` checks `SkiaRenderer` for text-measurer construction and resize,
while `DesktopApp` creates `SkiaRenderer` and SDL presentation directly.

## Decision

Retain `RenderBackend` as the runtime and painter boundary and keep
`SkiaRenderer` as the default implementation. Move concrete Skia setup to the
desktop adapter and formalize optional capabilities (text measurement,
resizing, shaped text, image/effects) as explicit protocols or injected
services. Do not replace Skia.

## Alternatives considered

- Type the whole runtime directly to `SkiaRenderer`: rejected because it
  defeats headless/fake backends and the existing protocol.
- Replace `RenderBackend` with a large mandatory protocol: rejected because
  optional GPU, shaping, blur, and image features should not be required for a
  minimal backend.
- Replace Skia: rejected because the existing renderer provides the current
  raster, text, image, SVG, and optional GPU path; no measured reason justifies
  replacement.

## Reasoning and consequences

Capability-specific contracts make backend requirements visible without
forcing every renderer to implement every effect. Unsupported required
operations must continue to fail explicitly rather than silently degrade.

## Migration impact

Add fake-backend tests and capability conformance tests first. Inject a text
measurer and route resize through a capability before removing
`isinstance(SkiaRenderer)` branches. Keep `DesktopApp`'s current Skia default
and preserve its explicit renderer option.
