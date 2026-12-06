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

        def translate(self, x, y):
            pass

        def clip_rect(self, x, y, width, height):
            pass

    backend = FakeBackend()
    assert isinstance(backend, RenderBackend)
    assert backend.capabilities.hardware_accelerated is False


def test_renderer_snaps_rect_edges_to_physical_pixel_grid():
    from yuktara_ui.native.rendering.renderer import RenderSize, SkiaRenderer

    renderer = object.__new__(SkiaRenderer)
    renderer.size = RenderSize(200, 100, scale=2.0, scale_y=1.5)
    x, y, width, height = renderer._snap_rect(0.3, 0.4, 10.3, 5.3)
    assert (x, y) == (0.5, 2 / 3)
    assert width == 10.0
    assert height == pytest.approx(16 / 3)


def test_renderer_snaps_text_baselines_per_axis():
    from yuktara_ui.native.rendering.renderer import RenderSize, SkiaRenderer

    renderer = object.__new__(SkiaRenderer)
    renderer.size = RenderSize(200, 100, scale=2.0, scale_y=1.5)
    assert renderer._snap_point(0.3, 0.4) == (0.5, 2 / 3)

