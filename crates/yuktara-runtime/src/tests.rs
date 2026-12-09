use std::sync::{Arc, Mutex};
use yuktara_core::{NodeId, Size, UiScale};
use yuktara_layout::{LayoutNode, LayoutStyle};
use yuktara_renderer::{FrameInfo, RenderError, Renderer, RendererCapabilities, Scene};
use crate::{Scheduler, State, UiRuntime};

#[derive(Default)]
struct TestRenderer {
    frames: Arc<Mutex<usize>>,
    last_frame: Option<FrameInfo>,
}

impl Renderer for TestRenderer {
    fn capabilities(&self) -> RendererCapabilities { RendererCapabilities::default() }
    fn resize(&mut self, frame: FrameInfo) -> Result<(), RenderError> {
        self.last_frame = Some(frame);
        Ok(())
    }
    fn render(&mut self, _scene: &Scene) -> Result<(), RenderError> {
        *self.frames.lock().unwrap() += 1;
        Ok(())
    }
}

fn root() -> LayoutNode {
    LayoutNode::new(NodeId(1), LayoutStyle::default())
}

#[test]
fn state_notifies_only_when_value_changes_and_drop_cancels() {
    let state = State::new(1_u32);
    let calls = Arc::new(Mutex::new(0));
    let observed = Arc::clone(&calls);
    let subscription = state.subscribe(move |_, _| *observed.lock().unwrap() += 1);
    assert!(!state.set(1));
    assert!(state.set(2));
    assert_eq!(*calls.lock().unwrap(), 1);
    drop(subscription);
    state.set(3);
    assert_eq!(*calls.lock().unwrap(), 1);
}

#[test]
fn scheduler_coalesces_tasks_by_key_and_honors_batches() {
    let scheduler = Scheduler::new();
    let calls = Arc::new(Mutex::new(Vec::new()));
    let first = Arc::clone(&calls);
    scheduler.schedule(7, move || first.lock().unwrap().push(1));
    let second = Arc::clone(&calls);
    scheduler.schedule(7, move || second.lock().unwrap().push(2));
    scheduler.begin_batch();
    assert_eq!(scheduler.flush(10).unwrap(), 0);
    scheduler.end_batch().unwrap();
    assert_eq!(scheduler.flush(10).unwrap(), 1);
    assert_eq!(*calls.lock().unwrap(), vec![2]);
}

#[test]
fn runtime_composes_lays_out_and_renders() {
    let frames = Arc::new(Mutex::new(0));
    let renderer = TestRenderer { frames: Arc::clone(&frames), last_frame: None };
    let mut runtime = UiRuntime::new(
        renderer,
        |_| root(),
        |_| Scene::new(),
        Size::new(640.0, 480.0),
        UiScale::new(2.0),
    ).unwrap();
    runtime.start().unwrap();
    assert_eq!(runtime.render_frame().unwrap(), 1);
    assert_eq!(*frames.lock().unwrap(), 1);
    assert_eq!(runtime.renderer().last_frame.unwrap().physical_size, Size::new(1280.0, 960.0));
}

#[test]
fn watched_state_schedules_a_recomposition() {
    let state = State::new(0_u32);
    let builds = Arc::new(Mutex::new(0));
    let build_count = Arc::clone(&builds);
    let mut runtime = UiRuntime::new(
        TestRenderer::default(),
        move |_| {
            *build_count.lock().unwrap() += 1;
            root()
        },
        |_| Scene::new(),
        Size::new(100.0, 100.0),
        UiScale::new(1.0),
    ).unwrap();
    runtime.start().unwrap();
    runtime.watch(&state);
    runtime.render_frame().unwrap();
    state.set(1);
    runtime.render_frame().unwrap();
    assert_eq!(*builds.lock().unwrap(), 2);
}

#[test]
fn multiple_state_changes_coalesce_to_one_rebuild() {
    let state = State::new(0_u32);
    let builds = Arc::new(Mutex::new(0));
    let build_count = Arc::clone(&builds);
    let mut runtime = UiRuntime::new(
        TestRenderer::default(),
        move |_| {
            *build_count.lock().unwrap() += 1;
            root()
        },
        |_| Scene::new(),
        Size::new(100.0, 100.0),
        UiScale::new(1.0),
    ).unwrap();
    runtime.start().unwrap();
    runtime.watch(&state);
    runtime.render_frame().unwrap();
    state.set(1);
    state.set(2);
    state.set(3);
    runtime.render_frame().unwrap();
    assert_eq!(*builds.lock().unwrap(), 2);
}

#[test]
fn worker_thread_state_updates_are_flushed_on_ui_thread() {
    let state = State::new(0_u32);
    let builds = Arc::new(Mutex::new(0));
    let build_count = Arc::clone(&builds);
    let mut runtime = UiRuntime::new(
        TestRenderer::default(),
        move |_| {
            *build_count.lock().unwrap() += 1;
            root()
        },
        |_| Scene::new(),
        Size::new(100.0, 100.0),
        UiScale::new(1.0),
    ).unwrap();
    runtime.start().unwrap();
    runtime.watch(&state);
    runtime.render_frame().unwrap();
    let worker_state = state.clone();
    std::thread::spawn(move || worker_state.set(10)).join().unwrap();
    runtime.render_frame().unwrap();
    assert_eq!(*builds.lock().unwrap(), 2);
}

#[test]
fn shutdown_cancels_state_subscriptions() {
    let state = State::new(0_u32);
    let mut runtime = UiRuntime::new(
        TestRenderer::default(),
        |_| root(),
        |_| Scene::new(),
        Size::new(100.0, 100.0),
        UiScale::new(1.0),
    ).unwrap();
    runtime.start().unwrap();
    runtime.watch(&state);
    runtime.render_frame().unwrap();
    runtime.shutdown();
    state.set(1);
    assert_eq!(runtime.scheduler_pending(), 0);
    assert!(runtime.root().is_none());

#[test]
fn runtime_remember_slots_survive_recomposition() {
    let mut runtime = UiRuntime::new(
        TestRenderer::default(),
        |composer| {
            let generation = composer.remember(|| 0_u32);
            *generation += 1;
            let mut node = root();
            node.intrinsic_size = Size::new(*generation as f32, 1.0);
            node
        },
        |_| Scene::new(),
        Size::new(100.0, 100.0),
        UiScale::new(1.0),
    ).unwrap();
    runtime.start().unwrap();
    runtime.render_frame().unwrap();
    assert_eq!(runtime.root().unwrap().intrinsic_size.width, 1.0);
    runtime.invalidate();
    runtime.render_frame().unwrap();
    assert_eq!(runtime.root().unwrap().intrinsic_size.width, 2.0);
}

#[test]
fn runtime_routes_pointer_and_keyboard_events() {
    use yuktara_core::Point;
    use yuktara_layout::Position;
    use yuktara_platform::{InputEvent, Key, KeyCode, Modifiers, PointerEvent, PointerId, PointerKind};

    let mut runtime = UiRuntime::new(
        TestRenderer::default(),
        |_| {
            let mut root = root();
            let mut style = LayoutStyle::default();
            style.position = Position::Absolute;
            let mut child = LayoutNode::new(NodeId(2), style);
            child.intrinsic_size = Size::new(40.0, 40.0);
            root.push(child);
            root
        },
        |_| Scene::new(),
        Size::new(100.0, 100.0),
        UiScale::new(1.0),
    ).unwrap();
    runtime.start().unwrap();
    runtime.render_frame().unwrap();

    let pointer = InputEvent::PointerDown(PointerEvent {
        id: PointerId(5),
        kind: PointerKind::Mouse,
        position: Point::new(10.0, 10.0),
        button: None,
        buttons: 1,
        pressure: None,
        tilt_x: None,
        tilt_y: None,
        modifiers: Modifiers::default(),
    });
    assert_eq!(runtime.route_event(&pointer).unwrap().target, NodeId(2));
    assert!(runtime.focus(Some(NodeId(2))));
    let key = InputEvent::KeyDown {
        code: KeyCode(13), key: Key::Enter, repeat: false,
        modifiers: Modifiers::default(),
    };
    assert_eq!(runtime.route_event(&key).unwrap().target, NodeId(2));
}


#[test]
fn runtime_dispatches_capture_target_and_bubble_handlers() {
    use std::cell::RefCell;
    use std::rc::Rc;
    use yuktara_core::Point;
    use yuktara_layout::Position;
    use yuktara_platform::{InputEvent, Modifiers, PointerEvent, PointerId, PointerKind};
    use crate::{EventKind, EventPhase, EventControl};

    let mut runtime = UiRuntime::new(
        TestRenderer::default(),
        |_| {
            let mut root = root();
            let mut style = LayoutStyle::default();
            style.position = Position::Absolute;
            let mut child = LayoutNode::new(NodeId(2), style);
            child.intrinsic_size = Size::new(40.0, 40.0);
            root.push(child);
            root
        },
        |_| Scene::new(),
        Size::new(100.0, 100.0),
        UiScale::new(1.0),
    ).unwrap();
    runtime.start().unwrap();
    runtime.render_frame().unwrap();

    let calls = Rc::new(RefCell::new(Vec::new()));
    for (node, phase, label) in [
        (NodeId(1), EventPhase::Capture, "capture"),
        (NodeId(2), EventPhase::Target, "target"),
        (NodeId(1), EventPhase::Bubble, "bubble"),
    ] {
        let calls = Rc::clone(&calls);
        assert!(runtime.add_event_handler(node, EventKind::PointerDown, phase, move |context| {
            assert_eq!(context.phase, phase);
            calls.borrow_mut().push(label);
            EventControl::default()
        }).is_some());
    }

    let event = InputEvent::PointerDown(PointerEvent {
        id: PointerId(9),
        kind: PointerKind::Mouse,
        position: Point::new(10.0, 10.0),
        button: None,
        buttons: 1,
        pressure: None,
        tilt_x: None,
        tilt_y: None,
        modifiers: Modifiers::default(),
    });
    let result = runtime.dispatch_event(&event).unwrap();
    assert_eq!(*calls.borrow(), vec!["capture", "target", "bubble"]);
    assert_eq!(result.handlers_run, 3);
    assert_eq!(runtime.event_handler_count(), 3);
}

#[test]
fn runtime_removes_handlers_when_nodes_leave_the_tree() {
    use std::sync::atomic::{AtomicBool, Ordering};
    use crate::{EventKind, EventPhase, EventControl};

    let include_child = Arc::new(AtomicBool::new(true));
    let build_flag = Arc::clone(&include_child);
    let mut runtime = UiRuntime::new(
        TestRenderer::default(),
        move |_| {
            let mut root = root();
            if build_flag.load(Ordering::Acquire) {
                let mut child = LayoutNode::new(NodeId(2), LayoutStyle::default());
                child.intrinsic_size = Size::new(20.0, 20.0);
                root.push(child);
            }
            root
        },
        |_| Scene::new(),
        Size::new(100.0, 100.0),
        UiScale::new(1.0),
    ).unwrap();
    runtime.start().unwrap();
    runtime.render_frame().unwrap();
    assert!(runtime.add_event_handler(NodeId(2), EventKind::PointerDown, EventPhase::Target, |_| {
        EventControl::default()
    }).is_some());
    assert_eq!(runtime.event_handler_count(), 1);

    include_child.store(false, Ordering::Release);
    runtime.invalidate();
    runtime.render_frame().unwrap();
    assert_eq!(runtime.event_handler_count(), 0);
}


#[test]
fn tab_focus_is_default_action_and_can_be_prevented() {
    use yuktara_core::Point;
    use yuktara_layout::Position;
    use yuktara_platform::{InputEvent, Key, KeyCode, Modifiers, PointerEvent, PointerId, PointerKind};
    use crate::{EventControl, EventKind, EventPhase};

    let mut runtime = UiRuntime::new(
        TestRenderer::default(),
        |_| {
            let mut root = root();
            let mut style = LayoutStyle::default();
            style.position = Position::Absolute;
            let mut child = LayoutNode::new(NodeId(2), style);
            child.intrinsic_size = Size::new(40.0, 40.0);
            root.push(child);
            root
        },
        |_| Scene::new(),
        Size::new(100.0, 100.0),
        UiScale::new(1.0),
    ).unwrap();
    runtime.start().unwrap();
    runtime.render_frame().unwrap();
    runtime.set_focus_order(vec![NodeId(1), NodeId(2)]);
    assert!(runtime.focus(Some(NodeId(1))));

    let tab = InputEvent::KeyDown {
        code: KeyCode(9), key: Key::Tab, repeat: false,
        modifiers: Modifiers::default(),
    };
    runtime.dispatch_event(&tab).unwrap();
    assert_eq!(runtime.focused_node(), Some(NodeId(2)));

    assert!(runtime.focus(Some(NodeId(1))));
    runtime.add_event_handler(NodeId(1), EventKind::KeyDown, EventPhase::Target, |_| {
        EventControl { stop_propagation: false, prevent_default: true }
    }).unwrap();
    let result = runtime.dispatch_event(&tab).unwrap();
    assert!(result.default_prevented);
    assert_eq!(runtime.focused_node(), Some(NodeId(1)));
}

}
