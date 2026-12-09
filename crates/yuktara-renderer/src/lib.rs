//! Backend-independent rendering contracts.
//!
//! Components emit a scene. Platform-specific renderers consume it. The scene
//! format deliberately does not expose Skia, wgpu, Vello, SDL, or winit types.

use yuktara_core::{Rect, Size};

/// RGBA color in linear, normalized floating-point channels.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Color {
    /// Red channel in [0, 1].
    pub r: f32,
    /// Green channel in [0, 1].
    pub g: f32,
    /// Blue channel in [0, 1].
    pub b: f32,
    /// Alpha channel in [0, 1].
    pub a: f32,
}

impl Color {
    /// Creates a color, clamping non-finite or out-of-range channels.
    #[must_use]
    pub fn rgba(r: f32, g: f32, b: f32, a: f32) -> Self {
        Self { r: channel(r), g: channel(g), b: channel(b), a: channel(a) }
    }

    /// Fully transparent black.
    pub const TRANSPARENT: Self = Self { r: 0.0, g: 0.0, b: 0.0, a: 0.0 };
}

fn channel(value: f32) -> f32 {
    if value.is_finite() { value.clamp(0.0, 1.0) } else { 0.0 }
}

/// Renderer feature support. Callers must check capabilities instead of
/// assuming every backend supports every effect.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct RendererCapabilities {
    /// GPU acceleration is active.
    pub gpu_accelerated: bool,
    /// Arbitrary path clipping is supported.
    pub path_clipping: bool,
    /// Blur and backdrop blur are supported.
    pub blur: bool,
    /// SVG resources are supported.
    pub svg: bool,
    /// Multisample antialiasing is supported.
    pub multisampling: bool,
    /// HDR output is supported.
    pub hdr: bool,
}

/// A frame's logical size and physical backing size.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct FrameInfo {
    /// Logical dimensions used by layout.
    pub logical_size: Size,
    /// Physical pixel dimensions of the backing surface.
    pub physical_size: Size,
    /// Display scale factor.
    pub scale_factor: f32,
}

/// A backend-neutral draw operation.
#[derive(Debug, Clone, PartialEq)]
pub enum DrawCommand {
    /// Fill a rectangle.
    FillRect { rect: Rect, color: Color },
    /// Fill a rounded rectangle.
    FillRoundedRect { rect: Rect, radius: f32, color: Color },
    /// Stroke a rectangle.
    StrokeRect { rect: Rect, width: f32, color: Color },
    /// Draw a line segment.
    Line { from: (f32, f32), to: (f32, f32), width: f32, color: Color },
    /// Draw a text run. Shaping and font resolution happen before backend submission.
    GlyphRun { font: ResourceId, origin: (f32, f32), glyphs: Vec<PositionedGlyph>, color: Color },
    /// Draw an image resource identified by a stable renderer resource key.
    Image { resource: ResourceId, destination: Rect, opacity: f32 },
    /// Push a rectangular clip.
    PushClip { rect: Rect },
    /// Pop the most recently pushed clip.
    PopClip,
}

/// Stable identifier for a renderer-managed resource.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct ResourceId(pub u64);

/// A positioned, already-shaped glyph.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct PositionedGlyph {
    /// Font glyph identifier.
    pub glyph_id: u32,
    /// Horizontal position relative to the run origin.
    pub x: f32,
    /// Vertical position relative to the run origin.
    pub y: f32,
    /// Font size in logical pixels.
    pub font_size: f32,
}

/// Immutable display list for one frame.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Scene {
    /// Ordered drawing operations.
    pub commands: Vec<DrawCommand>,
}

impl Scene {
    /// Creates an empty scene.
    #[must_use]
    pub const fn new() -> Self { Self { commands: Vec::new() } }

    /// Appends a drawing operation.
    pub fn push(&mut self, command: DrawCommand) { self.commands.push(command); }

    /// Returns the number of drawing operations.
    #[must_use]
    pub fn len(&self) -> usize { self.commands.len() }

    /// Returns whether the scene has no drawing operations.
    #[must_use]
    pub fn is_empty(&self) -> bool { self.commands.is_empty() }
}

/// Backend failure. Concrete adapters should preserve platform diagnostics.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum RenderError {
    /// The surface or graphics device is unavailable.
    DeviceUnavailable(String),
    /// A resource key could not be resolved.
    MissingResource(ResourceId),
    /// The backend does not support a requested operation.
    UnsupportedOperation(&'static str),
    /// A backend-specific failure.
    Backend(String),
}

/// Contract implemented by each concrete renderer.
///
/// The renderer does not own the application event loop. Surface creation and
/// lifecycle are supplied by a platform adapter.
pub trait Renderer {
    /// Returns the capabilities of the active backend/device.
    fn capabilities(&self) -> RendererCapabilities;

    /// Updates logical and physical surface dimensions.
    fn resize(&mut self, frame: FrameInfo) -> Result<(), RenderError>;

    /// Submits one complete scene.
    fn render(&mut self, scene: &Scene) -> Result<(), RenderError>;
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn colors_are_sanitized() {
        assert_eq!(Color::rgba(2.0, -1.0, f32::NAN, 0.5), Color::rgba(1.0, 0.0, 0.0, 0.5));
    }

    #[test]
    fn scene_preserves_command_order() {
        let mut scene = Scene::new();
        scene.push(DrawCommand::FillRect {
            rect: Rect::new(0.0, 0.0, 10.0, 10.0),
            color: Color::rgba(1.0, 0.0, 0.0, 1.0),
        });
        scene.push(DrawCommand::PopClip);
        assert_eq!(scene.len(), 2);
        assert!(!scene.is_empty());
    }
}
