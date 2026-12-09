//! UI-thread frame orchestration.

use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Weak};

use yuktara_core::{NodeId, Size, UiScale};
use yuktara_layout::{LayoutError, LayoutNode, compute_layout};
use yuktara_renderer::{FrameInfo, RenderError, Renderer, Scene};
use yuktara_platform::{InputEvent, Key, PointerId};

use crate::{Composer, DispatchResult, EventContext, EventControl, EventDispatcher, EventHandlerId, EventKind, EventPhase, EventRoute, EventRouter, ReconcileError, ReconcileStats, ScheduleError, Scheduler, State, Subscription, reconcile};

/// Runtime errors surfaced to the platform host.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum RuntimeError {
    /// Scheduler rejected the operation.
    Schedule(ScheduleError),
    /// Layout rejected the retained tree.
    Layout(LayoutError),
    /// Retained-tree reconciliation rejected the composed tree.
    Reconcile(ReconcileError),
    /// Renderer rejected the frame.
    Render(RenderError),
}

impl From<ScheduleError> for RuntimeError {
    fn from(value: ScheduleError) -> Self { Self::Schedule(value) }
}
impl From<LayoutError> for RuntimeError {
    fn from(value: LayoutError) -> Self { Self::Layout(value) }
}
impl From<ReconcileError> for RuntimeError {
    fn from(value: ReconcileError) -> Self { Self::Reconcile(value) }
}
impl From<RenderError> for RuntimeError {
    fn from(value: RenderError) -> Self { Self::Render(value) }
}

/// Coordinates state invalidation, layout and renderer submission.
///
/// The builder and scene painter run only from render_frame on the bound UI
/// thread. Platform hosts own the event loop and call render_frame when ready.
pub struct UiRuntime<R, B, P>
where
    R: Renderer,
    B: FnMut(&mut Composer) -> LayoutNode,
    P: FnMut(&LayoutNode) -> Scene,
{
    renderer: R,
    builder: B,
    painter: P,
    composer: Composer,
    event_router: EventRouter,
    event_dispatcher: EventDispatcher,
    scheduler: Scheduler,
    dirty: Arc<AtomicBool>,
    root: Option<LayoutNode>,
    scene: Scene,
    viewport: Size,
    scale: UiScale,
    subscriptions: Vec<Box<dyn ErasedSubscription>>,
    last_node_count: usize,
    last_reconcile: ReconcileStats,
}

trait ErasedSubscription {}
impl<T: 'static> ErasedSubscription for Subscription<T> {}

impl<R, B, P> UiRuntime<R, B, P>
where
    R: Renderer,
    B: FnMut(&mut Composer) -> LayoutNode,
    P: FnMut(&LayoutNode) -> Scene,
{
    /// Creates a runtime and configures the renderer's initial surface metrics.
    pub fn new(
        mut renderer: R,
        builder: B,
        painter: P,
        viewport: Size,
        scale: UiScale,
    ) -> Result<Self, RuntimeError> {
        renderer.resize(frame_info(viewport, scale))?;
        Ok(Self {
            renderer,
            builder,
            painter,
            composer: Composer::new(),
            event_router: EventRouter::new(),
            event_dispatcher: EventDispatcher::new(),
            scheduler: Scheduler::new(),
            dirty: Arc::new(AtomicBool::new(true)),
            root: None,
            scene: Scene::new(),
            viewport,
            scale,
            subscriptions: Vec::new(),
            last_node_count: 0,
            last_reconcile: ReconcileStats::default(),
        })
    }

    /// Binds the runtime to the calling host/UI thread.
    pub fn start(&self) -> Result<(), RuntimeError> {
        self.scheduler.bind_current_thread()?;
        Ok(())
    }

    /// Watches state and schedules one coalesced rebuild when it changes.
    pub fn watch<T>(&mut self, state: &State<T>)
    where
        T: Clone + PartialEq + Send + 'static,
    {
        let weak: Weak<AtomicBool> = Arc::downgrade(&self.dirty);
        let scheduler = self.scheduler.clone();
        let subscription = state.subscribe(move |_, _| {
            let weak_dirty = weak.clone();
            scheduler.schedule(1, move || {
                if let Some(dirty) = weak_dirty.upgrade() {
                    dirty.store(true, Ordering::Release);
                }
            });
        });
        self.subscriptions.push(Box::new(subscription));
    }

    /// Marks the retained UI as requiring composition and layout.
    pub fn invalidate(&self) { self.dirty.store(true, Ordering::Release); }

    /// Changes logical viewport dimensions and backing-pixel scale.
    pub fn resize(&mut self, viewport: Size, scale: UiScale) -> Result<(), RuntimeError> {
        self.renderer.resize(frame_info(viewport, scale))?;
        self.viewport = viewport;
        self.scale = scale;
        self.invalidate();
        Ok(())
    }

    /// Flushes queued state changes, rebuilds if dirty, and submits the scene.
    pub fn render_frame(&mut self) -> Result<usize, RuntimeError> {
        self.scheduler.flush(10_000)?;
        if self.dirty.swap(false, Ordering::AcqRel) {
            let candidate = self.composer.compose(|composer| (self.builder)(composer));
            let (mut root, reconcile_stats) = match reconcile(self.root.clone(), candidate) {
                Ok(result) => result,
                Err(error) => {
                    self.dirty.store(true, Ordering::Release);
                    return Err(RuntimeError::Reconcile(error));
                }
            };
            if let Err(error) = compute_layout(&mut root, self.viewport) {
                self.dirty.store(true, Ordering::Release);
                return Err(RuntimeError::Layout(error));
            }
            self.last_reconcile = reconcile_stats;
            self.last_node_count = count_nodes(&root);
            self.scene = (self.painter)(&root);
            self.root = Some(root);
            if let Some(root) = &self.root {
                self.event_router.prune_stale_targets(root);
                self.event_dispatcher.prune_nodes(|id| contains_node(root, id));
            }
        }
        self.renderer.render(&self.scene)?;
        Ok(self.last_node_count)
    }

    /// Returns the most recently composed and arranged root node.
    #[must_use]
    pub fn root(&self) -> Option<&LayoutNode> { self.root.as_ref() }

    /// Returns the active scene.
    #[must_use]
    pub fn scene(&self) -> &Scene { &self.scene }

    /// Resolves a normalized host event against the latest retained tree.
    pub fn route_event(&mut self, event: &InputEvent) -> Option<EventRoute> {
        self.event_router.route(self.root.as_ref()?, event)
    }

    /// Sets keyboard focus on a retained node, or clears focus with None.
    pub fn focus(&mut self, node: Option<NodeId>) -> bool {
        let Some(root) = self.root.as_ref() else { return node.is_none() };
        self.event_router.focus(root, node)
    }

    /// Captures a pointer for a retained node until pointer-up or cancellation.
    pub fn capture_pointer(&mut self, pointer: PointerId, node: NodeId) -> bool {
        let Some(root) = self.root.as_ref() else { return false };
        self.event_router.capture_pointer(root, pointer, node)
    }

    /// Moves keyboard focus through the configured tab order.
    pub fn move_focus(&mut self, backwards: bool) -> Option<NodeId> {
        self.event_router.move_focus(self.root.as_ref()?, backwards)
    }

    /// Configures the tab/focus traversal order.
    pub fn set_focus_order(&mut self, order: Vec<NodeId>) {
        self.event_router.set_focus_order(order);
    }

    /// Registers a callback on an existing node and returns its stable handle.
    pub fn add_event_handler(
        &mut self,
        node: NodeId,
        kind: EventKind,
        phase: EventPhase,
        callback: impl for<'a> FnMut(&EventContext<'a>) -> EventControl + 'static,
    ) -> Option<EventHandlerId> {
        if !self.root.as_ref().is_some_and(|root| contains_node(root, node)) {
            return None;
        }
        Some(self.event_dispatcher.add(node, kind, phase, callback))
    }

    /// Removes a previously registered callback.
    pub fn remove_event_handler(&mut self, id: EventHandlerId) -> bool {
        self.event_dispatcher.remove(id)
    }

    /// Resolves and dispatches an input event through capture, target and bubble phases.
    pub fn dispatch_event(&mut self, event: &InputEvent) -> Option<DispatchResult> {
        let route = self.route_event(event)?;
        let result = self.event_dispatcher.dispatch(&route, event);
        if !result.default_prevented {
            if let InputEvent::KeyDown { key: Key::Tab, modifiers, .. } = event {
                if let Some(root) = self.root.as_ref() {
                    self.event_router.move_focus(root, modifiers.shift);
                }
            }
        }
        Some(result)
    }

    /// Returns the number of registered component event callbacks.
    #[must_use]
    pub fn event_handler_count(&self) -> usize {
        self.event_dispatcher.handler_count()
    }

    /// Returns the node currently holding keyboard focus.
    #[must_use]
    pub const fn focused_node(&self) -> Option<NodeId> {
        self.event_router.focused()
    }

    /// Returns the renderer for host-specific diagnostics or resource loading.
    pub fn renderer(&self) -> &R { &self.renderer }

    /// Returns the number of nodes in the latest composed tree.
    #[must_use]
    pub const fn node_count(&self) -> usize { self.last_node_count }

    /// Returns the number of pending unique scheduler tasks.
    #[must_use]
    pub fn scheduler_pending(&self) -> usize { self.scheduler.pending_count() }

    /// Returns identity counts from the most recent reconciliation pass.
    #[must_use]
    pub const fn last_reconcile(&self) -> ReconcileStats { self.last_reconcile }

    /// Cancels subscriptions and pending invalidation work.
    pub fn shutdown(&mut self) {
        self.subscriptions.clear();
        self.scheduler.cancel(1);
        self.root = None;
        self.event_router = EventRouter::new();
        self.event_dispatcher = EventDispatcher::new();
        self.scene = Scene::new();
        self.last_node_count = 0;
        self.last_reconcile = ReconcileStats::default();
    }
}

fn frame_info(viewport: Size, scale: UiScale) -> FrameInfo {
    FrameInfo {
        logical_size: viewport,
        physical_size: Size::new(
            scale.to_physical(viewport.width),
            scale.to_physical(viewport.height),
        ),
        scale_factor: scale.factor(),
    }
}

fn contains_node(root: &LayoutNode, id: NodeId) -> bool {
    root.id == id || root.children.iter().any(|child| contains_node(child, id))
}

fn count_nodes(root: &LayoutNode) -> usize {
    1 + root.children.iter().map(count_nodes).sum::<usize>()
}
