# CPU renderer

`yuktara-renderer-cpu` is the first executable rendering backend. It is a deterministic software rasterizer intended for headless tests, golden-image infrastructure, and fallback rendering when a GPU backend is unavailable.

## Basic use

```rust
use yuktara_core::{Rect, Size};
use yuktara_renderer::{Color, DrawCommand, FrameInfo, Renderer, Scene};
use yuktara_renderer_cpu::CpuRenderer;

let mut renderer = CpuRenderer::new();
renderer.resize(FrameInfo {
    logical_size: Size::new(320.0, 200.0),
    physical_size: Size::new(640.0, 400.0),
    scale_factor: 2.0,
})?;

let mut scene = Scene::new();
scene.push(DrawCommand::FillRoundedRect {
    rect: Rect::new(16.0, 16.0, 180.0, 48.0),
    radius: 12.0,
    color: Color::rgba(0.12, 0.18, 0.24, 1.0),
});
renderer.render(&scene)?;
let rgba8_pixels = renderer.pixels();
# Ok::<(), yuktara_renderer::RenderError>(())
```

## Implemented operations

- Solid rectangles, rounded rectangles, rectangle strokes and line segments.
- Nested rectangular clipping with stack validation.
- Registered RGBA8 image resources, nearest-neighbor scaling and opacity.
- Logical-to-physical pixel scaling and subpixel edge coverage based on pixel centres.
- Linear-light source-over blending into an sRGBA8 framebuffer.
- Explicit errors for missing image resources, unsupported glyph rasterization and malformed clip stacks.
- A configurable maximum framebuffer allocation to prevent unbounded memory use.

Image resources are immutable and shared internally; drawing an image does not clone its pixel buffer.

## Deliberate limitations

This is not the final production renderer. It does not yet rasterize glyphs, perform font shaping, SVG, arbitrary path clipping, blur, shadows, filters, multisampling, HDR, GPU presentation, or accelerated image sampling. The renderer reports only the capabilities it actually provides. Unsupported operations return an error instead of being silently skipped.

The next renderer milestone is a text-capable software path and golden-image tests. A GPU backend will be added behind the same renderer contract after device/surface lifecycle and cross-platform compatibility are validated.
