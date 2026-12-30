from yuktara.theme import dp
import pytest

from compose.modifier import Modifier
from core.theme import NativeTheme
from layout import Constraints, CustomLayout, Insets, LayoutEngine, LayoutGeometry, LayoutNode, Rect, Size
from reactivity.reconcile import reconcile
from integrations.dispatcher import InputDispatcher
from integrations.events import EventType, InputEvent, PointerEvent


def test_scrollable_modifier_keeps_content_extent_and_routes_wheel_events():
    content = LayoutNode.box(width=240, height=300)
    viewport = Modifier().scrollable("both").size(dp(100), dp(80)).apply(content)
    engine = LayoutEngine()
    bounds = Rect(0, 0, 100, 80)
    engine.layout(viewport, bounds)
    assert (viewport.max_scroll_x, viewport.max_scroll_y) == (140, 220)
    event = InputEvent(EventType.POINTER_WHEEL, pointer=PointerEvent(10, 10, wheel_x=-1, wheel_y=-2))
    assert InputDispatcher(viewport).dispatch(event).handled
    engine.layout(viewport, bounds)
    assert content.bounds == Rect(-40, -80, 240, 300)
    with pytest.raises(ValueError):
        Modifier().scrollable("diagonal")


def test_foreground_colors_nested_text_without_changing_background():
    text = LayoutNode("text", text="Label", background=0xFF112233)
    Modifier().foreground(0xFF445566).apply(LayoutNode.box(text))
    assert text.text_color == 0xFF445566
    assert text.background == 0xFF112233
    with pytest.raises(ValueError):
        Modifier().foreground(-1)


@pytest.mark.parametrize(("value", "expected"), [
    (0, 0.0),
    (0.5, 0.5),
    (1, 1.0),
    ("0%", 0.0),
    ("50%", 0.5),
    ("100%", 1.0),
])
def test_opacity_modifier_accepts_fraction_and_percentages(value, expected):
    node = Modifier().opacity(value).apply(LayoutNode.box())

    assert node.opacity == expected


def test_opacity_modifier_rejects_out_of_range_percentages():
    with pytest.raises(ValueError):
        Modifier().opacity("101%")


def test_row_layout_allocates_remaining_width_to_weighted_child():
    root = LayoutNode.row(
        LayoutNode.box(width=20, height=10),
        LayoutNode.box(height=10, weight=1),
        spacing=5,
    )

    LayoutEngine().layout(root, Rect(0, 0, 100, 30))

    assert root.children[0].bounds == Rect(0, 0, 20, 10)
    assert root.children[1].bounds == Rect(25, 0, 75, 10)
    assert root.children[0].layout.bounds == root.children[0].bounds
    assert isinstance(root.children[0].layout, LayoutGeometry)


def test_offset_modifier_moves_child_but_preserves_parent_slot():
    shifted = Modifier().offset(dp(7), dp(-3)).apply(LayoutNode.box(width=20, height=10))
    following = LayoutNode.box(width=10, height=10)
    root = LayoutNode.row(shifted, following, spacing=4)

    LayoutEngine().layout(root, Rect(0, 0, 100, 30))

    assert shifted.bounds == Rect(0, 0, 20, 10)
    assert shifted.children[0].bounds == Rect(7, -3, 20, 10)
    assert following.bounds.x == 24


def test_pointer_input_modifier_attaches_normalized_handlers():
    received = []
    node = Modifier().pointer_input(
        on_down=lambda event: received.append(event.pointer.button),
    ).apply(LayoutNode.box(width=20, height=20))
    LayoutEngine().layout(node, Rect(0, 0, 20, 20))
    dispatcher = InputDispatcher(node)

    result = dispatcher.dispatch(InputEvent(
        EventType.POINTER_DOWN,
        pointer=PointerEvent(x=5, y=5, button=1),
    ))

    assert result.handled
    assert received == [1]


def test_focusable_modifier_supports_keyboard_traversal():
    from integrations.dispatcher import SDLK_RETURN, SDLK_TAB
    from integrations.events import EventType, InputEvent, KeyEvent

    received = []
    node = Modifier().focusable(
        role="button",
        label="Custom action",
        on_key_down=lambda event: received.append(event.key.keycode) or True,
    ).apply(LayoutNode.box(width=30, height=20))
    LayoutEngine().layout(node, Rect(0, 0, 30, 20))
    dispatcher = InputDispatcher(node)

    dispatcher.dispatch(InputEvent(
        EventType.KEY_DOWN,
        key=KeyEvent(SDLK_TAB, SDLK_TAB, 0),
    ))
    result = dispatcher.dispatch(InputEvent(
        EventType.KEY_DOWN,
        key=KeyEvent(SDLK_RETURN, SDLK_RETURN, 0),
    ))

    assert result.handled
    assert node.accessibility_label == "Custom action"
    assert received == [SDLK_RETURN]


def test_public_custom_layout_measures_and_places_children():
    def measure(children, constraints, measure_child):
        sizes = [measure_child(child, constraints.loosen()) for child in children]
        return Size(sum(size.width for size in sizes), max(size.height for size in sizes))

    def place(children, bounds):
        x = bounds.x
        rectangles = []
        for child in children:
            rectangles.append(Rect(x, bounds.y, child.measured_size.width, child.measured_size.height))
            x += child.measured_size.width
        return rectangles

    root = LayoutNode("custom", [LayoutNode.box(width=12, height=7), LayoutNode.box(width=8, height=5)],
                      custom_layout=CustomLayout(measure, place))
    engine = LayoutEngine()
    engine.measure(root, Constraints())
    engine.arrange(root, Rect(4, 6, 20, 7))

    assert root.measured_size == Size(20, 7)
    assert root.children[0].bounds == Rect(4, 6, 12, 7)
    assert root.children[1].bounds == Rect(16, 6, 8, 5)


def test_custom_layout_rejects_a_missing_child_placement():
    policy = CustomLayout(lambda children, constraints, measure: Size(), lambda children, bounds: ())
    root = LayoutNode("custom", [LayoutNode.box()], custom_layout=policy)
    try:
        LayoutEngine().layout(root, Rect(0, 0, 20, 20))
    except ValueError as error:
        assert "one Rect per child" in str(error)
    else:
        raise AssertionError("missing child placements must fail")


def test_reconciliation_retains_layout_geometry_on_reused_nodes():
    old = LayoutNode.box(key="card")
    old.layout.bounds = Rect(3, 4, 50, 60)
    new = LayoutNode.box(key="card", background=0xFF112233)

    result = reconcile(old, new)

    assert result.root is old
    assert result.root.layout.bounds == Rect(3, 4, 50, 60)
    assert result.root.background == 0xFF112233


def test_runtime_sidecar_state_survives_reconciliation():
    old = LayoutNode.box(key="editor", scroll_x=7, text_cursor=3)
    old.accessibility_focused = True
    old._spinner_phase = 0.75
    old._spring_velocities = [1.5, -0.25]
    old.text_layout = object()
    new = LayoutNode.box(key="editor", background=0xFF223344)

    result = reconcile(old, new)

    assert result.root.runtime is old.runtime
    assert result.root.scroll_x == 7
    assert result.root.text_cursor == 3
    assert result.root.accessibility_focused is True
    assert result.root._spinner_phase == 0.75
    assert result.root._spring_velocities == [1.5, -0.25]
    assert result.root.text_layout is None


def test_all_runtime_interaction_fields_survive_reconciliation():
    old = LayoutNode.box(key="stateful")
    sentinels = {
        "background_animation_handle": object(),
        "border_animation_handle": object(),
        "slider_interaction_state": {"dragging": True},
    }
    old.runtime.scroll_x = 4
    old.runtime.scroll_y = 7
    old.runtime.text_scroll_x = 2
    old.runtime.text_scroll_y = 3
    old.runtime.text_cursor = 5
    old.runtime.text_selection = (1, 5)
    old.runtime.text_composition = (3, 5)
    old.runtime.accessibility_focused = True
    old.runtime.focus_visible = True
    old.runtime.spinner_phase = 0.75
    old.runtime.slider_interaction_state = sentinels["slider_interaction_state"]
    old.runtime.background_animation_handle = sentinels["background_animation_handle"]
    old.runtime.border_animation_handle = sentinels["border_animation_handle"]
    old.runtime.spring_handles = [object()]
    old.runtime.spring_velocities = [2.5]

    retained = reconcile(old, LayoutNode.box(key="stateful", background=0xFF112233)).root

    assert retained.runtime.scroll_x == 4
    assert retained.runtime.scroll_y == 7
    assert retained.runtime.text_scroll_x == 2
    assert retained.runtime.text_scroll_y == 3
    assert retained.runtime.text_cursor == 5
    assert retained.runtime.text_selection == (1, 5)
    assert retained.runtime.text_composition == (3, 5)
    assert retained.runtime.accessibility_focused is True
    assert retained.runtime.focus_visible is True
    assert retained.runtime.spinner_phase == 0.75
    assert retained.runtime.slider_interaction_state is sentinels["slider_interaction_state"]
    assert retained.runtime.background_animation_handle is sentinels["background_animation_handle"]
    assert retained.runtime.border_animation_handle is sentinels["border_animation_handle"]
    assert len(retained.runtime.spring_handles) == 1
    assert retained.runtime.spring_velocities == [2.5]


def test_modifier_chain_is_immutable_and_applies_to_a_node():
    base = Modifier()
    modified = base.width(dp(100)).padding(dp(8)).background(0xFF123456, radius=dp(12))

    result = modified.apply(LayoutNode.box(), NativeTheme.light())
    base_result = base.apply(LayoutNode.box(), NativeTheme.light())

    assert base == Modifier()
    assert base_result.width is None
    assert result.children[0].width == 100
    assert result.padding == Insets.all(8)
    assert result.background == 0xFF123456
    assert result.radius == 12
