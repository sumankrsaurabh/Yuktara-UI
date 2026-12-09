//! Capture/target/bubble event callback dispatch.

use std::collections::HashMap;

use yuktara_core::NodeId;
use yuktara_platform::InputEvent;

use crate::EventRoute;

/// Normalized event category used for handler registration.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum EventKind {
    /// Pointer moved or hovered.
    PointerMove,
    /// Pointer pressed.
    PointerDown,
    /// Pointer released.
    PointerUp,
    /// Pointer cancelled.
    PointerCancel,
    /// Pointer entered.
    PointerEnter,
    /// Pointer left.
    PointerLeave,
    /// Scroll gesture.
    Scroll,
    /// Key pressed.
    KeyDown,
    /// Key released.
    KeyUp,
    /// Text input.
    TextInput,
    /// IME composition.
    Ime,
    /// Accessibility action.
    AccessibilityAction,
}

impl EventKind {
    /// Resolves the category of a normalized input event.
    #[must_use]
    pub fn of(event: &InputEvent) -> Self {
        match event {
            InputEvent::PointerMove(_) => Self::PointerMove,
            InputEvent::PointerDown(_) => Self::PointerDown,
            InputEvent::PointerUp(_) => Self::PointerUp,
            InputEvent::PointerCancel { .. } => Self::PointerCancel,
            InputEvent::PointerEnter { .. } => Self::PointerEnter,
            InputEvent::PointerLeave { .. } => Self::PointerLeave,
            InputEvent::Scroll { .. } => Self::Scroll,
            InputEvent::KeyDown { .. } => Self::KeyDown,
            InputEvent::KeyUp { .. } => Self::KeyUp,
            InputEvent::TextInput(_) => Self::TextInput,
            InputEvent::Ime(_) => Self::Ime,
            InputEvent::AccessibilityAction { .. } => Self::AccessibilityAction,
        }
    }
}

/// Event propagation phase.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum EventPhase {
    /// Ancestors receive the event from root toward the target.
    Capture,
    /// The target node receives the event.
    Target,
    /// Ancestors receive the event from the target toward the root.
    Bubble,
}

/// Callback response controlling propagation and default behavior.
#[derive(Debug, Default, Clone, Copy, PartialEq, Eq)]
pub struct EventControl {
    /// Stop propagation after all handlers on the current node run.
    pub stop_propagation: bool,
    /// Mark the event's default action as prevented.
    pub prevent_default: bool,
}

/// Context passed to each registered event callback.
pub struct EventContext<'a> {
    /// Original normalized event target.
    pub target: NodeId,
    /// Node whose handler is currently running.
    pub current_target: NodeId,
    /// Current propagation phase.
    pub phase: EventPhase,
    /// Original normalized event payload.
    pub event: &'a InputEvent,
}

/// Stable ID for a registered callback.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct EventHandlerId(pub u64);

/// Summary returned after one propagation pass.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct DispatchResult {
    /// Final event target.
    pub target: NodeId,
    /// Number of callbacks executed.
    pub handlers_run: usize,
    /// Whether any handler prevented the default action.
    pub default_prevented: bool,
    /// Whether propagation was stopped.
    pub propagation_stopped: bool,
}

type Callback = Box<dyn for<'a> FnMut(&EventContext<'a>) -> EventControl + 'static>;

struct HandlerEntry {
    id: EventHandlerId,
    callback: Callback,
}

/// UI-thread-owned callback registry and event propagation engine.
#[derive(Default)]
pub struct EventDispatcher {
    next_id: u64,
    handlers: HashMap<(NodeId, EventKind, EventPhase), Vec<HandlerEntry>>,
}

impl EventDispatcher {
    /// Creates an empty dispatcher.
    #[must_use]
    pub fn new() -> Self { Self::default() }

    /// Registers a callback for one node, event kind and propagation phase.
    pub fn add(
        &mut self,
        node: NodeId,
        kind: EventKind,
        phase: EventPhase,
        callback: impl for<'a> FnMut(&EventContext<'a>) -> EventControl + 'static,
    ) -> EventHandlerId {
        self.next_id = self.next_id.wrapping_add(1).max(1);
        let id = EventHandlerId(self.next_id);
        self.handlers.entry((node, kind, phase)).or_default().push(HandlerEntry {
            id,
            callback: Box::new(callback),
        });
        id
    }

    /// Removes a previously registered callback.
    pub fn remove(&mut self, id: EventHandlerId) -> bool {
        let mut removed = false;
        self.handlers.retain(|_, entries| {
            let before = entries.len();
            entries.retain(|entry| entry.id != id);
            removed |= entries.len() != before;
            !entries.is_empty()
        });
        removed
    }

    /// Dispatches through capture, target and bubble phases.
    pub fn dispatch(&mut self, route: &EventRoute, event: &InputEvent) -> DispatchResult {
        let kind = EventKind::of(event);
        let mut result = DispatchResult {
            target: route.target,
            handlers_run: 0,
            default_prevented: false,
            propagation_stopped: false,
        };

        if route.path.is_empty() || route.path.last() != Some(&route.target) {
            return result;
        }

        for node in route.path.iter().take(route.path.len().saturating_sub(1)) {
            self.invoke(*node, route.target, kind, EventPhase::Capture, event, &mut result);
            if result.propagation_stopped { return result; }
        }

        self.invoke(route.target, route.target, kind, EventPhase::Target, event, &mut result);
        if result.propagation_stopped { return result; }

        for node in route.path.iter().rev().skip(1) {
            self.invoke(*node, route.target, kind, EventPhase::Bubble, event, &mut result);
            if result.propagation_stopped { break; }
        }
        result
    }

    /// Removes handlers belonging to nodes that no longer exist.
    pub fn prune_nodes(&mut self, mut contains: impl FnMut(NodeId) -> bool) {
        self.handlers.retain(|(node, _, _), _| contains(*node));
    }

    /// Returns the number of registered callbacks.
    #[must_use]
    pub fn handler_count(&self) -> usize {
        self.handlers.values().map(Vec::len).sum()
    }

    fn invoke(
        &mut self,
        current_target: NodeId,
        target: NodeId,
        kind: EventKind,
        phase: EventPhase,
        event: &InputEvent,
        result: &mut DispatchResult,
    ) {
        let Some(entries) = self.handlers.get_mut(&(current_target, kind, phase)) else { return; };
        let context = EventContext { target, current_target, phase, event };
        for entry in entries {
            let control = (entry.callback)(&context);
            result.handlers_run += 1;
            result.default_prevented |= control.prevent_default;
            result.propagation_stopped |= control.stop_propagation;
        }
    }
}

#[cfg(test)]
mod tests {
    use std::cell::RefCell;
    use std::rc::Rc;

    use yuktara_core::{NodeId, Point};
    use yuktara_platform::{InputEvent, Modifiers, PointerEvent, PointerId, PointerKind};

    use super::EventControl;
    use crate::{EventDispatcher, EventKind, EventPhase, EventRoute};

    fn event() -> InputEvent {
        InputEvent::PointerDown(PointerEvent {
            id: PointerId(1), kind: PointerKind::Mouse, position: Point::new(1.0, 1.0),
            button: None, buttons: 1, pressure: None, tilt_x: None, tilt_y: None,
            modifiers: Modifiers::default(),
        })
    }

    fn route() -> EventRoute {
        EventRoute { target: NodeId(3), path: vec![NodeId(1), NodeId(2), NodeId(3)] }
    }

    #[test]
    fn callbacks_run_in_capture_target_bubble_order() {
        let mut dispatcher = EventDispatcher::new();
        let calls = Rc::new(RefCell::new(Vec::new()));
        for (node, phase, label) in [
            (NodeId(1), EventPhase::Capture, "root-capture"),
            (NodeId(2), EventPhase::Capture, "parent-capture"),
            (NodeId(3), EventPhase::Target, "target"),
            (NodeId(2), EventPhase::Bubble, "parent-bubble"),
            (NodeId(1), EventPhase::Bubble, "root-bubble"),
        ] {
            let calls = Rc::clone(&calls);
            dispatcher.add(node, EventKind::PointerDown, phase, move |_| {
                calls.borrow_mut().push(label);
                EventControl::default()
            });
        }
        let result = dispatcher.dispatch(&route(), &event());
        assert_eq!(*calls.borrow(), vec![
            "root-capture", "parent-capture", "target", "parent-bubble", "root-bubble",
        ]);
        assert_eq!(result.handlers_run, 5);
        assert!(!result.propagation_stopped);
    }

    #[test]
    fn propagation_stops_after_all_handlers_on_current_node() {
        let mut dispatcher = EventDispatcher::new();
        let calls = Rc::new(RefCell::new(Vec::new()));
        for label in ["first", "second"] {
            let calls = Rc::clone(&calls);
            dispatcher.add(NodeId(2), EventKind::PointerDown, EventPhase::Capture, move |_| {
                calls.borrow_mut().push(label);
                EventControl { stop_propagation: label == "first", prevent_default: false }
            });
        }
        dispatcher.add(NodeId(3), EventKind::PointerDown, EventPhase::Target, |_| {
            panic!("target must not receive stopped event");
        });
        let result = dispatcher.dispatch(&route(), &event());
        assert_eq!(*calls.borrow(), vec!["first", "second"]);
        assert!(result.propagation_stopped);
        assert_eq!(result.handlers_run, 2);
    }

    #[test]
    fn prevent_default_is_aggregated_without_stopping_propagation() {
        let mut dispatcher = EventDispatcher::new();
        dispatcher.add(NodeId(3), EventKind::PointerDown, EventPhase::Target, |_| {
            EventControl { stop_propagation: false, prevent_default: true }
        });
        let result = dispatcher.dispatch(&route(), &event());
        assert!(result.default_prevented);
        assert!(!result.propagation_stopped);
    }

    #[test]
    fn handlers_can_be_removed_and_pruned() {
        let mut dispatcher = EventDispatcher::new();
        let id = dispatcher.add(NodeId(2), EventKind::PointerDown, EventPhase::Target, |_| EventControl::default());
        assert_eq!(dispatcher.handler_count(), 1);
        assert!(dispatcher.remove(id));
        assert!(!dispatcher.remove(id));
        dispatcher.add(NodeId(2), EventKind::PointerDown, EventPhase::Target, |_| EventControl::default());
        dispatcher.prune_nodes(|node| node == NodeId(1));
        assert_eq!(dispatcher.handler_count(), 0);
    }
}
