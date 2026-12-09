import pytest

def test_superellipse_path_is_closed_and_uses_smooth_quadrant_samples():
    from yuktara_ui.native.rendering.renderer import _superellipse_path

    class FakePath:
        def __init__(self):
            self.points = []
            self.closed = False

        def moveTo(self, x, y):
            self.points.append((x, y))

        def lineTo(self, x, y):
            self.points.append((x, y))

        def close(self):
            self.closed = True

    class FakeSkia:
        Path = FakePath

    class FakeRect:
        def width(self): return 120
        def height(self): return 80
        def left(self): return 0
        def top(self): return 0
        def right(self): return 120
        def bottom(self): return 80

    path = _superellipse_path(FakeSkia, FakeRect(), 16, segments=12)
    assert path.closed
    assert len(path.points) == 1 + (4 * 12) + 3
    assert path.points[0] == pytest.approx((0, 25.6))
    assert path.points[12] == pytest.approx((25.6, 0))
    assert path.points[25] == pytest.approx((120, 25.6))
    assert all(isinstance(value, float) for point in path.points for value in point)


def test_superellipse_path_preserves_zero_radius_as_native_rectangle():
    from yuktara_ui.native.rendering.renderer import _superellipse_path

    class FakeRect:
        def width(self): return 100
        def height(self): return 60

    class FakeSkia:
        Path = object

    assert _superellipse_path(FakeSkia, FakeRect(), 0) is None



def test_layout_nodes_default_to_the_shared_superellipse_radius():
    from yuktara_ui import _generated_design_tokens as tokens
    from yuktara_ui.native.layout.node import LayoutNode

    assert LayoutNode().radius == tokens.TOKEN_SHAPE_MD
