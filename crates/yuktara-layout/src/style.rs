//! Layout style values expressed in logical pixels.

use yuktara_core::{Insets, Size};

/// A dimension can be intrinsic, fixed, proportional, or constrained.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Dimension {
    /// Size is determined by the content and children.
    Auto,
    /// Exact logical-pixel size.
    Px(f32),
    /// Fraction of the available parent dimension, clamped to [0, 1].
    Fraction(f32),
}

impl Default for Dimension {
    fn default() -> Self { Self::Auto }
}

/// Minimum and maximum dimensions for a layout node.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct SizeRange {
    /// Minimum width.
    pub min_width: f32,
    /// Minimum height.
    pub min_height: f32,
    /// Maximum width.
    pub max_width: f32,
    /// Maximum height.
    pub max_height: f32,
}

impl Default for SizeRange {
    fn default() -> Self {
        Self {
            min_width: 0.0,
            min_height: 0.0,
            max_width: f32::INFINITY,
            max_height: f32::INFINITY,
        }
    }
}

impl SizeRange {
    /// Clamps a size to this range, sanitizing invalid bounds.
    #[must_use]
    pub fn clamp(self, size: Size) -> Size {
        let min_w = finite_non_negative(self.min_width);
        let min_h = finite_non_negative(self.min_height);
        let max_w = finite_max(self.max_width).max(min_w);
        let max_h = finite_max(self.max_height).max(min_h);
        Size::new(size.width.clamp(min_w, max_w), size.height.clamp(min_h, max_h))
    }
}

/// Main axis direction for a flex container.
#[derive(Debug, Default, Clone, Copy, PartialEq, Eq)]
pub enum Direction {
    /// Children flow vertically.
    #[default]
    Column,
    /// Children flow horizontally.
    Row,
}

/// Cross-axis alignment.
#[derive(Debug, Default, Clone, Copy, PartialEq, Eq)]
pub enum Align {
    /// Align to the start edge.
    #[default]
    Start,
    /// Center on the cross axis.
    Center,
    /// Align to the end edge.
    End,
    /// Stretch to the available cross-axis size.
    Stretch,
}

/// Main-axis distribution.
#[derive(Debug, Default, Clone, Copy, PartialEq, Eq)]
pub enum Justify {
    /// Pack children at the start.
    #[default]
    Start,
    /// Pack children at the center.
    Center,
    /// Pack children at the end.
    End,
    /// Equal space between children.
    SpaceBetween,
    /// Equal space around children.
    SpaceAround,
    /// Equal space around and between children.
    SpaceEvenly,
}

/// Positioning behavior.
#[derive(Debug, Default, Clone, Copy, PartialEq, Eq)]
pub enum Position {
    /// Participates in normal parent layout.
    #[default]
    Flow,
    /// Positioned relative to the parent's content origin; does not affect siblings.
    Absolute,
}

/// Overflow policy. Clipping is performed by the renderer, not this crate.
#[derive(Debug, Default, Clone, Copy, PartialEq, Eq)]
pub enum Overflow {
    /// Content may extend beyond the node.
    #[default]
    Visible,
    /// Content should be clipped to the node bounds.
    Clip,
}

/// Layout properties for a node.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct LayoutStyle {
    /// Main axis direction when this node arranges children.
    pub direction: Direction,
    /// Width behavior.
    pub width: Dimension,
    /// Height behavior.
    pub height: Dimension,
    /// Minimum and maximum size.
    pub size_range: SizeRange,
    /// Inner spacing.
    pub padding: Insets,
    /// Space between normal-flow children.
    pub gap: f32,
    /// Cross-axis alignment.
    pub align: Align,
    /// Main-axis distribution.
    pub justify: Justify,
    /// Whether this node participates in normal flow.
    pub position: Position,
    /// Offset for absolute positioning.
    pub offset_x: f32,
    /// Offset for absolute positioning.
    pub offset_y: f32,
    /// Overflow behavior.
    pub overflow: Overflow,
}

impl Default for LayoutStyle {
    fn default() -> Self {
        Self {
            direction: Direction::Column,
            width: Dimension::Auto,
            height: Dimension::Auto,
            size_range: SizeRange::default(),
            padding: Insets::default(),
            gap: 0.0,
            align: Align::Stretch,
            justify: Justify::Start,
            position: Position::Flow,
            offset_x: 0.0,
            offset_y: 0.0,
            overflow: Overflow::Visible,
        }
    }
}

fn finite_non_negative(value: f32) -> f32 {
    if value.is_finite() { value.max(0.0) } else { 0.0 }
}

fn finite_max(value: f32) -> f32 {
    if value.is_nan() || value < 0.0 { 0.0 } else { value }
}
