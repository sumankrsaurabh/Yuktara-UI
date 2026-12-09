//! Logical-coordinate geometry shared by layout, input, and rendering.

use core::ops::{Add, Sub};

/// A point in logical UI pixels.
#[derive(Debug, Default, Clone, Copy, PartialEq)]
pub struct Point {
    /// Horizontal coordinate.
    pub x: f32,
    /// Vertical coordinate.
    pub y: f32,
}

impl Point {
    /// Creates a point.
    #[must_use]
    pub const fn new(x: f32, y: f32) -> Self { Self { x, y } }
}

impl Add for Point {
    type Output = Self;
    fn add(self, rhs: Self) -> Self::Output {
        Self::new(self.x + rhs.x, self.y + rhs.y)
    }
}

impl Sub for Point {
    type Output = Self;
    fn sub(self, rhs: Self) -> Self::Output {
        Self::new(self.x - rhs.x, self.y - rhs.y)
    }
}

/// A non-negative logical size.
#[derive(Debug, Default, Clone, Copy, PartialEq)]
pub struct Size {
    /// Width in logical UI pixels.
    pub width: f32,
    /// Height in logical UI pixels.
    pub height: f32,
}

impl Size {
    /// Creates a size, clamping negative and non-finite values to zero.
    #[must_use]
    pub fn new(width: f32, height: f32) -> Self {
        Self { width: finite_non_negative(width), height: finite_non_negative(height) }
    }

    /// Returns the area in square logical pixels.
    #[must_use]
    pub fn area(self) -> f32 { self.width * self.height }

    /// Returns whether either dimension is zero.
    #[must_use]
    pub fn is_empty(self) -> bool { self.width == 0.0 || self.height == 0.0 }
}

/// A logical rectangle represented by origin and extent.
#[derive(Debug, Default, Clone, Copy, PartialEq)]
pub struct Rect {
    /// Top-left origin.
    pub origin: Point,
    /// Rectangle extent.
    pub size: Size,
}

impl Rect {
    /// Creates a rectangle.
    #[must_use]
    pub const fn new(x: f32, y: f32, width: f32, height: f32) -> Self {
        Self { origin: Point::new(x, y), size: Size { width, height } }
    }

    /// Right edge.
    #[must_use]
    pub fn right(self) -> f32 { self.origin.x + self.size.width }

    /// Bottom edge.
    #[must_use]
    pub fn bottom(self) -> f32 { self.origin.y + self.size.height }

    /// Returns true when the point is inside the rectangle (inclusive edges).
    #[must_use]
    pub fn contains(self, point: Point) -> bool {
        point.x >= self.origin.x && point.x <= self.right()
            && point.y >= self.origin.y && point.y <= self.bottom()
    }

    /// Returns the intersection, if the rectangles overlap.
    #[must_use]
    pub fn intersection(self, other: Self) -> Option<Self> {
        let left = self.origin.x.max(other.origin.x);
        let top = self.origin.y.max(other.origin.y);
        let right = self.right().min(other.right());
        let bottom = self.bottom().min(other.bottom());
        (right > left && bottom > top).then(|| Self::new(left, top, right - left, bottom - top))
    }
}

/// Insets applied to the four edges of a layout box.
#[derive(Debug, Default, Clone, Copy, PartialEq)]
pub struct Insets {
    /// Top inset.
    pub top: f32,
    /// Right inset.
    pub right: f32,
    /// Bottom inset.
    pub bottom: f32,
    /// Left inset.
    pub left: f32,
}

impl Insets {
    /// Creates four independent insets.
    #[must_use]
    pub fn new(top: f32, right: f32, bottom: f32, left: f32) -> Self {
        Self {
            top: finite_non_negative(top), right: finite_non_negative(right),
            bottom: finite_non_negative(bottom), left: finite_non_negative(left),
        }
    }

    /// Creates equal insets on every edge.
    #[must_use]
    pub fn all(value: f32) -> Self { Self::new(value, value, value, value) }

    /// Combined horizontal inset.
    #[must_use]
    pub fn horizontal(self) -> f32 { self.left + self.right }

    /// Combined vertical inset.
    #[must_use]
    pub fn vertical(self) -> f32 { self.top + self.bottom }
}

/// Conversion between logical UI pixels and physical backing pixels.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct UiScale(f32);

impl UiScale {
    /// Creates a positive finite scale, defaulting invalid values to 1.
    #[must_use]
    pub fn new(scale: f32) -> Self {
        Self(if scale.is_finite() && scale > 0.0 { scale } else { 1.0 })
    }

    /// Scale factor.
    #[must_use]
    pub const fn factor(self) -> f32 { self.0 }

    /// Converts a logical coordinate to physical pixels.
    #[must_use]
    pub fn to_physical(self, logical: f32) -> f32 { logical * self.0 }

    /// Converts a physical coordinate to logical pixels.
    #[must_use]
    pub fn to_logical(self, physical: f32) -> f32 { physical / self.0 }
}

fn finite_non_negative(value: f32) -> f32 {
    if value.is_finite() { value.max(0.0) } else { 0.0 }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rect_intersection_and_hit_testing() {
        let a = Rect::new(0.0, 0.0, 100.0, 80.0);
        let b = Rect::new(50.0, 20.0, 100.0, 80.0);
        assert!(a.contains(Point::new(50.0, 20.0)));
        assert_eq!(a.intersection(b), Some(Rect::new(50.0, 20.0, 50.0, 60.0)));
    }

    #[test]
    fn invalid_sizes_are_safely_clamped() {
        assert_eq!(Size::new(-10.0, f32::NAN), Size::default());
        assert_eq!(UiScale::new(0.0).factor(), 1.0);
    }

    #[test]
    fn scale_round_trip() {
        let scale = UiScale::new(1.5);
        assert_eq!(scale.to_logical(scale.to_physical(24.0)), 24.0);
    }
}
