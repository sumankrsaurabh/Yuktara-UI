//! Deterministic CPU raster renderer.
//!
//! This backend is intended for headless tests, software fallback, and
//! validating scene output before a GPU backend is available. Coordinates in
//! scenes are logical pixels; the renderer rasterizes to physical pixels.

use std::collections::HashMap;
use std::sync::Arc;

use yuktara_core::{Point, Rect, Size};
use yuktara_renderer::{
    Color, DrawCommand, FrameInfo, RenderError, Renderer, RendererCapabilities,
    ResourceId, Scene,
};

/// Maximum default CPU framebuffer allocation, in pixels.
pub const DEFAULT_MAX_PIXELS: usize = 16_777_216;

/// Maximum nested rectangular clips accepted in a single scene.
pub const MAX_CLIP_DEPTH: usize = 256;

/// An immutable straight-alpha sRGBA image resource.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CpuImage {
    width: u32,
    height: u32,
    pixels: Vec<u8>,
}

impl CpuImage {
    /// Creates an image from row-major RGBA8 bytes.
    pub fn new(width: u32, height: u32, pixels: Vec<u8>) -> Result<Self, RenderError> {
        let expected = usize::try_from(width)
            .ok()
            .and_then(|w| usize::try_from(height).ok().and_then(|h| w.checked_mul(h)))
            .and_then(|pixels| pixels.checked_mul(4))
            .ok_or_else(|| RenderError::Backend("image dimensions overflow".to_owned()))?;
        if width == 0 || height == 0 || pixels.len() != expected {
            return Err(RenderError::Backend("invalid CPU image dimensions or pixel data length".to_owned()));
        }
        Ok(Self { width, height, pixels })
    }

    /// Returns the image dimensions in pixels.
    #[must_use]
    pub const fn dimensions(&self) -> (u32, u32) { (self.width, self.height) }
}

/// A software renderer with a readable RGBA8 framebuffer.
pub struct CpuRenderer {
    frame: FrameInfo,
    width: usize,
    height: usize,
    max_pixels: usize,
    pixels: Vec<u8>,
    images: HashMap<ResourceId, Arc<CpuImage>>,
}

impl Default for CpuRenderer {
    fn default() -> Self { Self::new() }
}

impl CpuRenderer {
    /// Creates an empty renderer with a conservative framebuffer allocation limit.
    #[must_use]
    pub fn new() -> Self { Self::with_max_pixels(DEFAULT_MAX_PIXELS) }

    /// Creates a renderer with an explicit maximum framebuffer pixel count.
    #[must_use]
    pub fn with_max_pixels(max_pixels: usize) -> Self {
        Self {
            frame: FrameInfo {
                logical_size: Size::default(),
                physical_size: Size::default(),
                scale_factor: 1.0,
            },
            width: 0,
            height: 0,
            max_pixels: max_pixels.max(1),
            pixels: Vec::new(),
            images: HashMap::new(),
        }
    }

    /// Returns the framebuffer dimensions in physical pixels.
    #[must_use]
    pub const fn dimensions(&self) -> (usize, usize) { (self.width, self.height) }

    /// Returns the framebuffer as row-major sRGBA8 bytes.
    #[must_use]
    pub fn pixels(&self) -> &[u8] { &self.pixels }

    /// Returns one pixel in sRGBA8 format, or None outside the framebuffer.
    #[must_use]
    pub fn pixel(&self, x: usize, y: usize) -> Option<[u8; 4]> {
        if x >= self.width || y >= self.height { return None; }
        let offset = (y * self.width + x) * 4;
        Some(self.pixels[offset..offset + 4].try_into().expect("four-byte pixel"))
    }

    /// Registers or replaces an image resource.
    pub fn register_image(&mut self, id: ResourceId, image: CpuImage) {
        self.images.insert(id, Arc::new(image));
    }

    /// Removes an image resource.
    pub fn remove_image(&mut self, id: ResourceId) -> bool {
        self.images.remove(&id).is_some()
    }

    fn validate_scene(&self, scene: &Scene) -> Result<(), RenderError> {
        let mut depth = 0_usize;
        for command in &scene.commands {
            match command {
                DrawCommand::FillRect { rect, .. } => validate_rect(*rect)?,
                DrawCommand::FillRoundedRect { rect, radius, .. } => {
                    validate_rect(*rect)?;
                    validate_non_negative(*radius, "rounded rectangle radius")?;
                }
                DrawCommand::StrokeRect { rect, width, .. } => {
                    validate_rect(*rect)?;
                    validate_non_negative(*width, "stroke width")?;
                }
                DrawCommand::Line { from, to, width, .. } => {
                    for coordinate in [from.0, from.1, to.0, to.1] {
                        if !coordinate.is_finite() {
                            return Err(RenderError::Backend("line coordinates must be finite".to_owned()));
                        }
                    }
                    validate_non_negative(*width, "line width")?;
                }
                DrawCommand::Image { resource, destination, opacity } => {
                    validate_rect(*destination)?;
                    if !opacity.is_finite() {
                        return Err(RenderError::Backend("image opacity must be finite".to_owned()));
                    }
                    if !self.images.contains_key(resource) {
                        return Err(RenderError::MissingResource(*resource));
                    }
                }
                DrawCommand::PushClip { rect } => {
                    validate_rect(*rect)?;
                    depth += 1;
                    if depth > MAX_CLIP_DEPTH {
                        return Err(RenderError::Backend("scene exceeded maximum clip nesting".to_owned()));
                    }
                }
                DrawCommand::GlyphRun { .. } => {
                    return Err(RenderError::UnsupportedOperation("CPU glyph rasterization is not available yet"));
                }
                DrawCommand::PopClip => {
                    if depth == 0 {
                        return Err(RenderError::Backend("scene popped the root clip".to_owned()));
                    }
                    depth -= 1;
                }
            }
        }
        if depth != 0 {
            return Err(RenderError::Backend("scene ended with unbalanced clip stack".to_owned()));
        }
        Ok(())
    }

    fn viewport(&self) -> Rect {
        Rect::new(0.0, 0.0, self.frame.logical_size.width, self.frame.logical_size.height)
    }

    fn raster_bounds(&self, rect: Rect, clip: Rect) -> Option<(usize, usize, usize, usize)> {
        let visible = rect.intersection(clip)?.intersection(self.viewport())?;
        let scale = valid_scale(self.frame.scale_factor);
        let x0 = (visible.origin.x * scale).floor().max(0.0) as usize;
        let y0 = (visible.origin.y * scale).floor().max(0.0) as usize;
        let x1 = (visible.right() * scale).ceil().max(0.0).min(self.width as f32) as usize;
        let y1 = (visible.bottom() * scale).ceil().max(0.0).min(self.height as f32) as usize;
        (x1 > x0 && y1 > y0).then_some((x0, y0, x1, y1))
    }

    fn blend(&mut self, x: usize, y: usize, color: Color, opacity: f32) {
        let alpha = finite_channel(color.a) * finite_channel(opacity);
        if alpha <= 0.0 { return; }
        let offset = (y * self.width + x) * 4;
        let destination_alpha = f32::from(self.pixels[offset + 3]) / 255.0;
        let out_alpha = alpha + destination_alpha * (1.0 - alpha);
        let source = [
            finite_channel(color.r),
            finite_channel(color.g),
            finite_channel(color.b),
        ];
        for (channel, source_value) in source.into_iter().enumerate() {
            let destination = srgb_to_linear(f32::from(self.pixels[offset + channel]) / 255.0);
            let out = if out_alpha == 0.0 {
                0.0
            } else {
                (source_value * alpha + destination * destination_alpha * (1.0 - alpha)) / out_alpha
            };
            self.pixels[offset + channel] = (linear_to_srgb(out) * 255.0).round() as u8;
        }
        self.pixels[offset + 3] = (out_alpha * 255.0).round() as u8;
    }

    fn fill_rect(&mut self, rect: Rect, clip: Rect, color: Color) {
        let Some((x0, y0, x1, y1)) = self.raster_bounds(rect, clip) else { return; };
        let scale = valid_scale(self.frame.scale_factor);
        for y in y0..y1 {
            for x in x0..x1 {
                let point = Point::new((x as f32 + 0.5) / scale, (y as f32 + 0.5) / scale);
                if rect.contains(point) && clip.contains(point) {
                    self.blend(x, y, color, 1.0);
                }
            }
        }
    }

    fn fill_rounded_rect(&mut self, rect: Rect, radius: f32, clip: Rect, color: Color) {
        let Some((x0, y0, x1, y1)) = self.raster_bounds(rect, clip) else { return; };
        let scale = valid_scale(self.frame.scale_factor);
        let radius = radius.max(0.0).min(rect.size.width.min(rect.size.height) * 0.5);
        let radius_squared = radius * radius;
        for y in y0..y1 {
            for x in x0..x1 {
                let point = Point::new((x as f32 + 0.5) / scale, (y as f32 + 0.5) / scale);
                let nearest_x = point.x.clamp(rect.origin.x + radius, rect.right() - radius);
                let nearest_y = point.y.clamp(rect.origin.y + radius, rect.bottom() - radius);
                let dx = point.x - nearest_x;
                let dy = point.y - nearest_y;
                if rect.contains(point)
                    && clip.contains(point)
                    && (dx * dx + dy * dy <= radius_squared || radius == 0.0)
                {
                    self.blend(x, y, color, 1.0);
                }
            }
        }
    }

    fn stroke_rect(&mut self, rect: Rect, width: f32, clip: Rect, color: Color) {
        let stroke = width.max(0.0);
        if stroke == 0.0 { return; }
        let Some((x0, y0, x1, y1)) = self.raster_bounds(rect, clip) else { return; };
        let scale = valid_scale(self.frame.scale_factor);
        for y in y0..y1 {
            for x in x0..x1 {
                let point = Point::new((x as f32 + 0.5) / scale, (y as f32 + 0.5) / scale);
                let on_edge = point.x - rect.origin.x < stroke
                    || rect.right() - point.x <= stroke
                    || point.y - rect.origin.y < stroke
                    || rect.bottom() - point.y <= stroke;
                if rect.contains(point) && clip.contains(point) && on_edge {
                    self.blend(x, y, color, 1.0);
                }
            }
        }
    }

    fn draw_line(&mut self, from: (f32, f32), to: (f32, f32), width: f32, clip: Rect, color: Color) {
        let half = width.max(0.0) * 0.5;
        if half == 0.0 { return; }
        let min_x = from.0.min(to.0) - half;
        let min_y = from.1.min(to.1) - half;
        let max_x = from.0.max(to.0) + half;
        let max_y = from.1.max(to.1) + half;
        let Some((x0, y0, x1, y1)) = self.raster_bounds(
            Rect::new(min_x, min_y, max_x - min_x, max_y - min_y), clip,
        ) else { return; };
        let scale = valid_scale(self.frame.scale_factor);
        let dx = to.0 - from.0;
        let dy = to.1 - from.1;
        let length_squared = dx * dx + dy * dy;
        for y in y0..y1 {
            for x in x0..x1 {
                let px = (x as f32 + 0.5) / scale - from.0;
                let py = (y as f32 + 0.5) / scale - from.1;
                let t = if length_squared == 0.0 {
                    0.0
                } else {
                    ((px * dx + py * dy) / length_squared).clamp(0.0, 1.0)
                };
                let distance_x = px - dx * t;
                let distance_y = py - dy * t;
                let point = Point::new((x as f32 + 0.5) / scale, (y as f32 + 0.5) / scale);
                if clip.contains(point)
                    && distance_x * distance_x + distance_y * distance_y <= half * half
                {
                    self.blend(x, y, color, 1.0);
                }
            }
        }
    }

    fn draw_image(&mut self, id: ResourceId, destination: Rect, opacity: f32, clip: Rect) -> Result<(), RenderError> {
        let image = Arc::clone(self.images.get(&id).ok_or(RenderError::MissingResource(id))?);
        let Some((x0, y0, x1, y1)) = self.raster_bounds(destination, clip) else { return Ok(()); };
        let scale = valid_scale(self.frame.scale_factor);
        for y in y0..y1 {
            for x in x0..x1 {
                let logical_x = (x as f32 + 0.5) / scale;
                let logical_y = (y as f32 + 0.5) / scale;
                let point = Point::new(logical_x, logical_y);
                if !destination.contains(point) || !clip.contains(point) {
                    continue;
                }
                let u = ((logical_x - destination.origin.x) / destination.size.width).clamp(0.0, 1.0);
                let v = ((logical_y - destination.origin.y) / destination.size.height).clamp(0.0, 1.0);
                let source_x = ((u * image.width as f32).floor() as usize).min(image.width as usize - 1);
                let source_y = ((v * image.height as f32).floor() as usize).min(image.height as usize - 1);
                let offset = (source_y * image.width as usize + source_x) * 4;
                let color = Color::rgba(
                    srgb_to_linear(f32::from(image.pixels[offset]) / 255.0),
                    srgb_to_linear(f32::from(image.pixels[offset + 1]) / 255.0),
                    srgb_to_linear(f32::from(image.pixels[offset + 2]) / 255.0),
                    f32::from(image.pixels[offset + 3]) / 255.0,
                );
                self.blend(x, y, color, opacity.clamp(0.0, 1.0));
            }
        }
        Ok(())
    }
}

impl Renderer for CpuRenderer {
    fn capabilities(&self) -> RendererCapabilities {
        RendererCapabilities {
            gpu_accelerated: false,
            path_clipping: false,
            blur: false,
            svg: false,
            multisampling: false,
            hdr: false,
        }
    }

    fn resize(&mut self, frame: FrameInfo) -> Result<(), RenderError> {
        finite_dimension(frame.logical_size.width)?;
        finite_dimension(frame.logical_size.height)?;
        let width = finite_dimension(frame.physical_size.width)?;
        let height = finite_dimension(frame.physical_size.height)?;
        let pixels = width.checked_mul(height)
            .ok_or_else(|| RenderError::DeviceUnavailable("framebuffer dimensions overflow".to_owned()))?;
        if pixels > self.max_pixels {
            return Err(RenderError::DeviceUnavailable(format!(
                "CPU framebuffer request ({width} × {height}) exceeds limit of {} pixels",
                self.max_pixels,
            )));
        }
        let byte_len = pixels.checked_mul(4)
            .ok_or_else(|| RenderError::DeviceUnavailable("framebuffer byte size overflow".to_owned()))?;
        self.pixels.resize(byte_len, 0);
        self.width = width;
        self.height = height;
        self.frame = frame;
        self.frame.scale_factor = valid_scale(frame.scale_factor);
        Ok(())
    }

    fn render(&mut self, scene: &Scene) -> Result<(), RenderError> {
        self.validate_scene(scene)?;
        self.pixels.fill(0);
        let mut clips = vec![self.viewport()];
        for command in &scene.commands {
            let clip = *clips.last().expect("viewport clip is always present");
            match command {
                DrawCommand::FillRect { rect, color } => self.fill_rect(*rect, clip, *color),
                DrawCommand::FillRoundedRect { rect, radius, color } => {
                    self.fill_rounded_rect(*rect, *radius, clip, *color);
                }
                DrawCommand::StrokeRect { rect, width, color } => {
                    self.stroke_rect(*rect, *width, clip, *color);
                }
                DrawCommand::Line { from, to, width, color } => {
                    self.draw_line(*from, *to, *width, clip, *color);
                }
                DrawCommand::Image { resource, destination, opacity } => {
                    self.draw_image(*resource, *destination, *opacity, clip)?;
                }
                DrawCommand::PushClip { rect } => {
                    let next = clip.intersection(*rect).unwrap_or_default();
                    clips.push(next);
                }
                DrawCommand::PopClip => {
                    if clips.len() == 1 {
                        return Err(RenderError::Backend("scene popped the root clip".to_owned()));
                    }
                    clips.pop();
                }
                DrawCommand::GlyphRun { .. } => {
                    return Err(RenderError::UnsupportedOperation("CPU glyph rasterization is not available yet"));
                }
            }
        }
        if clips.len() != 1 {
            return Err(RenderError::Backend("scene ended with unbalanced clip stack".to_owned()));
        }
        Ok(())
    }
}

fn validate_rect(rect: Rect) -> Result<(), RenderError> {
    for value in [rect.origin.x, rect.origin.y, rect.size.width, rect.size.height] {
        if !value.is_finite() {
            return Err(RenderError::Backend("rectangle coordinates and dimensions must be finite".to_owned()));
        }
    }
    if rect.size.width < 0.0 || rect.size.height < 0.0 {
        return Err(RenderError::Backend("rectangle dimensions cannot be negative".to_owned()));
    }
    Ok(())
}

fn validate_non_negative(value: f32, label: &str) -> Result<(), RenderError> {
    if !value.is_finite() || value < 0.0 {
        return Err(RenderError::Backend(format!("{label} must be finite and non-negative")));
    }
    Ok(())
}

fn finite_dimension(value: f32) -> Result<usize, RenderError> {
    if !value.is_finite() || value < 0.0 || value > usize::MAX as f32 {
        return Err(RenderError::DeviceUnavailable("invalid framebuffer dimension".to_owned()));
    }
    Ok(value.ceil() as usize)
}

fn finite_channel(value: f32) -> f32 {
    if value.is_finite() { value.clamp(0.0, 1.0) } else { 0.0 }
}

fn valid_scale(value: f32) -> f32 {
    if value.is_finite() && value > 0.0 { value } else { 1.0 }
}

fn srgb_to_linear(value: f32) -> f32 {
    if value <= 0.04045 { value / 12.92 } else { ((value + 0.055) / 1.055).powf(2.4) }
}

fn linear_to_srgb(value: f32) -> f32 {
    let value = value.clamp(0.0, 1.0);
    if value <= 0.003_130_8 { value * 12.92 } else { 1.055 * value.powf(1.0 / 2.4) - 0.055 }
}

#[cfg(test)]
mod tests {
    use super::*;
    use yuktara_core::Rect;
    use yuktara_renderer::{DrawCommand, FrameInfo, Scene};

    fn frame(logical: Size, physical: Size, scale: f32) -> FrameInfo {
        FrameInfo { logical_size: logical, physical_size: physical, scale_factor: scale }
    }

    #[test]
    fn rasterizes_logical_rectangles_at_physical_scale() {
        let mut renderer = CpuRenderer::new();
        renderer.resize(frame(Size::new(4.0, 4.0), Size::new(8.0, 8.0), 2.0)).unwrap();
        let mut scene = Scene::new();
        scene.push(DrawCommand::FillRect {
            rect: Rect::new(1.0, 1.0, 2.0, 2.0),
            color: Color::rgba(1.0, 0.0, 0.0, 1.0),
        });
        renderer.render(&scene).unwrap();
        assert_eq!(renderer.dimensions(), (8, 8));
        assert_eq!(renderer.pixel(2, 2), Some([255, 0, 0, 255]));
        assert_eq!(renderer.pixel(1, 1), Some([0, 0, 0, 0]));
    }

    #[test]
    fn clips_are_nested_and_balanced() {
        let mut renderer = CpuRenderer::new();
        renderer.resize(frame(Size::new(8.0, 8.0), Size::new(8.0, 8.0), 1.0)).unwrap();
        let mut scene = Scene::new();
        scene.push(DrawCommand::PushClip { rect: Rect::new(2.0, 2.0, 3.0, 3.0) });
        scene.push(DrawCommand::FillRect {
            rect: Rect::new(0.0, 0.0, 8.0, 8.0),
            color: Color::rgba(0.0, 1.0, 0.0, 1.0),
        });
        scene.push(DrawCommand::PopClip);
        renderer.render(&scene).unwrap();
        assert_eq!(renderer.pixel(2, 2), Some([0, 255, 0, 255]));
        assert_eq!(renderer.pixel(1, 1), Some([0, 0, 0, 0]));
    }

    #[test]
    fn image_resources_are_scaled_and_alpha_blended() {
        let mut renderer = CpuRenderer::new();
        renderer.resize(frame(Size::new(2.0, 1.0), Size::new(2.0, 1.0), 1.0)).unwrap();
        renderer.register_image(ResourceId(7), CpuImage::new(1, 1, vec![0, 0, 255, 255]).unwrap());
        let mut scene = Scene::new();
        scene.push(DrawCommand::Image {
            resource: ResourceId(7),
            destination: Rect::new(0.0, 0.0, 2.0, 1.0),
            opacity: 1.0,
        });
        renderer.render(&scene).unwrap();
        assert_eq!(renderer.pixel(1, 0), Some([0, 0, 255, 255]));
    }

    #[test]
    fn fractional_rectangles_do_not_paint_outside_pixel_centres() {
        let mut renderer = CpuRenderer::new();
        renderer.resize(frame(Size::new(4.0, 4.0), Size::new(4.0, 4.0), 1.0)).unwrap();
        let mut scene = Scene::new();
        scene.push(DrawCommand::FillRect {
            rect: Rect::new(1.2, 1.2, 1.6, 1.6),
            color: Color::rgba(1.0, 0.0, 0.0, 1.0),
        });
        renderer.render(&scene).unwrap();
        assert_eq!(renderer.pixel(0, 1), Some([0, 0, 0, 0]));
        assert_eq!(renderer.pixel(1, 1), Some([255, 0, 0, 255]));
        assert_eq!(renderer.pixel(2, 2), Some([255, 0, 0, 255]));
        assert_eq!(renderer.pixel(3, 2), Some([0, 0, 0, 0]));
    }

    #[test]
    fn rounded_rect_respects_corner_radius_and_stroke_is_inside_bounds() {
        let mut renderer = CpuRenderer::new();
        renderer.resize(frame(Size::new(6.0, 6.0), Size::new(6.0, 6.0), 1.0)).unwrap();
        let mut scene = Scene::new();
        scene.push(DrawCommand::FillRoundedRect {
            rect: Rect::new(0.0, 0.0, 4.0, 4.0),
            radius: 2.0,
            color: Color::rgba(0.0, 1.0, 0.0, 1.0),
        });
        scene.push(DrawCommand::StrokeRect {
            rect: Rect::new(4.0, 0.0, 2.0, 2.0),
            width: 1.0,
            color: Color::rgba(1.0, 0.0, 0.0, 1.0),
        });
        renderer.render(&scene).unwrap();
        assert_eq!(renderer.pixel(0, 0), Some([0, 0, 0, 0]));
        assert_eq!(renderer.pixel(1, 1), Some([0, 255, 0, 255]));
        assert_eq!(renderer.pixel(4, 0), Some([255, 0, 0, 255]));
        assert_eq!(renderer.pixel(5, 1), Some([255, 0, 0, 255]));
    }

    #[test]
    fn line_rasterization_uses_logical_width() {
        let mut renderer = CpuRenderer::new();
        renderer.resize(frame(Size::new(4.0, 2.0), Size::new(4.0, 2.0), 1.0)).unwrap();
        let mut scene = Scene::new();
        scene.push(DrawCommand::Line {
            from: (0.0, 0.5),
            to: (4.0, 0.5),
            width: 1.0,
            color: Color::rgba(1.0, 1.0, 1.0, 1.0),
        });
        renderer.render(&scene).unwrap();
        assert_eq!(renderer.pixel(2, 0), Some([255, 255, 255, 255]));
        assert_eq!(renderer.pixel(2, 1), Some([0, 0, 0, 0]));
    }

    #[test]
    fn missing_image_is_an_explicit_error() {
        let mut renderer = CpuRenderer::new();
        renderer.resize(frame(Size::new(1.0, 1.0), Size::new(1.0, 1.0), 1.0)).unwrap();
        let mut scene = Scene::new();
        scene.push(DrawCommand::Image {
            resource: ResourceId(9),
            destination: Rect::new(0.0, 0.0, 1.0, 1.0),
            opacity: 1.0,
        });
        assert_eq!(renderer.render(&scene), Err(RenderError::MissingResource(ResourceId(9))));
    }

    #[test]
    fn unsupported_text_is_never_silently_dropped() {
        let mut renderer = CpuRenderer::new();
        renderer.resize(frame(Size::new(1.0, 1.0), Size::new(1.0, 1.0), 1.0)).unwrap();
        let mut scene = Scene::new();
        scene.push(DrawCommand::GlyphRun {
            font: ResourceId(1),
            origin: (0.0, 0.0),
            glyphs: Vec::new(),
            color: Color::rgba(1.0, 1.0, 1.0, 1.0),
        });
        assert_eq!(renderer.render(&scene), Err(RenderError::UnsupportedOperation("CPU glyph rasterization is not available yet")));
    }

    #[test]
    fn alpha_compositing_preserves_transparency_and_sanitizes_invalid_channels() {
        let mut renderer = CpuRenderer::new();
        renderer.resize(frame(Size::new(1.0, 1.0), Size::new(1.0, 1.0), 1.0)).unwrap();
        let mut scene = Scene::new();
        scene.push(DrawCommand::FillRect {
            rect: Rect::new(0.0, 0.0, 1.0, 1.0),
            color: Color { r: f32::NAN, g: 1.0, b: -2.0, a: 0.5 },
        });
        renderer.render(&scene).unwrap();
        assert_eq!(renderer.pixel(0, 0), Some([0, 255, 0, 128]));
    }

    #[test]
    fn invalid_scene_is_rejected_before_framebuffer_is_modified() {
        let mut renderer = CpuRenderer::new();
        renderer.resize(frame(Size::new(2.0, 2.0), Size::new(2.0, 2.0), 1.0)).unwrap();
        let mut valid = Scene::new();
        valid.push(DrawCommand::FillRect {
            rect: Rect::new(0.0, 0.0, 2.0, 2.0),
            color: Color::rgba(1.0, 0.0, 0.0, 1.0),
        });
        renderer.render(&valid).unwrap();
        let before = renderer.pixels().to_vec();

        let mut invalid = Scene::new();
        invalid.push(DrawCommand::FillRect {
            rect: Rect::new(0.0, 0.0, 2.0, 2.0),
            color: Color::rgba(0.0, 1.0, 0.0, 1.0),
        });
        invalid.push(DrawCommand::FillRect {
            rect: Rect::new(f32::NAN, 0.0, 1.0, 1.0),
            color: Color::rgba(1.0, 1.0, 1.0, 1.0),
        });
        assert!(renderer.render(&invalid).is_err());
        assert_eq!(renderer.pixels(), before);
    }

    #[test]
    fn excessive_clip_nesting_is_rejected() {
        let mut renderer = CpuRenderer::new();
        renderer.resize(frame(Size::new(1.0, 1.0), Size::new(1.0, 1.0), 1.0)).unwrap();
        let mut scene = Scene::new();
        for _ in 0..=MAX_CLIP_DEPTH {
            scene.push(DrawCommand::PushClip { rect: Rect::new(0.0, 0.0, 1.0, 1.0) });
        }
        assert!(renderer.render(&scene).is_err());
    }

    #[test]
    fn negative_or_non_finite_geometry_is_rejected() {
        let mut renderer = CpuRenderer::new();
        renderer.resize(frame(Size::new(2.0, 2.0), Size::new(2.0, 2.0), 1.0)).unwrap();
        let mut scene = Scene::new();
        scene.push(DrawCommand::StrokeRect {
            rect: Rect::new(0.0, 0.0, 1.0, 1.0),
            width: f32::INFINITY,
            color: Color::rgba(1.0, 1.0, 1.0, 1.0),
        });
        assert!(renderer.render(&scene).is_err());
    }

    #[test]
    fn allocation_limit_prevents_unbounded_framebuffer_growth() {
        let mut renderer = CpuRenderer::with_max_pixels(4);
        assert!(renderer.resize(frame(Size::new(3.0, 3.0), Size::new(3.0, 3.0), 1.0)).is_err());
    }
}
