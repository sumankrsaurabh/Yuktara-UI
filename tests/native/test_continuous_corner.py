import pytest

from yuktara_ui.native.design_math import (
    MIN_RADIUS, SHAPE_SCALE, continuous_corner_params, shape_radius,
)
from yuktara_ui.native.rendering.continuous_corner import continuous_corner_path


class FakePath:
    def __init__(self):
        self.ops = []
        self.closed = False

    def moveTo(self, x, y): self.ops.append(("M", (x, y)))
    def lineTo(self, x, y): self.ops.append(("L", (x, y)))
    def cubicTo(self, x1, y1, x2, y2, x3, y3): self.ops.append(("C", (x1, y1), (x2, y2), (x3, y3)))
    def close(self): self.closed = True


class FakeSkia:
    Path = FakePath


class FakeRect:
    def __init__(self, w, h, x=0.0, y=0.0): self.w, self.h, self.x, self.y = w, h, x, y
    def width(self): return self.w
    def height(self): return self.h
    def left(self): return self.x
    def top(self): return self.y
    def right(self): return self.x + self.w
    def bottom(self): return self.y + self.h


def test_params_close_the_extent_budget():
    k = continuous_corner_params(12, 200, 80)
    assert k["p"] == pytest.approx(12 * 1.6)
    assert k["a"] + k["b"] + k["c"] + k["d"] + k["arc"] == pytest.approx(k["p"])


def test_path_is_closed_and_stays_inside_the_rect():
    path = continuous_corner_path(FakeSkia, FakeRect(160, 48), 14)
    assert path.closed
    for op in path.ops:
        for x, y in op[1:]:
            assert -1e-6 <= x <= 160 + 1e-6 and -1e-6 <= y <= 48 + 1e-6


def test_each_corner_ends_where_the_next_edge_begins():
    rect = FakeRect(200, 120, 10, 20)
    path = continuous_corner_path(FakeSkia, rect, 20)
    p = continuous_corner_params(20, 200, 120)["p"]
    starts = [(210 - p, 20), (210, 140 - p), (10 + p, 140), (10, 20 + p)]
    ends = [(210, 20 + p), (210 - p, 140), (10, 140 - p), (10 + p, 20)]
    cubics = [op for op in path.ops if op[0] == "C"]
    assert len(cubics) == 12
    for i in range(4):
        assert cubics[3 * i + 2][3] == pytest.approx(ends[i])
        line = [op for op in path.ops if op[0] in "ML"][i][1]
        assert line == pytest.approx(starts[i])


def test_curve_is_tangent_continuous_between_sections():
    from math import atan2, isclose
    path = continuous_corner_path(FakeSkia, FakeRect(200, 120), 20)
    c1, c2, c3 = [op for op in path.ops if op[0] == "C"][:3]
    t1 = (c1[3][0] - c1[2][0], c1[3][1] - c1[2][1])
    t2 = (c2[1][0] - c1[3][0], c2[1][1] - c1[3][1])
    assert isclose(atan2(t1[1], t1[0]), atan2(t2[1], t2[0]), abs_tol=1e-9)
    u1 = (c2[3][0] - c2[2][0], c2[3][1] - c2[2][1])
    u2 = (c3[1][0] - c2[3][0], c3[1][1] - c2[3][1])
    assert isclose(atan2(u1[1], u1[0]), atan2(u2[1], u2[0]), abs_tol=1e-9)


def test_zero_radius_is_a_plain_rectangle():
    assert continuous_corner_path(FakeSkia, FakeRect(10, 10), 0) is None


def test_m3_shape_scale_has_no_sharp_token():
    assert min(v for v in SHAPE_SCALE.values() if v is not None) >= MIN_RADIUS
    assert shape_radius("md") == 12
    assert shape_radius("full", 40) == 20
    with pytest.raises(ValueError):
        shape_radius("full")
    with pytest.raises(ValueError):
        shape_radius("none")


def test_small_and_non_square_surfaces_remain_bounded():
    for width, height in ((12, 8), (20, 20), (240, 32), (32, 240)):
        path = continuous_corner_path(FakeSkia, FakeRect(width, height), 999)
        for op in path.ops:
            for x, y in op[1:]:
                assert -1e-6 <= x <= width + 1e-6
                assert -1e-6 <= y <= height + 1e-6


def test_renderer_exposes_the_same_continuous_geometry_used_by_surface_painting():
    from yuktara_ui.native.rendering.renderer import _continuous_corner_path

    path = _continuous_corner_path(FakeSkia, FakeRect(120, 64), 16)
    assert path.closed
    assert len([op for op in path.ops if op[0] == "C"]) == 12
