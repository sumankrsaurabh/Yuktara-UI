import pytest

from yuktara_ui.native.renderer import RenderSize
from yuktara_ui.native.rendering.backend import RenderBackend, RendererCapabilities


def test_render_size_calculates_scaled_pixels():
    size = RenderSize(800, 600, 1.5)
    assert size.pixel_width == 1200
    assert size.pixel_height == 900


@pytest.mark.parametrize("width,height", [(0, 10), (10, 0), (-1, 10)])
def test_render_size_rejects_invalid_dimensions(width, height):
    with pytest.raises(ValueError):
        RenderSize(width, height)


def test_render_size_supports_independent_high_dpi_scale_axes():
    size = RenderSize(800, 600, 2.0, 1.5)
    assert size.pixel_width == 1600
    assert size.pixel_height == 900


def test_render_size_rejects_non_positive_vertical_scale():
    import pytest
    with pytest.raises(ValueError):
        RenderSize(800, 600, 1.0, 0.0)


def test_render_size_uses_uniform_content_scale_for_unequal_pixel_ratios():
    size = RenderSize(800, 600, 2.0, 1.5)

    assert size.pixel_width == 1600
    assert size.pixel_height == 900
    assert size.content_scale == 1.5
    assert size.content_offset_x == pytest.approx(200)
    assert size.content_offset_y == pytest.approx(0)


def test_render_size_centers_letterbox_for_taller_backing_surface():
    size = RenderSize(800, 600, 1.5, 2.0)

    assert size.content_scale == 1.5
    assert size.content_offset_x == pytest.approx(0)
    assert size.content_offset_y == pytest.approx(150)


def test_render_size_keeps_uniform_scale_without_letterboxing():
    size = RenderSize(800, 600, 2.0, 2.0)

    assert size.content_scale == 2.0
    assert size.content_offset_x == pytest.approx(0)
    assert size.content_offset_y == pytest.approx(0)


def test_render_backend_protocol_describes_backend_neutral_painter_contract():
    class FakeBackend:
        size = RenderSize(100, 80)
        capabilities = RendererCapabilities(name="test")

        def clear(self, color=0xFFFFFFFF):
            pass

        def draw_rect(self, x, y, width, height, color, *, radius=0):
            pass

        def draw_text(self, text, x, baseline_y, *, color=0xFF172033, font=None):
            pass

        def save(self):
            return 0

        def restore(self):
            pass

        def clip_rect(self, x, y, width, height):
            pass

    backend = FakeBackend()
    assert isinstance(backend, RenderBackend)
    assert backend.capabilities.hardware_accelerated is False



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
    assert len(path.points) == 1 + (4 * 12) + 4
    assert path.points[0] == pytest.approx((104, 0))
    assert path.points[12] == pytest.approx((120, 16))
    assert path.points[24] == pytest.approx((104, 80))
    assert all(isinstance(value, float) for point in path.points for value in point)


def test_superellipse_path_preserves_zero_radius_as_native_rectangle():
    from yuktara_ui.native.rendering.renderer import _superellipse_path

    class FakeRect:
        def width(self): return 100
        def height(self): return 60

    class FakeSkia:
        Path = object

    assert _superellipse_path(FakeSkia, FakeRect(), 0) is None
