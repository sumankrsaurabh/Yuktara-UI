//! Deterministic measure-and-arrange layout pass.

use yuktara_core::{Insets, Rect, Size};
use crate::{Align, Dimension, Direction, Justify, LayoutNode, LayoutStyle, Position};

/// Output from a successful layout pass.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct LayoutResult {
    /// Arranged root bounds.
    pub bounds: Rect,
    /// Number of nodes visited.
    pub nodes_visited: usize,
}

/// Errors returned by layout.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum LayoutError {
    /// The tree exceeds the configured recursion safety limit.
    TreeTooDeep,
}

/// Computes layout for the tree inside the supplied logical-pixel bounds.
pub fn compute_layout(
    root: &mut LayoutNode,
    available: Size,
) -> Result<LayoutResult, LayoutError> {
    let bounds = Rect::new(0.0, 0.0, available.width, available.height);
    let mut visited = 0;
    arrange_node(root, bounds, 0, &mut visited)?;
    Ok(LayoutResult { bounds: root.bounds, nodes_visited: visited })
}

const MAX_LAYOUT_DEPTH: usize = 512;

fn arrange_node(
    node: &mut LayoutNode,
    assigned: Rect,
    depth: usize,
    visited: &mut usize,
) -> Result<(), LayoutError> {
    if depth > MAX_LAYOUT_DEPTH { return Err(LayoutError::TreeTooDeep); }
    *visited += 1;
    node.bounds = assigned;

    let padding = sanitized_insets(node.style.padding);
    let content = Rect::new(
        assigned.origin.x + padding.left,
        assigned.origin.y + padding.top,
        (assigned.size.width - padding.horizontal()).max(0.0),
        (assigned.size.height - padding.vertical()).max(0.0),
    );

    let flow_indices: Vec<usize> = node.children.iter().enumerate()
        .filter_map(|(i, child)| (child.style.position == Position::Flow).then_some(i))
        .collect();
    let absolute_indices: Vec<usize> = node.children.iter().enumerate()
        .filter_map(|(i, child)| (child.style.position == Position::Absolute).then_some(i))
        .collect();

    let count = flow_indices.len();
    let gap = finite_non_negative(node.style.gap);
    let total_gap = if count > 1 { gap * (count - 1) as f32 } else { 0.0 };
    let main_available = match node.style.direction {
        Direction::Row => content.size.width,
        Direction::Column => content.size.height,
    };
    let cross_available = match node.style.direction {
        Direction::Row => content.size.height,
        Direction::Column => content.size.width,
    };

    let mut measured_main = Vec::with_capacity(count);
    let mut measured_cross = Vec::with_capacity(count);
    let mut total_main = 0.0;

    for &index in &flow_indices {
        let child = &node.children[index];
        let (main, cross) = measure_child(child, node.style.direction, main_available, cross_available);
        measured_main.push(main);
        measured_cross.push(cross);
        total_main += main;
    }

    let free = (main_available - total_main - total_gap).max(0.0);
    let (leading, distributed_gap) = distribution(node.style.justify, free, count, gap);
    let mut cursor = leading;

    for (slot, &index) in flow_indices.iter().enumerate() {
        let child = &mut node.children[index];
        let main = measured_main[slot];
        let cross = match child_cross_dimension(child.style, node.style.direction, cross_available) {
            Some(value) => value,
            None if node.style.align == Align::Stretch => cross_available,
            None => measured_cross[slot].min(cross_available),
        };
        let cross_offset = match node.style.align {
            Align::Start | Align::Stretch => 0.0,
            Align::Center => (cross_available - cross).max(0.0) / 2.0,
            Align::End => (cross_available - cross).max(0.0),
        };
        let child_bounds = match node.style.direction {
            Direction::Row => Rect::new(content.origin.x + cursor, content.origin.y + cross_offset, main, cross),
            Direction::Column => Rect::new(content.origin.x + cross_offset, content.origin.y + cursor, cross, main),
        };
        arrange_node(child, child_bounds, depth + 1, visited)?;
        cursor += main + distributed_gap;
    }

    for index in absolute_indices {
        let child = &mut node.children[index];
        let intrinsic = child.style.size_range.clamp(child.intrinsic_size);
        let width = resolve_dimension(child.style.width, content.size.width, intrinsic.width);
        let height = resolve_dimension(child.style.height, content.size.height, intrinsic.height);
        let size = child.style.size_range.clamp(Size::new(width, height));
        let bounds = Rect::new(
            content.origin.x + finite(child.style.offset_x),
            content.origin.y + finite(child.style.offset_y),
            size.width,
            size.height,
        );
        arrange_node(child, bounds, depth + 1, visited)?;
    }
    Ok(())
}

fn measure_child(
    child: &LayoutNode,
    direction: Direction,
    main_available: f32,
    cross_available: f32,
) -> (f32, f32) {
    let intrinsic = child.style.size_range.clamp(child.intrinsic_size);
    let (main_dim, cross_dim, intrinsic_main, intrinsic_cross) = match direction {
        Direction::Row => (child.style.width, child.style.height, intrinsic.width, intrinsic.height),
        Direction::Column => (child.style.height, child.style.width, intrinsic.height, intrinsic.width),
    };
    let main = resolve_dimension(main_dim, main_available, intrinsic_main);
    let cross = resolve_dimension(cross_dim, cross_available, intrinsic_cross);
    let size = child.style.size_range.clamp(match direction {
        Direction::Row => Size::new(main, cross),
        Direction::Column => Size::new(cross, main),
    });
    match direction {
        Direction::Row => (size.width, size.height),
        Direction::Column => (size.height, size.width),
    }
}

fn child_cross_dimension(style: LayoutStyle, direction: Direction, available: f32) -> Option<f32> {
    let dimension = match direction { Direction::Row => style.height, Direction::Column => style.width };
    match dimension {
        Dimension::Auto => None,
        value => Some(resolve_dimension(value, available, 0.0)),
    }
}

fn resolve_dimension(dimension: Dimension, available: f32, intrinsic: f32) -> f32 {
    let value = match dimension {
        Dimension::Auto => intrinsic,
        Dimension::Px(value) => finite_non_negative(value),
        Dimension::Fraction(value) => available * finite_non_negative(value).min(1.0),
    };
    value.min(available.max(0.0))
}

fn distribution(justify: Justify, free: f32, count: usize, base_gap: f32) -> (f32, f32) {
    if count == 0 { return (0.0, base_gap); }
    match justify {
        Justify::Start => (0.0, base_gap),
        Justify::Center => (free / 2.0, base_gap),
        Justify::End => (free, base_gap),
        Justify::SpaceBetween if count > 1 => (0.0, base_gap + free / (count - 1) as f32),
        Justify::SpaceAround => {
            let each = free / count as f32;
            (each / 2.0, base_gap + each)
        }
        Justify::SpaceEvenly => {
            let each = free / (count + 1) as f32;
            (each, base_gap + each)
        }
        Justify::SpaceBetween => (0.0, base_gap),
    }
}

fn sanitized_insets(value: Insets) -> Insets {
    Insets::new(value.top, value.right, value.bottom, value.left)
}

fn finite_non_negative(value: f32) -> f32 {
    if value.is_finite() { value.max(0.0) } else { 0.0 }
}

fn finite(value: f32) -> f32 {
    if value.is_finite() { value } else { 0.0 }
}
