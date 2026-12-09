import pytest

from yuktara_ui.native import (
    AnimationManager,
    DecaySpec,
    NativeRuntime,
    SpringSpec,
)
from yuktara_ui.native.layout import LayoutNode, Size
from yuktara_ui.native.platform.dispatcher import InputDispatcher
from yuktara_ui.native.platform.events import (
    EventType,
    InputEvent,
    KeyEvent,
    PointerEvent,
)
from yuktara_ui.native.rendering import LayoutTreePainter


class FakeRenderer:
    def clear(self, _color):
        pass

    def draw_rect(self, *_args, **_kwargs):
        pass


class FakeRenderer:
    def __init__(self):
        self.ops = []

    def clear(self, color):
        self.ops.append(("clear", color))

    def draw_rect(self, *args, **kwargs):
        self.ops.append(("rect", args, kwargs))

    def draw_stroke_rect(self, *args, **kwargs):
        self.ops.append(("stroke", args, kwargs))

    def draw_text(self, *args, **kwargs):
        self.ops.append(("text", args, kwargs))


def test_runtime_animates_opacity_with_host_clock_and_repaints():
    renderer = FakeRenderer()
    node = LayoutNode.box(width=100, height=40, background="#336699")
    runtime = NativeRuntime(lambda: node, renderer, 160, 100)
    runtime.start()
    before = runtime.frame_count
    completed = []
    handle = runtime.animate(node, "opacity", 0.0, duration_ms=100,
                             easing="linear", on_complete=lambda: completed.append(True))
    assert handle in runtime.animations.handles
    assert runtime.frame_count == before

    runtime.advance_time(25)
    assert node.opacity == pytest.approx(0.75)
    assert runtime.frame_count > before
    assert completed == []

    runtime.advance_time(75)
    assert node.opacity == 0.0
    assert runtime.animations.active_count == 0
    assert completed == [True]
    runtime.stop()


def test_animation_easing_replacement_and_cancel():
    class Target:
        value = 0.0

    target = Target()
    manager = AnimationManager()
    first = manager.animate(target, "value", 100, duration_ms=100, easing="linear")
    manager.advance_time(25)
    assert target.value == pytest.approx(25)

    second = manager.animate(target, "value", 50, duration_ms=100, easing="ease_out")
    assert manager.cancel(first) is False
    assert manager.cancel(second) is True
    assert manager.active_count == 0
    assert target.value == pytest.approx(25)


def test_reduced_motion_finishes_current_and_future_animations_immediately():
    class Target:
        value = 0.0

    target = Target()
    completed = []
    manager = AnimationManager()
    manager.animate(target, "value", 1, duration_ms=500,
                    on_complete=lambda: completed.append("first"))
    manager.set_reduced_motion(True)
    assert target.value == 1
    assert manager.active_count == 0
    assert completed == ["first"]

    manager.animate(target, "value", 0, duration_ms=500,
                    on_complete=lambda: completed.append("second"))
    assert target.value == 0
    assert completed == ["first", "second"]


def test_animation_validates_time_values_easing_and_opacity_range():
    node = LayoutNode.box()
    manager = AnimationManager()
    with pytest.raises(ValueError):
        manager.animate(node, "opacity", 2, duration_ms=10)
    with pytest.raises(ValueError):
        manager.animate(node, "opacity", 0, duration_ms=-1)
    with pytest.raises(ValueError):
        manager.animate(node, "opacity", 0, duration_ms=10, easing="spring")
    with pytest.raises(ValueError):
        manager.advance_time(float("nan"))
    with pytest.raises(AttributeError):
        manager.animate(node, "missing", 1)


@pytest.mark.parametrize(
    "spec",
    [
        SpringSpec(damping_ratio=0.6, stiffness=300),
        SpringSpec(damping_ratio=1.0, stiffness=300),
        SpringSpec(damping_ratio=1.5, stiffness=300),
    ],
)
def test_spring_animation_settles_and_completes_once(spec):
    class Target:
        value = 0.0

    target = Target()
    completed = []
    manager = AnimationManager()
    handle = manager.animate_spring(
        target, "value", 1.0, spec=spec,
        on_complete=lambda: completed.append(handle),
    )

    for _ in range(600):
        manager.advance_time(16)
        if manager.active_count == 0:
            break

    assert manager.active_count == 0
    assert target.value == 1.0
    assert completed == [handle]


def test_spring_uses_initial_velocity_and_cancel_finish_snaps_to_target():
    class Target:
        value = 0.0

    target = Target()
    manager = AnimationManager()
    handle = manager.animate_spring(
        target, "value", 1.0, spec=SpringSpec.bouncy(),
        initial_velocity=5.0,
    )
    manager.advance_time(20)
    assert target.value > 0.0
    assert manager.cancel(handle, finish=True)
    assert target.value == 1.0
    assert manager.active_count == 0


def test_decay_animation_applies_friction_and_respects_bounds():
    class Target:
        value = 0.0

    target = Target()
    completed = []
    manager = AnimationManager()
    handle = manager.animate_decay(
        target, "value", 100.0,
        spec=DecaySpec(friction=5.0, velocity_threshold=1.0, maximum=10.0),
        on_complete=lambda: completed.append(True),
    )
    manager.advance_time(100)
    assert 0.0 < target.value < 10.0

    for _ in range(600):
        manager.advance_time(16)
        if manager.active_count == 0:
            break

    assert target.value == 10.0
    assert manager.active_count == 0
    assert completed == [True]
    assert manager.cancel(handle) is False


def test_decay_reduced_motion_finishes_immediately_and_validates_specs():
    class Target:
        value = 0.0

    target = Target()
    manager = AnimationManager(reduced_motion=True)
    manager.animate_decay(target, "value", 10.0, spec=DecaySpec(friction=2.0))
    assert target.value == pytest.approx(5.0)
    assert manager.active_count == 0

    with pytest.raises(ValueError):
        DecaySpec(minimum=10, maximum=0)


def test_runtime_spring_and_decay_wrappers_use_the_host_clock():
    class Target:
        value = 0.0

    runtime = NativeRuntime(lambda: LayoutNode.box(), FakeRenderer(), 120, 80)
    runtime.start()
    target = Target()
    spring = runtime.animate_spring(target, "value", 1.0, spec=SpringSpec.gentle())
    runtime.advance_time(2000)
    assert target.value == pytest.approx(1.0)
    assert spring not in runtime.animations.handles

    target.value = 0.0
    runtime.animate_decay(
        target, "value", 10.0,
        spec=DecaySpec(friction=2.0, velocity_threshold=0.1),
    )
    runtime.advance_time(3000)
    assert target.value == pytest.approx(5.0)
    assert runtime.animations.active_count == 0
    runtime.stop()


def test_animate_float_as_state_accepts_spring_spec_and_named_easing():
    from yuktara_ui.native.compose.animations import animate_float_as_state
    from yuktara_ui.native.compose.state import composable, mutable_state_of

    target = mutable_state_of(0.0)

    @composable
    def screen():
        value = animate_float_as_state(
            target.value,
            spring_spec=SpringSpec.gentle(),
            easing="ease_out_sine",
        )
        return LayoutNode.box(opacity=value.value)

    runtime = NativeRuntime(screen, FakeRenderer(), 120, 80)
    runtime.start()
    target.value = 1.0
    runtime.process_pending()
    assert runtime.animation_clock._animations
    for _ in range(600):
        runtime.advance_time(16)
        if not runtime.animation_clock._animations:
            break
    assert runtime.root.opacity == 1.0
    assert runtime.animation_clock._animations == {}
    runtime.stop()


def test_reduced_motion_finishes_compose_animations_and_skips_new_tweens():
    from yuktara_ui.native.compose.animations import animate_float_as_state
    from yuktara_ui.native.compose.state import composable, mutable_state_of

    target = mutable_state_of(0.0)

    @composable
    def screen():
        value = animate_float_as_state(target.value, duration_ms=100)
        return LayoutNode.box(opacity=value.value)

    runtime = NativeRuntime(screen, FakeRenderer(), 120, 80)
    runtime.start()
    target.value = 1.0
    runtime.process_pending()
    assert runtime.animation_clock._animations

    runtime.set_reduced_motion(True)
    assert runtime.root.opacity == 1.0
    assert runtime.animation_clock._animations == {}

    target.value = 0.0
    runtime.process_pending()
    assert runtime.root.opacity == 0.0
    assert runtime.animation_clock._animations == {}
    runtime.stop()


def test_easing_curves_have_expected_endpoints():
    for easing in ("ease_in_sine", "ease_out_quint", "ease_out_back", "ease_out_bounce"):
        assert AnimationManager.EASINGS[easing](0.0) == pytest.approx(0.0)
        assert AnimationManager.EASINGS[easing](1.0) == pytest.approx(1.0)


def test_overshooting_easing_keeps_opacity_in_valid_range():
    node = LayoutNode.box(opacity=0.0)
    manager = AnimationManager()
    manager.animate(node, "opacity", 1.0, duration_ms=100, easing="ease_out_back")
    manager.advance_time(70)
    assert 0.0 <= node.opacity <= 1.0
    manager.finish_all()
    assert node.opacity == 1.0


@pytest.mark.parametrize(
    "role",
    [
        "button", "checkbox", "switch", "radio", "slider", "textbox",
        "combobox", "tab", "radio-group", "segment", "menuitem", "link",
    ],
)
def test_runtime_applies_animated_hover_and_press_feedback_to_interactive_roles(role):
    node = LayoutNode(
        "box",
        width=80,
        height=32,
        accessibility_role=role,
        on_click=lambda _event: None,
    )
    runtime = NativeRuntime(lambda: node, FakeRenderer(), 120, 60)
    runtime.start()

    def pointer_event(event_type, x=10):
        return InputEvent(
            event_type,
            pointer=PointerEvent(x=x, y=10, button=1),
        )

    runtime.dispatch(pointer_event(EventType.POINTER_MOTION))
    runtime.advance_time(16)
    assert 0.0 < node.opacity < 1.0
    hover_opacity = node.opacity

    runtime.dispatch(pointer_event(EventType.POINTER_DOWN))
    runtime.advance_time(16)
    assert node.opacity < hover_opacity

    runtime.dispatch(pointer_event(EventType.POINTER_UP))
    runtime.dispatch(pointer_event(EventType.POINTER_MOTION, x=150))
    for _ in range(120):
        runtime.advance_time(16)
        if runtime.animations.active_count == 0:
            break
    assert node.opacity == pytest.approx(1.0)
    runtime.stop()


def test_interaction_motion_respects_reduced_motion_preference():
    node = LayoutNode(
        "box",
        width=80,
        height=32,
        accessibility_role="button",
        on_click=lambda _event: None,
    )
    runtime = NativeRuntime(
        lambda: node, FakeRenderer(), 120, 60, reduced_motion=True,
    )
    runtime.start()
    runtime.dispatch(InputEvent(
        EventType.POINTER_DOWN,
        pointer=PointerEvent(x=10, y=10, button=1),
    ))
    assert node.opacity == pytest.approx(runtime.MOTION_OPACITY["pressed"])
    assert runtime.animations.active_count == 0

    runtime.dispatch(InputEvent(
        EventType.POINTER_UP,
        pointer=PointerEvent(x=10, y=10, button=1),
    ))
    runtime.dispatch(InputEvent(
        EventType.KEY_DOWN,
        key=KeyEvent(keycode=32, scancode=0, modifiers=0),
    ))
    assert node.opacity == pytest.approx(runtime.MOTION_OPACITY["pressed"])
    assert runtime.animations.active_count == 0
    runtime.stop()


def test_composable_animation_retargets_without_leaving_stale_steps():
    from yuktara_ui.native.compose.animations import animate_float_as_state
    from yuktara_ui.native.compose.state import composable, mutable_state_of

    target = mutable_state_of(0.0)

    @composable
    def screen():
        value = animate_float_as_state(target.value, duration_ms=100)
        return LayoutNode.box(opacity=value.value)

    runtime = NativeRuntime(screen, FakeRenderer(), 120, 80)
    runtime.start()
    target.value = 1.0
    runtime.process_pending()
    runtime.advance_time(50)
    current = runtime.root.opacity
    assert current == pytest.approx(0.875)

    target.value = 0.0
    runtime.process_pending()
    assert len(runtime.animation_clock._animations) == 1
    runtime.advance_time(50)
    assert runtime.root.opacity == pytest.approx(current * 0.125)
    runtime.advance_time(50)
    assert runtime.root.opacity == 0.0
    assert runtime.animation_clock._animations == {}
    runtime.stop()


def test_runtime_animation_clocks_are_isolated_and_paint_in_the_same_tick():
    from yuktara_ui.native.compose.animations import animate_float_as_state
    from yuktara_ui.native.compose.state import composable, mutable_state_of

    targets = [mutable_state_of(0.0), mutable_state_of(0.0)]
    runtimes = []
    for target in targets:
        @composable
        def screen(target=target):
            value = animate_float_as_state(target.value, duration_ms=100)
            return LayoutNode.box(opacity=value.value)

        runtime = NativeRuntime(screen, FakeRenderer(), 120, 80)
        runtime.start()
        runtimes.append(runtime)

    targets[0].value = 1.0
    runtimes[0].process_pending()
    before = runtimes[0].frame_count
    runtimes[0].advance_time(50)

    assert runtimes[0].root.opacity == pytest.approx(0.875)
    assert runtimes[0].frame_count == before + 1
    assert runtimes[1].root.opacity == 0.0

    for runtime in runtimes:
        runtime.stop()


@pytest.mark.parametrize(
    "kwargs,error",
    [
        ({"duration_ms": -1}, ValueError),
        ({"duration_ms": float("inf")}, ValueError),
        ({"spring": 1}, TypeError),
        ({"spring": True, "stiffness": 0}, ValueError),
    ],
)
def test_animate_float_as_state_rejects_invalid_parameters(kwargs, error):
    from yuktara_ui.native.compose.animations import animate_float_as_state

    with pytest.raises(error):
        animate_float_as_state(1.0, **kwargs)


def test_inherited_opacity_multiplies_fill_and_text_alpha():
    renderer = FakeRenderer()
    child = LayoutNode("text", text="child", width=60, height=20,
                       background="#FF0000", opacity=0.5)
    root = LayoutNode.box(child, width=100, height=50,
                          background="#0000FF", opacity=0.5)
    runtime = NativeRuntime(lambda: root, renderer, 120, 80)
    runtime.start()
    rect_colors = [op[1][4] for op in renderer.ops if op[0] == "rect"]
    assert (rect_colors[0] >> 24) & 0xFF == 128
    assert (rect_colors[1] >> 24) & 0xFF == 64
    text_colors = [op[2]["color"] for op in renderer.ops if op[0] == "text"]
    assert text_colors and ((text_colors[-1] >> 24) & 0xFF) == 64
    runtime.stop()


def test_keyboard_focused_node_gets_visible_focus_ring():
    renderer = FakeRenderer()
    node = LayoutNode("box", width=80, height=30, accessibility_role="button",
                      accessibility_focused=True, focus_visible=True,
                      background="#FFFFFF")
    runtime = NativeRuntime(lambda: node, renderer, 120, 80)
    runtime.start()
    strokes = [op for op in renderer.ops if op[0] == "stroke"]
    assert strokes
    assert strokes[-1][2]["stroke_width"] == 2.0
    runtime.stop()


def test_opacity_uses_group_layer_when_renderer_supports_compositing():
    class LayerRenderer(FakeRenderer):
        def save_layer(self, opacity):
            self.ops.append(("save_layer", opacity))

        def restore(self):
            self.ops.append(("restore",))

    renderer = LayerRenderer()
    child = LayoutNode("text", text="child", background="#FF0000", width=60, height=20)
    root = LayoutNode.box(child, width=100, height=50,
                          background="#0000FF", opacity=0.5)
    runtime = NativeRuntime(lambda: root, renderer, 120, 80)
    runtime.start()
    assert ("save_layer", 0.5) in renderer.ops
    # Colors remain fully opaque inside the group; the compositor applies alpha once.
    colors = [op[1][4] for op in renderer.ops if op[0] == "rect"]
    assert all(((color >> 24) & 0xFF) == 255 for color in colors)
    assert renderer.ops[-1] == ("restore",)
    runtime.stop()


def test_skia_renderer_uses_save_layer_with_paint_alpha():
    from yuktara_ui.native.renderer import SkiaRenderer

    calls = []

    class Paint:
        def setAlphaf(self, value):
            self.alpha = value

    class Canvas:
        def saveLayer(self, bounds, paint):
            calls.append((bounds, paint.alpha))
            return 7

    class FakeSkia:
        @staticmethod
        def Paint():
            return Paint()

    renderer = object.__new__(SkiaRenderer)
    renderer._skia = FakeSkia
    renderer._canvas = Canvas()
    assert renderer.save_layer(0.35) == 7
    assert calls == [(None, 0.35)]
    with pytest.raises(ValueError):
        renderer.save_layer(1.5)


def test_runtime_stop_discards_active_animations_without_completion():
    node = LayoutNode.box(opacity=1.0)
    runtime = NativeRuntime(lambda: node, FakeRenderer(), 120, 80)
    runtime.start()
    completed = []
    runtime.animate(node, "opacity", 0.0, duration_ms=100,
                    on_complete=lambda: completed.append(True))
    assert runtime.animations.active_count == 1
    runtime.stop()
    assert runtime.animations.active_count == 0
    assert completed == []
    assert node.opacity == 1.0


def test_layout_node_rejects_opacity_outside_zero_to_one():
    with pytest.raises(ValueError):
        LayoutNode.box(opacity=-0.1)
    with pytest.raises(ValueError):
        LayoutNode.box(opacity=1.1)
