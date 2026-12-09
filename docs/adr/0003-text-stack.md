# ADR 0003: Cross-platform text shaping and layout

- Status: Proposed for implementation
- Date: 2026-12-09
- Scope: Rust text shaping, font discovery/fallback, paragraph layout and glyph rasterization

## Context

Text is a first-class framework subsystem, not a renderer-specific feature. Yuktara must support multilingual UI and editing, including Latin, Hindi/Devanagari, Arabic with bidirectional text, emoji, font fallback, selection, caret movement and IME composition. The renderer contract must remain backend-neutral, and the same text model must work with desktop, Android, iOS and Web hosts.

The current renderer scene already carries positioned glyph runs. Each glyph run now identifies its font through a stable Yuktara `ResourceId`, so a backend can resolve the font independently of the shaping library.

## Candidates evaluated

### COSMIC Text 0.19.0

- Pure-Rust text handling with shaping, font discovery, fallback, layout, rasterization and editing in one integration.
- Uses HarfRust for shaping, fontdb for font discovery and optional Swash rasterization.
- Includes bidirectional layout, selection and editing APIs; the project documents a large multilingual UDHR editing test.
- Linux, macOS and Windows are listed as supported with the full feature set; other targets may need platform-specific font fallback.
- Dual MIT OR Apache-2.0.
- Declared MSRV: Rust 1.89.

Sources:
- https://docs.rs/cosmic-text/0.19.0/cosmic_text/
- https://docs.rs/crate/cosmic-text/0.19.0
- https://github.com/pop-os/cosmic-text/blob/main/CHANGELOG.md

### Parley 0.14.0

- Rich text layout with HarfRust, Fontique, Skrifa and ICU4X.
- Provides paragraph shaping, line breaking, bidi reordering, alignment, text selection and editing.
- Its latest release notes include line-edge reshaping, important for preserving correct contextual glyph forms in cursive scripts such as Arabic.
- Dual Apache-2.0 OR MIT.
- The 0.14.0 release declares a Rust 1.96 MSRV.

Sources:
- https://docs.rs/parley/latest/parley/
- https://github.com/linebender/parley
- https://github.com/linebender/parley/blob/main/CHANGELOG.md

## Decision

Use **COSMIC Text 0.19.0 as the first text-engine integration candidate**, behind a Yuktara-owned `yuktara-text` API. It provides the broadest initial vertical slice—shaping, fallback, paragraph layout, glyph rasterization and editing—while requiring a lower MSRV than the latest Parley release. This is a dependency decision for the first implementation, not permission for application components to depend directly on COSMIC Text types.

Keep the following boundaries:

1. Yuktara owns stable text styles, paragraph/document models, selection/caret semantics, IME contracts and renderer-facing glyph/resource IDs.
2. COSMIC Text is an internal engine adapter. Do not expose `cosmic_text::Buffer`, `FontSystem`, or `SwashCache` in the public Yuktara API.
3. Font discovery and fallback must be injectable. Desktop can start with system font discovery; Android, iOS and Web need explicit host-provided or bundled font sources and fallback policies.
4. Shape and layout in logical pixels. Convert to physical pixels only at the rasterization/cache boundary.
5. Cache shaped layouts and glyph masks by font identity, size, variation, hinting and scale; invalidate them when font resources or relevant style inputs change.
6. Convert shaped output into backend-neutral glyph runs. GPU and CPU renderers own raster upload/compositing; the CPU backend may continue returning an explicit unsupported-operation error until glyph-mask support is implemented.
7. Keep font licensing and font redistribution separate from the engine license. Never bundle system fonts or third-party fonts without reviewing their individual licenses.

## Required validation before calling text support production-ready

- Latin, Hindi/Devanagari conjuncts and matras, Arabic mixed-direction paragraphs, emoji and combining marks.
- Font fallback when the primary family lacks a glyph; missing-glyph diagnostics.
- Ligatures, variable font axes, weight/style selection, wrapping and line-height behavior.
- Caret movement, selection ranges, hit testing, copy/paste integration and IME preedit/commit.
- Font loading from system, bundled and host-provided sources.
- Pixel-golden tests at 1.0, 1.25, 1.5, 2.0 and 3.0 scale factors.
- Desktop CI plus Android, iOS and Web compile/host spikes.
- Memory and performance benchmarks for large paragraphs and repeated text updates.

## Consequences

- The workspace MSRV must be raised from Rust 1.86 to at least 1.89 when this dependency is integrated.
- The framework remains backend-independent; text rasterization is not tied to winit, wgpu or the CPU renderer.
- This ADR does not claim that the current CPU renderer can draw text. Glyph-run rendering remains a separate milestone.
- Revisit Parley if richer document editing, advanced line breaking or standards-level paragraph layout outgrows the first integration. Do not combine both engines in the production dependency graph without measured evidence.
