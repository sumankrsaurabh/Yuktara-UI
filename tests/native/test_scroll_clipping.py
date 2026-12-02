import pytest
from yuktara_ui.native.layout import LayoutEngine, LayoutNode, Rect, Size
from yuktara_ui.native.layout.engine import hit_test
from yuktara_ui.native.platform.dispatcher import InputDispatcher
from yuktara_ui.native.platform.events import EventType, InputEvent, PointerEvent
from yuktara_ui.native.rendering.tree_painter import LayoutTreePainter


def test_vertical_scroll_measures_content_and_clamps_offset():
    content=LayoutNode.column(
        LayoutNode("box",height=80,intrinsic_size=Size(100,80)),
        LayoutNode("box",height=90,intrinsic_size=Size(100,90)),
        spacing=4,
    )
    viewport=LayoutNode.scroll(content,width=120,height=100,scroll_axis="vertical")
    LayoutEngine().layout(viewport,Rect(0,0,120,100))
    assert viewport.content_size.height == 174
    assert viewport.max_scroll_y == 74
    viewport.scroll_y=1000
    LayoutEngine().layout(viewport,Rect(0,0,120,100))
    assert viewport.scroll_y == 74
    assert content.bounds.y == -74


def test_hit_testing_respects_scroll_viewport():
    inside=LayoutNode("box",height=100,intrinsic_size=Size(100,100))
    scroll=LayoutNode.scroll(inside,width=100,height=40)
    LayoutEngine().layout(scroll,Rect(0,0,100,40))
    assert hit_test(scroll,10,20) is inside
    assert hit_test(scroll,10,60) is None


def test_wheel_scrolls_nearest_scroll_ancestor():
    child=LayoutNode("box",height=300,intrinsic_size=Size(100,300))
    scroll=LayoutNode.scroll(child,width=100,height=100)
    LayoutEngine().layout(scroll,Rect(0,0,100,100))
    dispatcher=InputDispatcher(scroll)
    event=InputEvent(EventType.POINTER_WHEEL,pointer=PointerEvent(10,10,wheel_y=-1))
    result=dispatcher.dispatch(event)
    assert result.handled
    assert scroll.scroll_y == 40


def test_touch_drag_scrolls_and_stops_on_release_without_runtime_hook():
    child=LayoutNode("box",height=300,intrinsic_size=Size(100,300))
    scroll=LayoutNode.scroll(child,width=100,height=100)
    LayoutEngine().layout(scroll,Rect(0,0,100,100))
    dispatcher=InputDispatcher(scroll)
    dispatcher.dispatch(InputEvent(EventType.POINTER_DOWN,pointer=PointerEvent(10,70,source="touch",pointer_id=2)))
    dispatcher.dispatch(InputEvent(EventType.POINTER_MOTION,pointer=PointerEvent(10,30,source="touch",pointer_id=2)))
    assert scroll.scroll_y == 40


def test_touch_drag_reports_smoothed_velocity_for_runtime_inertia():
    child = LayoutNode("box", height=300, intrinsic_size=Size(100, 300))
    scroll = LayoutNode.scroll(child, width=100, height=100)
    LayoutEngine().layout(scroll, Rect(0, 0, 100, 100))
    ended = []
    dispatcher = InputDispatcher(
        scroll,
        on_touch_scroll_end=lambda chain, vx, vy: ended.append((chain, vx, vy)),
    )
    dispatcher.dispatch(InputEvent(
        EventType.POINTER_DOWN,
        timestamp_ns=1_000_000_000,
        pointer=PointerEvent(10, 70, source="touch", pointer_id=2),
    ))
    dispatcher.dispatch(InputEvent(
        EventType.POINTER_MOTION,
        timestamp_ns=1_016_000_000,
        pointer=PointerEvent(10, 30, source="touch", pointer_id=2),
    ))
    dispatcher.dispatch(InputEvent(
        EventType.POINTER_UP,
        timestamp_ns=1_016_000_000,
        pointer=PointerEvent(10, 30, source="touch", pointer_id=2),
    ))

    assert len(ended) == 1
    assert ended[0][0] == [scroll]
    assert ended[0][1] == 0.0
    assert ended[0][2] == pytest.approx(720.0)
    dispatcher.dispatch(InputEvent(EventType.POINTER_UP,pointer=PointerEvent(10,30,source="touch",pointer_id=2)))
    dispatcher.dispatch(InputEvent(EventType.POINTER_MOTION,pointer=PointerEvent(10,10,source="touch",pointer_id=2)))
    assert scroll.scroll_y == 40


class FakeRenderer:
    def __init__(self): self.ops=[]
    def clear(self,c): self.ops.append(("clear",c))
    def draw_rect(self,*args,**kwargs): self.ops.append(("rect",args,kwargs))
    def draw_text(self,*args,**kwargs): pass
    def save(self): self.ops.append(("save",))
    def clip_rect(self,*args): self.ops.append(("clip",args))
    def restore(self): self.ops.append(("restore",))


def test_runtime_applies_bounded_decay_after_touch_drag():
    from yuktara_ui.native.runtime import NativeRuntime

    content = LayoutNode("box", height=400, intrinsic_size=Size(100, 400))
    scroll = LayoutNode.scroll(content, width=100, height=100)
    runtime = NativeRuntime(lambda: scroll, FakeRenderer(), 100, 100)
    runtime.start()
    runtime.dispatch(InputEvent(
        EventType.POINTER_DOWN,
        timestamp_ns=1_000_000_000,
        pointer=PointerEvent(0.5, 0.8, source="touch", pointer_id=4),
    ))
    runtime.dispatch(InputEvent(
        EventType.POINTER_MOTION,
        timestamp_ns=1_016_000_000,
        pointer=PointerEvent(0.5, 0.4, source="touch", pointer_id=4),
    ))
    position = scroll.scroll_y
    assert position == 40
    runtime.dispatch(InputEvent(
        EventType.POINTER_UP,
        timestamp_ns=1_016_000_000,
        pointer=PointerEvent(0.5, 0.4, source="touch", pointer_id=4),
    ))

    assert runtime.animations.active_count == 1
    runtime.advance_time(100)
    assert position < scroll.scroll_y <= scroll.max_scroll_y
    runtime.stop()


def test_painter_clips_scroll_children_and_paints_thumb():
    child=LayoutNode("box",height=300,intrinsic_size=Size(100,300),background="#ff0000")
    scroll=LayoutNode.scroll(child,width=100,height=100)
    LayoutEngine().layout(scroll,Rect(0,0,100,100))
    renderer=FakeRenderer()
    LayoutTreePainter(renderer).paint(scroll)
    names=[op[0] for op in renderer.ops]
    assert names.index("save") < names.index("clip") < names.index("restore")
    assert names[-1] == "rect"  # scrollbar thumb is painted above clipped content



def test_container_clip_children_clips_descendants_only():
    child = LayoutNode("box", width=80, height=80, position="absolute", left=0, top=0, background="#ff0000")
    container = LayoutNode.box(child, width=40, height=40, clip_children=True, background="#ffffff")
    LayoutEngine().layout(container, Rect(0, 0, 40, 40))
    renderer = FakeRenderer()

    LayoutTreePainter(renderer).paint(container)

    clips = [op for op in renderer.ops if op[0] == "clip"]
    assert clips == [("clip", (0, 0, 40, 40))]
    names = [op[0] for op in renderer.ops]
    assert names.index("rect") < names.index("save") < names.index("clip") < names.index("restore")


def test_hit_testing_respects_container_child_clip():
    child = LayoutNode("box", width=80, height=80, position="absolute", left=0, top=0, intrinsic_size=Size(80, 80))
    container = LayoutNode.box(child, width=40, height=40, clip_children=True)
    LayoutEngine().layout(container, Rect(0, 0, 40, 40))

    assert hit_test(container, 20, 20) is child
    assert hit_test(container, 60, 20) is None


def test_container_clipping_is_opt_in():
    child = LayoutNode("box", width=80, height=80, background="#ff0000")
    container = LayoutNode.box(child, width=40, height=40)
    LayoutEngine().layout(container, Rect(0, 0, 40, 40))
    renderer = FakeRenderer()

    LayoutTreePainter(renderer).paint(container)

    assert not any(op[0] == "clip" for op in renderer.ops)


def test_nested_scroll_wheel_chains_to_parent_at_inner_boundary():
    inner_content = LayoutNode("box", height=200, intrinsic_size=Size(100, 200))
    inner = LayoutNode.scroll(inner_content, width=100, height=60)
    outer_content = LayoutNode.column(
        inner,
        LayoutNode("box", height=100, intrinsic_size=Size(100, 100)),
    )
    outer = LayoutNode.scroll(outer_content, width=100, height=100)
    engine = LayoutEngine()
    engine.layout(outer, Rect(0, 0, 100, 100))
    dispatcher = InputDispatcher(outer)
    wheel = InputEvent(
        EventType.POINTER_WHEEL,
        pointer=PointerEvent(10, 10, wheel_y=-1),
    )

    # The inner viewport consumes the initial wheel movement.
    dispatcher.dispatch(wheel)
    assert inner.scroll_y == 40
    assert outer.scroll_y == 0

    # Once the inner viewport reaches its end, the same delta reaches its parent.
    inner.scroll_y = inner.max_scroll_y
    engine.layout(outer, Rect(0, 0, 100, 100))
    result = dispatcher.dispatch(wheel)
    assert result.handled
    assert inner.scroll_y == inner.max_scroll_y
    assert outer.scroll_y == 40


def test_nested_scroll_painter_nests_viewport_clips():
    inner_content = LayoutNode("box", height=200, intrinsic_size=Size(100, 200), background="#ff0000")
    inner = LayoutNode.scroll(inner_content, width=100, height=60)
    outer_content = LayoutNode.column(inner, LayoutNode("box", height=100, intrinsic_size=Size(100, 100)))
    outer = LayoutNode.scroll(outer_content, width=100, height=100)
    LayoutEngine().layout(outer, Rect(0, 0, 100, 100))
    renderer = FakeRenderer()

    LayoutTreePainter(renderer).paint(outer)

    clips = [op[1] for op in renderer.ops if op[0] == "clip"]
    assert clips[:2] == [(0, 0, 100, 100), (0, 0, 100, 60)]
    assert renderer.ops.count(("save",)) == renderer.ops.count(("restore",))


def test_nested_touch_drag_hands_remaining_delta_to_parent():
    inner_content = LayoutNode("box", height=200, intrinsic_size=Size(100, 200))
    inner = LayoutNode.scroll(inner_content, width=100, height=60)
    outer_content = LayoutNode.column(
        inner,
        LayoutNode("box", height=100, intrinsic_size=Size(100, 100)),
    )
    outer = LayoutNode.scroll(outer_content, width=100, height=100)
    LayoutEngine().layout(outer, Rect(0, 0, 100, 100))
    dispatcher = InputDispatcher(outer)

    dispatcher.dispatch(InputEvent(
        EventType.POINTER_DOWN,
        pointer=PointerEvent(10, 10, source="touch", pointer_id=7),
    ))
    dispatcher.dispatch(InputEvent(
        EventType.POINTER_MOTION,
        pointer=PointerEvent(10, -240, source="touch", pointer_id=7),
    ))

    assert inner.scroll_y == inner.max_scroll_y
    assert outer.scroll_y == outer.max_scroll_y
    assert inner.scroll_y + outer.scroll_y == 200


def test_nested_scroll_offsets_clamp_after_repeated_viewport_resizes():
    inner_content = LayoutNode("box", height=200, intrinsic_size=Size(100, 200))
    inner = LayoutNode.scroll(inner_content, width=100, height=60)
    outer_content = LayoutNode.column(
        inner,
        LayoutNode("box", height=300, intrinsic_size=Size(100, 300)),
    )
    outer = LayoutNode.scroll(outer_content, width=120, height=100)
    engine = LayoutEngine()

    engine.layout(outer, Rect(0, 0, 120, 100))
    assert inner.max_scroll_y == 140
    assert outer.max_scroll_y == 260
    inner.scroll_y = 140
    outer.scroll_y = 250

    # Growing the outer viewport reduces its range and must clamp its offset.
    engine.layout(outer, Rect(0, 0, 120, 200))
    assert inner.scroll_y == 140
    assert outer.max_scroll_y == 160
    assert outer.scroll_y == 160

    # A larger viewport removes the outer scroll range without changing the
    # independent inner viewport's own content/viewport relationship.
    engine.layout(outer, Rect(0, 0, 120, 400))
    assert outer.max_scroll_y == 0
    assert outer.scroll_y == 0
    assert inner.max_scroll_y == 140
    assert inner.scroll_y == 140

    # Shrinking again restores a valid outer range and clamps both offsets.
    engine.layout(outer, Rect(0, 0, 120, 80))
    assert outer.max_scroll_y == 280
    assert outer.scroll_y == 0
    assert inner.scroll_y == 140


def test_nested_scroll_hit_testing_tracks_resized_viewport_bounds():
    inner_content = LayoutNode("box", height=200, intrinsic_size=Size(100, 200))
    inner = LayoutNode.scroll(inner_content, width=100, height=60)
    outer_content = LayoutNode.column(
        inner,
        LayoutNode("box", height=100, intrinsic_size=Size(100, 100)),
    )
    outer = LayoutNode.scroll(outer_content, width=100, height=100)
    engine = LayoutEngine()

    engine.layout(outer, Rect(0, 0, 100, 100))
    assert hit_test(outer, 10, 50) is inner_content
    assert hit_test(outer, 10, 150) is None

    engine.layout(outer, Rect(0, 0, 100, 40))
    assert hit_test(outer, 10, 30) is inner_content
    assert hit_test(outer, 10, 50) is None

    engine.layout(outer, Rect(0, 0, 100, 160))
    assert hit_test(outer, 10, 150) is not None
