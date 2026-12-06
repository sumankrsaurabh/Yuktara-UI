//! Retained layout tree.

use yuktara_core::{NodeId, Rect, Size};
use crate::LayoutStyle;

/// A node in the retained layout tree.
#[derive(Debug, Clone, PartialEq)]
pub struct LayoutNode {
    /// Stable identity.
    pub id: NodeId,
    /// Layout properties.
    pub style: LayoutStyle,
    /// Intrinsic content size supplied by the component or text system.
    pub intrinsic_size: Size,
    /// Child nodes in paint and traversal order.
    pub children: Vec<LayoutNode>,
    /// Result of the most recent layout pass.
    pub bounds: Rect,
}

impl LayoutNode {
    /// Creates a node with no children and zero intrinsic size.
    #[must_use]
    pub fn new(id: NodeId, style: LayoutStyle) -> Self {
        Self {
            id,
            style,
            intrinsic_size: Size::default(),
            children: Vec::new(),
            bounds: Rect::default(),
        }
    }

    /// Sets the intrinsic content size.
    #[must_use]
    pub fn with_intrinsic_size(mut self, size: Size) -> Self {
        self.intrinsic_size = size;
        self
    }

    /// Appends a child and returns the parent for builder-style composition.
    pub fn push(&mut self, child: LayoutNode) {
        self.children.push(child);
    }
}

/// Root of a retained layout tree.
#[derive(Debug, Clone, PartialEq)]
pub struct LayoutTree {
    /// Root node.
    pub root: LayoutNode,
}

impl LayoutTree {
    /// Creates a tree from its root node.
    #[must_use]
    pub const fn new(root: LayoutNode) -> Self { Self { root } }
}
