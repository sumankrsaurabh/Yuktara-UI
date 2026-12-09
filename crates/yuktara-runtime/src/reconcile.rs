//! Identity-based reconciliation for retained layout trees.

use std::collections::{HashMap, HashSet};

use yuktara_core::NodeId;
use yuktara_layout::LayoutNode;

/// Counts node identity outcomes from one reconciliation pass.
#[derive(Debug, Default, Clone, Copy, PartialEq, Eq)]
pub struct ReconcileStats {
    /// Nodes created because no compatible old identity existed.
    pub created: usize,
    /// Nodes retained by matching stable IDs.
    pub reused: usize,
    /// Nodes removed because they were absent from the new tree.
    pub removed: usize,
}

/// Reconciliation validation failures.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ReconcileError {
    /// A stable node ID appeared more than once in one tree.
    DuplicateNodeId(NodeId),
}

/// Reconciles a newly composed tree with the previous retained tree.
///
/// Node IDs are global within a tree. Matching nodes retain their previous
/// layout bounds until the next layout pass; declarative style and intrinsic
/// content are refreshed from the newly composed tree.
pub fn reconcile(
    previous: Option<LayoutNode>,
    next: LayoutNode,
) -> Result<(LayoutNode, ReconcileStats), ReconcileError> {
    validate_tree(&next)?;
    if let Some(old) = &previous { validate_tree(old)?; }
    let mut stats = ReconcileStats::default();
    let root = reconcile_node(previous, next, &mut stats);
    Ok((root, stats))
}

fn validate_tree(root: &LayoutNode) -> Result<(), ReconcileError> {
    fn visit(node: &LayoutNode, seen: &mut HashSet<NodeId>) -> Result<(), ReconcileError> {
        if !seen.insert(node.id) { return Err(ReconcileError::DuplicateNodeId(node.id)); }
        for child in &node.children { visit(child, seen)?; }
        Ok(())
    }
    visit(root, &mut HashSet::new())
}

fn reconcile_node(
    previous: Option<LayoutNode>,
    mut next: LayoutNode,
    stats: &mut ReconcileStats,
) -> LayoutNode {
    let Some(mut old) = previous else {
        stats.created += count_nodes(&next);
        return next;
    };
    if old.id != next.id {
        stats.created += count_nodes(&next);
        stats.removed += count_nodes(&old);
        return next;
    }

    stats.reused += 1;
    let mut old_children: HashMap<NodeId, LayoutNode> =
        old.children.drain(..).map(|child| (child.id, child)).collect();
    let mut children = Vec::with_capacity(next.children.len());

    for child in next.children.drain(..) {
        let previous_child = old_children.remove(&child.id);
        children.push(reconcile_node(previous_child, child, stats));
    }
    for removed in old_children.into_values() {
        stats.removed += count_nodes(&removed);
    }

    old.style = next.style;
    old.intrinsic_size = next.intrinsic_size;
    old.children = children;
    old
}

fn count_nodes(root: &LayoutNode) -> usize {
    1 + root.children.iter().map(count_nodes).sum::<usize>()
}

#[cfg(test)]
mod tests {
    use yuktara_core::{Insets, NodeId, Size};
    use yuktara_layout::{LayoutNode, LayoutStyle};

    use super::{reconcile, ReconcileError};

    fn node(id: u64) -> LayoutNode { LayoutNode::new(NodeId(id), LayoutStyle::default()) }

    #[test]
    fn stable_ids_reuse_nodes_and_refresh_declarative_style() {
        let mut old = node(1);
        let mut child = node(2);
        child.bounds = yuktara_core::Rect::new(4.0, 5.0, 20.0, 10.0);
        old.push(child);

        let mut next = node(1);
        next.style.padding = Insets::all(8.0);
        let mut next_child = node(2);
        next_child.intrinsic_size = Size::new(30.0, 12.0);
        next.push(next_child);

        let (result, stats) = reconcile(Some(old), next).unwrap();
        assert_eq!(stats.reused, 2);
        assert_eq!(stats.created, 0);
        assert_eq!(stats.removed, 0);
        assert_eq!(result.style.padding, Insets::all(8.0));
        assert_eq!(result.children[0].bounds.origin.x, 4.0);
        assert_eq!(result.children[0].intrinsic_size.width, 30.0);
    }

    #[test]
    fn new_and_removed_children_are_counted() {
        let mut old = node(1);
        old.push(node(2));
        old.push(node(3));
        let mut next = node(1);
        next.push(node(3));
        next.push(node(4));

        let (_, stats) = reconcile(Some(old), next).unwrap();
        assert_eq!(stats.reused, 2);
        assert_eq!(stats.created, 1);
        assert_eq!(stats.removed, 1);
    }

    #[test]
    fn duplicate_ids_are_rejected() {
        let mut root = node(1);
        root.push(node(2));
        root.push(node(2));
        assert_eq!(reconcile(None, root).unwrap_err(), ReconcileError::DuplicateNodeId(NodeId(2)));
    }

    #[test]
    fn different_root_identity_replaces_entire_subtree() {
        let mut old = node(1);
        old.push(node(2));
        let mut next = node(9);
        next.push(node(10));
        let (result, stats) = reconcile(Some(old), next).unwrap();
        assert_eq!(result.id, NodeId(9));
        assert_eq!(stats.created, 2);
        assert_eq!(stats.removed, 2);
        assert_eq!(stats.reused, 0);
    }
}
