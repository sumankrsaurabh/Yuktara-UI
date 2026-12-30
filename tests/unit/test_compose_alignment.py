import pytest

from layout import LayoutEngine, LayoutNode, Rect
from yuktara.ui import Alignment, Arrangement, Box, Column, Modifier, Row


def item():
    return LayoutNode.box(width=20, height=10)


@pytest.mark.parametrize("mode,x", [
    (Arrangement.Start, 0), (Arrangement.Center, 40), (Arrangement.End, 80),
    (Arrangement.SpaceBetween, 0), (Arrangement.SpaceAround, 20),
    (Arrangement.SpaceEvenly, 80 / 3),
])
def test_row_distribution(mode, x):
    row = Row(item(), item(), horizontalArrangement=mode,
              verticalAlignment=Alignment.Bottom)
    LayoutEngine().layout(row, Rect(0, 0, 120, 60))
    first = row.children[0].bounds
    assert first.x == pytest.approx(x)
    assert first.y == 50
    if mode == Arrangement.SpaceBetween:
        assert row.children[1].bounds.right == 120


def test_column_centered_group_and_child_override():
    last = Modifier().align(Alignment.End).apply(item())
    root = Column(item(), last, horizontalAlignment=Alignment.CenterHorizontally,
                  verticalArrangement=Arrangement.spacedBy("10dp", Arrangement.Center))
    LayoutEngine().layout(root, Rect(0, 0, 120, 90))
    assert [c.bounds for c in root.children] == [Rect(50, 30, 20, 10), Rect(100, 50, 20, 10)]


@pytest.mark.parametrize("position,x,y", [
    (Alignment.TopStart, 0, 0), (Alignment.TopCenter, 40, 0), (Alignment.TopEnd, 80, 0),
    (Alignment.CenterStart, 0, 25), (Alignment.Center, 40, 25), (Alignment.CenterEnd, 80, 25),
    (Alignment.BottomStart, 0, 50), (Alignment.BottomCenter, 40, 50), (Alignment.BottomEnd, 80, 50),
])
def test_box_positions(position, x, y):
    child = item()
    box = Box(child, contentAlignment=position)
    LayoutEngine().layout(box, Rect(0, 0, 100, 60))
    assert child.bounds == Rect(x, y, 20, 10)


def test_alignment_defaults_and_validation():
    assert Column(item()).cross_align == Alignment.Stretch
    assert Row(item(), verticalAlignment=Alignment.Top).cross_align == Alignment.Start
    assert Row(item()).spacing == 8
    assert Row(item(), horizontalArrangement=Arrangement.spacedBy("4dp")).spacing == 4
    with pytest.raises(TypeError):
        Arrangement.spacedBy(8)
    with pytest.raises(ValueError):
        Row(item(), verticalAlignment=Alignment.TopEnd)
    for factory, legacy in ((Column, "spacing"), (Column, "vertical_arrangement"),
                            (Row, "align"), (Row, "horizontal_arrangement"), (Box, "content_alignment")):
        with pytest.raises(TypeError):
            factory(item(), **{legacy: None})
    assert not hasattr(Arrangement, "spaced_by")
    assert not hasattr(Alignment, "CENTER")
