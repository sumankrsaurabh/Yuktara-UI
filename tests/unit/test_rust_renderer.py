from yuktara.theme import sp
from yuktara.theme import dp
from pathlib import Path
from types import SimpleNamespace

import pytest

from layout import LayoutNode, Rect
from rendering import LayoutTreePainter, RendererCapabilities, inspect_backend_capabilities
from rendering.renderer import RenderSize
from backends.rust_renderer import RustSkiaRenderer
from core.typography import FontConfig

try:
    from layout._layout_accel import NativeSkiaSurface
except ModuleNotFoundError as exc:
    if exc.name != "layout._layout_accel":
        raise
    NativeSkiaSurface = None


@pytest.mark.skipif(
    NativeSkiaSurface is None,
    reason="optional Rust layout/render extension is not installed",
)
def test_rust_skia_surface_renders_rgba_and_png():
    surface = NativeSkiaSurface(8, 8, 1.0, 0.0, 0.0)
    surface.clear(0xFF000000)
    surface.draw_rect(1, 1, 3, 3, 0xFFFF0000, 0.0, (0.0, 0.0, 0.0, 0.0))

    pixels = surface.rgba_pixels()

    assert pixels[(2 * 8 + 2) * 4 : (2 * 8 + 2) * 4 + 4] == bytes(
        (255, 0, 0, 255)
    )
    assert pixels[:4] == bytes((0, 0, 0, 255))
    assert surface.png_bytes().startswith(b"\x89PNG\r\n\x1a\n")


@pytest.mark.skipif(
    NativeSkiaSurface is None,
    reason="optional Rust layout/render extension is not installed",
)
def test_rust_skia_surface_draws_positioned_text_clusters():
    font_path = Path(__file__).resolve().parents[2] / "src" / "assets" / "fonts" / "SourceSans3-Regular.ttf"
    surface = NativeSkiaSurface(64, 32, 1.0, 0.0, 0.0)
    surface.clear(0xFFFFFFFF)
    surface.draw_text_clusters(
        (("Y", 0.0), ("u", 8.0), ("k", 16.0)),
        2.0,
        24.0,
        0xFF000000,
        16.0,
        font_path.read_bytes(),
        "Source Sans 3",
        0,
        False,
    )

    assert any(
        surface.rgba_pixels()[index : index + 4] != bytes((255, 255, 255, 255))
        for index in range(0, 64 * 32 * 4, 4)
    )


@pytest.mark.skipif(
    NativeSkiaSurface is None,
    reason="optional Rust layout/render extension is not installed",
)
def test_rust_paint_simple_tree_renders_borders_and_shadows():
    from layout import LayoutEngine

    renderer = RustSkiaRenderer(RenderSize(40, 40))
    root = LayoutNode.box(
        width=20,
        height=20,
        background=0xFFFFFFFF,
        border_color=0xFFFF0000,
        border_width=2.0,
        shadow_elevation=3,
        radius=4.0,
    )
    LayoutEngine().layout(root, Rect(10, 10, 20, 20))
    assert renderer.paint_simple_tree(
        root, clear_color=0xFFFFFFFF, default_text_color=0xFF000000
    )
    pixels = renderer._surface.rgba_pixels()
    # Border pixel on the top edge (x=20, y=10) should be red-tinted
    border_px = pixels[(10 * 40 + 20) * 4 : (10 * 40 + 20) * 4 + 4]
    assert border_px[0] > border_px[1] and border_px[0] > border_px[2]
    # Shadow pixel just below the card (x=20, y=31) should be darker than white clear color
    shadow_px = pixels[(31 * 40 + 20) * 4 : (31 * 40 + 20) * 4 + 4]
    assert shadow_px[0] < 255


@pytest.mark.skipif(
    NativeSkiaSurface is None,
    reason="optional Rust layout/render extension is not installed",
)
def test_rust_paint_simple_tree_handles_opacity_and_clip_children():
    from layout import LayoutEngine

    renderer = RustSkiaRenderer(RenderSize(40, 40))
    child = LayoutNode.box(
        width=30,
        height=30,
        background=0xFFFF0000,
        position="absolute",
        left=0,
        top=0,
    )
    root = LayoutNode.box(
        child,
        width=16,
        height=16,
        background=0xFFFFFFFF,
        radius=0.0,
        clip_children=True,
        opacity=0.5,
    )
    LayoutEngine().layout(root, Rect(4, 4, 16, 16))
    assert renderer.paint_simple_tree(
        root, clear_color=0xFFFFFFFF, default_text_color=0xFF000000
    )
    pixels = renderer._surface.rgba_pixels()
    # Inside clip region (8, 8): blended red at 0.5 opacity over white -> G/B < 200
    inside = pixels[(8 * 40 + 8) * 4 : (8 * 40 + 8) * 4 + 4]
    assert inside[0] > inside[1] and inside[1] < 200
    # Outside clip region (25, 25): remains pure white
    outside = pixels[(25 * 40 + 25) * 4 : (25 * 40 + 25) * 4 + 4]
    assert outside == bytes((255, 255, 255, 255))

    # Zero-opacity subtree succeeds and paints nothing
    hidden = LayoutNode.box(width=20, height=20, background=0xFF0000FF, opacity=0.0)
    LayoutEngine().layout(hidden, Rect(0, 0, 20, 20))
    assert renderer.paint_simple_tree(
        hidden, clear_color=0xFFFFFFFF, default_text_color=0xFF000000
    )
    assert renderer._surface.rgba_pixels()[:4] == bytes((255, 255, 255, 255))


@pytest.mark.skipif(
    NativeSkiaSurface is None,
    reason="optional Rust layout/render extension is not installed",
)
def test_rust_skia_surface_applies_scale_and_clipping():
    surface = NativeSkiaSurface(8, 8, 2.0, 0.0, 0.0)
    surface.clear(0xFF000000)
    surface.save()
    surface.clip_rect(0.0, 0.0, 2.0, 2.0)
    surface.draw_rect(0.0, 0.0, 4.0, 4.0, 0xFF00FF00, 0.0, (0.0, 0.0, 0.0, 0.0))
    surface.restore()

    pixels = surface.rgba_pixels()

    assert pixels[(1 * 8 + 1) * 4 : (1 * 8 + 1) * 4 + 4] == bytes(
        (0, 255, 0, 255)
    )
    assert pixels[(6 * 8 + 6) * 4 : (6 * 8 + 6) * 4 + 4] == bytes(
        (0, 0, 0, 255)
    )


@pytest.mark.skipif(
    NativeSkiaSurface is None,
    reason="optional Rust layout/render extension is not installed",
)
def test_rust_renderer_supports_images_svg_gradients_layers_and_arcs():
    renderer = RustSkiaRenderer(RenderSize(16, 16))
    source = NativeSkiaSurface(2, 2, 1.0, 0.0, 0.0)
    source.clear(0xFFFF0000)
    renderer.clear(0xFF000000)

    renderer.draw_linear_gradient_rect(
        0, 0, 8, 8, (0xFFFF0000, 0xFF0000FF)
    )
    renderer.draw_svg(
        '<svg viewBox="0 0 2 2"><rect width="2" height="2" fill="currentColor"/>'
        "</svg>",
        0,
        8,
        8,
        8,
        color=0xFF00FF00,
    )
    renderer.draw_image(source.png_bytes(), 8, 0, 8, 8, fit="fill")
    with pytest.raises(ValueError, match="external SVG resources"):
        renderer.draw_svg(
            '<svg><image href="https://example.invalid/image.png"/></svg>',
            0,
            0,
            8,
            8,
            color=0xFFFFFFFF,
        )
    renderer.save_layer(0.5)
    renderer.draw_arc(12, 12, 3, 0, 270, 0xFFFFFFFF, stroke_width=1)
    renderer.restore()

    frame = renderer.pixel_frame()
    arc_region = [
        frame.pixels[(y * 16 + x) * 4 : (y * 16 + x) * 4 + 4]
        for y in range(9, 15)
        for x in range(9, 15)
    ]
    assert any(pixel != bytes((0, 0, 0, 255)) for pixel in arc_region)
    assert any(frame.pixels[(y * 16 + x) * 4 + 1] for y in range(8, 16) for x in range(8))
    image_pixel = frame.pixels[(4 * 16 + 12) * 4 : (4 * 16 + 12) * 4 + 4]
    assert image_pixel == bytes((255, 0, 0, 255))
    left_gradient = frame.pixels[(4 * 16 + 1) * 4 : (4 * 16 + 1) * 4 + 4]
    right_gradient = frame.pixels[(4 * 16 + 7) * 4 : (4 * 16 + 7) * 4 + 4]
    assert left_gradient[0] > left_gradient[2]
    assert right_gradient[2] > right_gradient[0]


@pytest.mark.skipif(
    NativeSkiaSurface is None,
    reason="optional Rust layout/render extension is not installed",
)
def test_rust_renderer_draws_serialized_shaped_glyph_runs():
    import skia

    font_path = (
        Path(__file__).resolve().parents[2]
        / "src"
        / "assets"
        / "fonts"
        / "SourceSans3-Regular.ttf"
    )
    typeface = skia.Typeface.MakeFromFile(str(font_path))
    glyph_id = skia.Font(typeface, 16).textToGlyphs("A")[0]
    renderer = RustSkiaRenderer(RenderSize(24, 24))
    renderer.clear(0xFF000000)

    renderer.draw_glyph_run(
        [glyph_id],
        [(0.0, 0.0)],
        4.0,
        18.0,
        color=0xFFFFFFFF,
        typeface=typeface,
        size=16.0,
    )

    assert any(renderer.pixel_frame().pixels[index] for index in range(0, 24 * 24 * 4, 4))


@pytest.mark.skipif(
    NativeSkiaSurface is None,
    reason="optional Rust layout/render extension is not installed",
)
def test_rust_renderer_resolves_styled_text_and_backdrop_effects():
    renderer = RustSkiaRenderer(RenderSize(32, 24))
    renderer.clear(0xFF202020)

    renderer.draw_text(
        "Styled text",
        2.0,
        14.0,
        color=0xFFFFFFFF,
        font=FontConfig(size=sp(12), weight="bold", italic=True),
    )
    renderer.draw_shadow_rect(
        4.0, 4.0, 12.0, 10.0, level=3, radius=2.0, shadow_color=0x80000000
    )
    renderer.draw_backdrop_blur(
        4.0, 4.0, 12.0, 10.0, sigma=1.5, radius=2.0, refraction=True
    )
    renderer.draw_liquid_glass_overlay(4.0, 4.0, 12.0, 10.0, radius=2.0)

    assert any(renderer.pixel_frame().pixels)


@pytest.mark.skipif(
    NativeSkiaSurface is None,
    reason="optional Rust layout/render extension is not installed",
)
def test_rust_skia_renderer_produces_sdl_pixel_frame_and_resizes():
    renderer = RustSkiaRenderer(RenderSize(8, 8))
    renderer.clear(0xFF000000)
    root = LayoutNode(background=0xFF0000FF)
    root.bounds = Rect(1, 1, 3, 3)
    LayoutTreePainter(renderer).paint(root)

    frame = renderer.pixel_frame()
    surface = renderer._surface
    renderer.resize(RenderSize(4, 6))

    assert (frame.width, frame.height, frame.row_bytes) == (8, 8, 32)
    assert renderer._surface is surface
    assert inspect_backend_capabilities(renderer)[0] == renderer.capabilities
    assert isinstance(renderer.capabilities, RendererCapabilities)
    assert frame.pixels[(2 * 8 + 2) * 4 : (2 * 8 + 2) * 4 + 4] == bytes(
        (0, 0, 255, 255)
    )
    assert (renderer.pixel_frame().width, renderer.pixel_frame().height) == (4, 6)


@pytest.mark.skipif(
    NativeSkiaSurface is None
    or not callable(getattr(NativeSkiaSurface, "paint_simple_tree", None)),
    reason="native simple-tree painter is unavailable",
)
def test_tree_painter_routes_simple_background_trees_to_rust():
    renderer = RustSkiaRenderer(RenderSize(8, 8))
    root = LayoutNode(background=0xFFFF0000, radius=0)
    root.bounds = Rect(1, 1, 3, 3)
    renderer.draw_rect = lambda *_args, **_kwargs: pytest.fail(
        "simple tree unexpectedly used the Python painter"
    )

    LayoutTreePainter(renderer).paint(root, clear_color=0xFF000000)

    pixels = renderer.pixel_frame().pixels
    assert pixels[(2 * 8 + 2) * 4 : (2 * 8 + 2) * 4 + 4] == bytes(
        (255, 0, 0, 255)
    )


@pytest.mark.skipif(
    NativeSkiaSurface is None
    or not callable(getattr(NativeSkiaSurface, "paint_simple_tree", None)),
    reason="native simple-tree painter is unavailable",
)
def test_tree_painter_falls_back_to_python_for_text():
    renderer = RustSkiaRenderer(RenderSize(64, 32))
    root = LayoutNode("text", text="Python fallback")
    root.bounds = Rect(0, 0, 64, 32)
    root.content_bounds = root.bounds

    LayoutTreePainter(renderer).paint(root, clear_color=0xFFFFFFFF)

    assert any(
        renderer.pixel_frame().pixels[index : index + 4] != bytes((255, 255, 255, 255))
        for index in range(0, 64 * 32 * 4, 4)
    )


@pytest.mark.skipif(
    NativeSkiaSurface is None
    or not callable(getattr(NativeSkiaSurface, "paint_simple_tree", None)),
    reason="native simple-tree painter is unavailable",
)
def test_tree_painter_renders_plain_shaped_text_in_rust():
    import skia

    font_path = (
        Path(__file__).resolve().parents[2]
        / "src"
        / "assets"
        / "fonts"
        / "SourceSans3-Regular.ttf"
    )
    typeface = skia.Typeface.MakeFromFile(str(font_path))
    glyph_id = skia.Font(typeface, 16).textToGlyphs("A")[0]
    glyph_run = SimpleNamespace(
        glyph_ids=(glyph_id,),
        positions=((0.0, 0.0),),
        typeface=typeface,
        font_size=16.0,
    )
    line = SimpleNamespace(
        text="A",
        glyph_runs=(glyph_run,),
        paint_runs=(),
        width=12.0,
        x_offset=0.0,
        alignment="inherit",
        baseline=18.0,
    )
    node = LayoutNode("text", text="A", text_color=0xFFFFFFFF)
    node.bounds = Rect(0, 0, 24, 24)
    node.content_bounds = node.bounds
    node.text_layout = SimpleNamespace(lines=(line,), paragraphs=(), height=20.0)
    renderer = RustSkiaRenderer(RenderSize(24, 24))
    renderer.draw_glyph_run = lambda *_args, **_kwargs: pytest.fail(
        "shaped text unexpectedly used the Python painter"
    )

    LayoutTreePainter(renderer).paint(node, clear_color=0xFF000000)

    pixels = renderer.pixel_frame().pixels
    assert any(
        pixels[index : index + 4] != bytes((0, 0, 0, 255))
        for index in range(0, len(pixels), 4)
    )


def test_rust_renderer_supports_older_native_surface_resize(monkeypatch, caplog):
    import logging
    import backends.rust_renderer as rust_renderer

    created = []

    class LegacySurface:
        def __init__(self, width, height, scale, offset_x, offset_y):
            created.append((width, height, scale, offset_x, offset_y))

    monkeypatch.setattr(rust_renderer, "NativeSkiaSurface", LegacySurface)
    with caplog.at_level(logging.WARNING, logger=rust_renderer.__name__):
        renderer = RustSkiaRenderer(RenderSize(8, 8))
        original_surface = renderer._surface
        renderer.resize(RenderSize(4, 6))

    assert renderer._surface is not original_surface
    assert created[0][:2] == (8, 8)
    assert created[1][:2] == (4, 6)
    assert "rebuild it to retain renderer caches" in caplog.text


def test_rust_skia_opengl_renderer_targets_window_and_flushes(monkeypatch):
    import backends.rust_renderer as rust_renderer

    calls = []

    class FakeSurface:
        @staticmethod
        def new_gpu(window, width, height, scale, offset_x, offset_y):
            calls.append((window, width, height, scale, offset_x, offset_y))
            return FakeSurface()

        def clear(self, color):
            pass

        def flush_gpu(self):
            calls.append("flush")

        def resize_gpu(self, width, height, scale, offset_x, offset_y):
            calls.append(("resize", width, height, scale, offset_x, offset_y))

        def release_gpu(self):
            calls.append("release")

    class FakeWindow:
        gpu_backend = "opengl"
        hardware_accelerated = True

        def get_sizes(self):
            return (10, 12), (20, 24)

    monkeypatch.setattr(rust_renderer, "NativeSkiaSurface", FakeSurface)
    window = FakeWindow()
    renderer = rust_renderer.RustSkiaRenderer(RenderSize(10, 12, 2.0), window)

    renderer.enable_gpu(window)
    with pytest.raises(RuntimeError, match="not initialized"):
        renderer.enable_gpu(FakeWindow())
    renderer.resize(RenderSize(8, 6, 2.0))
    renderer.clear()
    renderer.flush_gpu()
    with pytest.raises(RuntimeError, match="presents directly"):
        renderer.pixel_frame()
    renderer.release_gpu()

    assert calls[0] == (window, 20, 24, 2.0, 0.0, 0.0)
    assert calls[1] == ("resize", 20, 24, 2.0, 0.0, 0.0)
    assert calls[2] == "flush"
    assert calls[3] == "release"
    assert renderer.capabilities.name == "rust-skia-cpu"
    assert not renderer.capabilities.hardware_accelerated


@pytest.mark.skipif(NativeSkiaSurface is None, reason="optional native renderer")
def test_polygon_clips_descendants_and_keeps_border_inside():
    from layout import LayoutEngine
    from yuktara.ui import Modifier, Shapes

    renderer = RustSkiaRenderer(RenderSize(80, 80))
    child = LayoutNode.box(width=80, height=80, background=0xFF334455, radius=0)
    node = Modifier().clip(Shapes.diamond).border(dp(4), 0xFFAA2200).apply(LayoutNode.box(child))
    LayoutEngine().layout(node, Rect(0, 0, 80, 80))
    LayoutTreePainter(renderer).paint(node, clear_color=0xFFFFFFFF)
    pixels = renderer._surface.rgba_pixels()

    def pixel(x, y):
        start = (80 * y + x) * 4
        return pixels[start:start + 4]

    assert pixel(10, 10) == bytes.fromhex("ffffffff")
    assert pixel(21, 21) == bytes.fromhex("aa2200ff")
    assert pixel(40, 40) == bytes.fromhex("334455ff")
