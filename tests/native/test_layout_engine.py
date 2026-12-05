import pytest
from yuktara_ui.native.layout import (Alignment, Constraints, Insets, LayoutEngine,
                                      LayoutNode, MainAxisAlignment, Rect, Size, hit_test)

def test_constraints_clamp_size():
    c=Constraints(10,100,20,80)
    assert c.constrain(Size(5,90))==Size(10,80)

def test_column_padding_and_spacing():
    a=LayoutNode("box",intrinsic_size=Size(40,10))
    b=LayoutNode("box",intrinsic_size=Size(30,20))
    root=LayoutNode.column(a,b,spacing=5,padding=Insets.all(10))
    engine=LayoutEngine()
    engine.layout(root,Rect(0,0,100,100))
    assert root.content_bounds==Rect(10,10,80,80)
    assert a.bounds==Rect(10,10,80,10)
    assert b.bounds==Rect(10,25,80,20)

def test_row_weighted_child_gets_remaining_width():
    fixed=LayoutNode.box(intrinsic_size=Size(30,20))
    flexible=LayoutNode.box(weight=1,intrinsic_size=Size(10,10))
    root=LayoutNode.row(fixed,flexible,spacing=10)
    LayoutEngine().layout(root,Rect(0,0,200,50))
    assert fixed.bounds.width==30
    assert flexible.bounds.width==160
    assert flexible.bounds.x==40

def test_stack_overlays_children_and_center_aligns():
    a=LayoutNode.box(intrinsic_size=Size(20,10))
    root=LayoutNode.stack(a,align=Alignment.CENTER)
    LayoutEngine().layout(root,Rect(0,0,100,80))
    assert a.bounds==Rect(40,35,20,10)

def test_main_axis_space_between():
    a=LayoutNode.box(intrinsic_size=Size(10,10))
    b=LayoutNode.box(intrinsic_size=Size(10,10))
    root=LayoutNode.row(a,b,main_align=MainAxisAlignment.SPACE_BETWEEN)
    LayoutEngine().layout(root,Rect(0,0,100,30))
    assert a.bounds.x==0
    assert b.bounds.x==90

def test_hit_test_returns_deepest_child():
    child=LayoutNode.box(intrinsic_size=Size(20,20))
    root=LayoutNode.box(child)
    LayoutEngine().layout(root,Rect(0,0,100,100))
    assert hit_test(root,10,10) is child
    assert hit_test(root,90,90) is root

def test_invalid_constraints_rejected():
    with pytest.raises(ValueError): Constraints(20,10,0,10)


def test_numeric_padding_is_normalized_to_insets():
    root = LayoutNode.column(LayoutNode.box(intrinsic_size=Size(10, 10)), padding=8)
    LayoutEngine().layout(root, Rect(0, 0, 100, 100))
    assert root.content_bounds == Rect(8, 8, 84, 84)


def test_weighted_row_children_keep_intrinsic_size_in_horizontal_scroll():
    first = LayoutNode.box(weight=1, intrinsic_size=Size(30, 12))
    second = LayoutNode.box(weight=2, intrinsic_size=Size(45, 16))
    row = LayoutNode.row(first, second, spacing=5)
    scroll = LayoutNode.scroll(
        row, width=100, height=40, scroll_axis="horizontal"
    )

    LayoutEngine().layout(scroll, Rect(0, 0, 100, 40))

    assert first.bounds.width == 30
    assert second.bounds.width == 45
    assert row.measured_size.width == 80


def test_weighted_column_children_keep_intrinsic_size_in_vertical_scroll():
    first = LayoutNode.box(weight=1, intrinsic_size=Size(12, 30))
    second = LayoutNode.box(weight=2, intrinsic_size=Size(16, 45))
    column = LayoutNode.column(first, second, spacing=5)
    scroll = LayoutNode.scroll(
        column, width=40, height=100, scroll_axis="vertical"
    )

    LayoutEngine().layout(scroll, Rect(0, 0, 40, 100))

    assert first.bounds.height == 30
    assert second.bounds.height == 45
    assert column.measured_size.height == 80


def test_weighted_child_keeps_explicit_flex_basis_in_unbounded_axis():
    child = LayoutNode.box(
        weight=1, flex_basis=25, intrinsic_size=Size(60, 10)
    )
    row = LayoutNode.row(child)
    scroll = LayoutNode.scroll(
        row, width=100, height=30, scroll_axis="horizontal"
    )

    LayoutEngine().layout(scroll, Rect(0, 0, 100, 30))

    assert child.bounds.width == 25


def test_explicit_text_line_height_controls_fallback_surface_geometry():
    node = LayoutNode(
        "text", text="Continue", intrinsic_size=Size(70, 18),
        height=32, min_height=44,
        padding=Insets.symmetric(horizontal=12, vertical=8),
        text_line_height=16, fit_background_to_content=True,
        background_min_height=32,
    )
    LayoutEngine().layout(LayoutNode.row(node), Rect(0, 0, 120, 60))
    assert node.bounds.height >= 44
    assert node.background_bounds.height == 32



def test_expanded_interactive_target_wins_over_structural_parent_hit():
    button = LayoutNode.box(intrinsic_size=Size(12, 12))
    button.accessibility_role = "button"
    button.on_click = lambda: None
    root = LayoutNode.box(button)
    LayoutEngine().layout(root, Rect(0, 0, 100, 60))

    # The point is inside the parent but just outside the button's visual bounds.
    assert not button.bounds.contains(__import__(
        "yuktara_ui.native.layout", fromlist=["Point"]
    ).Point(button.bounds.x - 8, button.bounds.y + button.bounds.height / 2))
    assert hit_test(
        root,
        button.bounds.x - 8,
        button.bounds.y + button.bounds.height / 2,
        minimum_target=44,
    ) is button


@pytest.mark.parametrize("value", [-1, float("nan"), float("inf"), True, "44"])
def test_hit_test_rejects_invalid_minimum_target(value):
    root = LayoutNode.box()
    with pytest.raises((TypeError, ValueError), match="minimum_target"):
        hit_test(root, 0, 0, minimum_target=value)
