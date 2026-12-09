//! Geometry-based pointer hit testing over arranged retained nodes.

use yuktara_core::{NodeId, Point};
use crate::LayoutNode;

/// Returns the deepest topmost node whose arranged bounds contain the point.
///
/// Children are traversed in reverse paint order so later siblings win when
/// overlapping. This baseline assumes the current layout tree has no clipping
/// containers; clipping-aware traversal will be added with overflow support.
#[must_use]
pub fn hit_test(root: &LayoutNode, point: Point) -> Option<NodeId> {
    if !root.bounds.contains(point) { return None; }
    for child in root.children.iter().rev() {
        if let Some(target) = hit_test(child, point) { return Some(target); }
    }
    Some(root.id)
}

#[cfg(test)]
mod tests {
    use yuktara_core::{NodeId, Point, Size};
    use crate::{LayoutNode, LayoutStyle, Position, compute_layout};
    use super::hit_test;

    #[test]
    fn deepest_topmost_child_wins() {
        let mut root = LayoutNode::new(NodeId(1), LayoutStyle::default());
        let mut first_style = LayoutStyle::default();
        first_style.position = Position::Absolute;
        let mut first = LayoutNode::new(NodeId(2), first_style);
        first.intrinsic_size = Size::new(50.0, 50.0);
        let mut second_style = LayoutStyle::default();
        second_style.position = Position::Absolute;
        let mut second = LayoutNode::new(NodeId(3), second_style);
        second.intrinsic_size = Size::new(50.0, 50.0);
        root.push(first);
        root.push(second);
        compute_layout(&mut root, Size::new(100.0, 100.0)).unwrap();
        assert_eq!(hit_test(&root, Point::new(10.0, 10.0)), Some(NodeId(3)));
        assert_eq!(hit_test(&root, Point::new(90.0, 90.0)), Some(NodeId(1)));
        assert_eq!(hit_test(&root, Point::new(120.0, 10.0)), None);
    }
}
