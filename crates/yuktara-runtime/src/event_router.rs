//! Focus, pointer capture and event-target routing over the retained tree.

use std::collections::HashMap;

use yuktara_core::NodeId;
use yuktara_layout::{LayoutNode, hit_test};
use yuktara_platform::{InputEvent, PointerId};

/// Resolved event target and its root-to-target propagation path.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EventRoute {
    /// Final target node.
    pub target: NodeId,
    /// Ancestors from root through the target, inclusive.
    pub path: Vec<NodeId>,
}

/// Routes normalized host input to retained nodes.
///
/// Event handlers and capture/bubble callback execution are intentionally
/// separate from target resolution. This keeps platform events deterministic
/// and lets the component system own handler lifetime and propagation policy.
#[derive(Debug, Default)]
pub struct EventRouter {
    focused: Option<NodeId>,
    pointer_capture: HashMap<PointerId, NodeId>,
    focus_order: Vec<NodeId>,
}

impl EventRouter {
    /// Creates an empty router.
    #[must_use]
    pub fn new() -> Self { Self::default() }

    /// Returns the currently focused node.
    #[must_use]
    pub const fn focused(&self) -> Option<NodeId> { self.focused }

    /// Assigns keyboard focus if the node exists in the current tree.
    pub fn focus(&mut self, root: &LayoutNode, node: Option<NodeId>) -> bool {
        if node.is_some_and(|id| !contains_node(root, id)) { return false; }
        self.focused = node;
        true
    }

    /// Sets the logical tab order. Missing nodes are ignored during traversal.
    pub fn set_focus_order(&mut self, order: Vec<NodeId>) {
        self.focus_order = order;
    }

    /// Moves focus forward or backward through the configured tab order.
    ///
    /// When no current item is focused, forward traversal selects the first
    /// valid item and backward traversal selects the last valid item.
    pub fn move_focus(&mut self, root: &LayoutNode, backwards: bool) -> Option<NodeId> {
        let valid: Vec<NodeId> = self.focus_order.iter().copied()
            .filter(|id| contains_node(root, *id)).collect();
        if valid.is_empty() { self.focused = None; return None; }
        let next = match self.focused.and_then(|id| valid.iter().position(|item| *item == id)) {
            Some(index) if backwards => valid[(index + valid.len() - 1) % valid.len()],
            Some(index) => valid[(index + 1) % valid.len()],
            None if backwards => *valid.last().expect("valid is non-empty"),
            None => valid[0],
        };
        self.focused = Some(next);
        Some(next)
    }

    /// Captures a pointer for a node until release or cancellation.
    pub fn capture_pointer(&mut self, root: &LayoutNode, pointer: PointerId, node: NodeId) -> bool {
        if !contains_node(root, node) { return false; }
        self.pointer_capture.insert(pointer, node);
        true
    }

    /// Releases an existing pointer capture.
    pub fn release_pointer(&mut self, pointer: PointerId) -> Option<NodeId> {
        self.pointer_capture.remove(&pointer)
    }

    /// Returns the current capture target for a pointer.
    #[must_use]
    pub fn captured_pointer(&self, pointer: PointerId) -> Option<NodeId> {
        self.pointer_capture.get(&pointer).copied()
    }

    /// Resolves an input event to a target and propagation path.
    ///
    /// Pointer capture takes precedence over geometric hit testing. Pointer-up
    /// and pointer-cancel release capture after resolving the event. Keyboard,
    /// text and IME events route to the focused node.
    pub fn route(&mut self, root: &LayoutNode, event: &InputEvent) -> Option<EventRoute> {
        match event {
            InputEvent::PointerMove(pointer)
            | InputEvent::PointerDown(pointer)
            | InputEvent::PointerUp(pointer) => {
                let captured = self.pointer_capture.get(&pointer.id).copied()
                    .filter(|id| contains_node(root, *id));
                if self.pointer_capture.contains_key(&pointer.id) && captured.is_none() {
                    self.pointer_capture.remove(&pointer.id);
                }
                let target = captured.or_else(|| hit_test(root, pointer.position));
                let route = target.and_then(|id| build_route(root, id));
                if matches!(event, InputEvent::PointerUp(_)) {
                    self.pointer_capture.remove(&pointer.id);
                }
                route
            }
            InputEvent::PointerCancel { id, .. } => {
                let target = self.pointer_capture.remove(id)?;
                build_route(root, target)
            }
            InputEvent::Scroll { position, .. } => {
                hit_test(root, *position).and_then(|id| build_route(root, id))
            }
            InputEvent::PointerEnter { id, .. } | InputEvent::PointerLeave { id, .. } => {
                self.pointer_capture.get(id).copied().and_then(|target| {
                    if contains_node(root, target) { build_route(root, target) } else {
                        self.pointer_capture.remove(id);
                        None
                    }
                })
            }
            InputEvent::KeyDown { .. } | InputEvent::KeyUp { .. }
            | InputEvent::TextInput(_) | InputEvent::Ime(_) => {
                let target = self.focused?;
                if contains_node(root, target) { build_route(root, target) } else {
                    self.focused = None;
                    None
                }
            }
            InputEvent::AccessibilityAction { target, .. } => {
                let id = NodeId(*target);
                build_route(root, id)
            }
        }
    }

    /// Removes focus and pointer captures that refer to nodes no longer present.
    pub fn prune_stale_targets(&mut self, root: &LayoutNode) {
        if self.focused.is_some_and(|id| !contains_node(root, id)) {
            self.focused = None;
        }
        self.pointer_capture.retain(|_, id| contains_node(root, *id));
        self.focus_order.retain(|id| contains_node(root, *id));
    }
}

fn contains_node(root: &LayoutNode, id: NodeId) -> bool {
    root.id == id || root.children.iter().any(|child| contains_node(child, id))
}

fn build_route(root: &LayoutNode, target: NodeId) -> Option<EventRoute> {
    fn visit(node: &LayoutNode, target: NodeId, path: &mut Vec<NodeId>) -> bool {
        path.push(node.id);
        if node.id == target { return true; }
        for child in &node.children {
            if visit(child, target, path) { return true; }
        }
        path.pop();
        false
    }
    let mut path = Vec::new();
    visit(root, target, &mut path).then_some(EventRoute { target, path })
}

#[cfg(test)]
mod tests {
    use yuktara_core::{NodeId, Point, Size};
    use yuktara_layout::{LayoutNode, LayoutStyle, Position, compute_layout};
    use yuktara_platform::{InputEvent, Key, KeyCode, Modifiers, PointerEvent, PointerId, PointerKind};

    use super::EventRouter;

    fn tree() -> LayoutNode {
        let mut root = LayoutNode::new(NodeId(1), LayoutStyle::default());
        let mut style = LayoutStyle::default();
        style.position = Position::Absolute;
        let mut child = LayoutNode::new(NodeId(2), style);
        child.intrinsic_size = Size::new(40.0, 40.0);
        root.push(child);
        compute_layout(&mut root, Size::new(100.0, 100.0)).unwrap();
        root
    }

    fn pointer_event(position: Point) -> InputEvent {
        InputEvent::PointerDown(PointerEvent {
            id: PointerId(7),
            kind: PointerKind::Mouse,
            position,
            button: None,
            buttons: 1,
            pressure: None,
            tilt_x: None,
            tilt_y: None,
            modifiers: Modifiers::default(),
        })
    }

    #[test]
    fn pointer_hit_test_builds_root_to_target_path() {
        let root = tree();
        let mut router = EventRouter::new();
        let route = router.route(&root, &pointer_event(Point::new(10.0, 10.0))).unwrap();
        assert_eq!(route.target, NodeId(2));
        assert_eq!(route.path, vec![NodeId(1), NodeId(2)]);
    }

    #[test]
    fn pointer_capture_routes_outside_bounds_and_releases_on_up() {
        let root = tree();
        let mut router = EventRouter::new();
        assert!(router.capture_pointer(&root, PointerId(7), NodeId(2)));
        let route = router.route(&root, &pointer_event(Point::new(90.0, 90.0))).unwrap();
        assert_eq!(route.target, NodeId(2));
        let up = InputEvent::PointerUp(match pointer_event(Point::new(90.0, 90.0)) {
            InputEvent::PointerDown(pointer) => pointer,
            _ => unreachable!(),
        });
        router.route(&root, &up).unwrap();
        assert_eq!(router.captured_pointer(PointerId(7)), None);
    }

    #[test]
    fn pointer_cancel_routes_to_capture_and_releases_it() {
        let root = tree();
        let mut router = EventRouter::new();
        assert!(router.capture_pointer(&root, PointerId(7), NodeId(2)));
        let cancel = InputEvent::PointerCancel { id: PointerId(7), kind: PointerKind::Touch };
        let route = router.route(&root, &cancel).unwrap();
        assert_eq!(route.target, NodeId(2));
        assert_eq!(router.captured_pointer(PointerId(7)), None);
    }

    #[test]
    fn keyboard_routes_to_focus_and_tab_order_wraps() {
        let root = tree();
        let mut router = EventRouter::new();
        router.set_focus_order(vec![NodeId(1), NodeId(2)]);
        assert_eq!(router.move_focus(&root, false), Some(NodeId(1)));
        assert_eq!(router.move_focus(&root, false), Some(NodeId(2)));
        assert_eq!(router.move_focus(&root, false), Some(NodeId(1)));
        let event = InputEvent::KeyDown {
            code: KeyCode(13), key: Key::Enter, repeat: false,
            modifiers: Modifiers::default(),
        };
        assert_eq!(router.route(&root, &event).unwrap().target, NodeId(1));
    }

    #[test]
    fn explicit_focus_traversal_wraps_in_both_directions() {
        let root = tree();
        let mut router = EventRouter::new();
        router.set_focus_order(vec![NodeId(1), NodeId(2)]);
        assert_eq!(router.move_focus(&root, false), Some(NodeId(1)));
        assert_eq!(router.move_focus(&root, false), Some(NodeId(2)));
        assert_eq!(router.move_focus(&root, false), Some(NodeId(1)));
        assert_eq!(router.move_focus(&root, true), Some(NodeId(2)));
    }

    #[test]
    fn stale_focus_and_capture_are_pruned() {
        let root = tree();
        let mut router = EventRouter::new();
        assert!(router.focus(&root, Some(NodeId(2))));
        assert!(router.capture_pointer(&root, PointerId(7), NodeId(2)));
        let empty = LayoutNode::new(NodeId(9), LayoutStyle::default());
        router.prune_stale_targets(&empty);
        assert_eq!(router.focused(), None);
        assert_eq!(router.captured_pointer(PointerId(7)), None);
    }
}
