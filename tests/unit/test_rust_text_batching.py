from types import SimpleNamespace

from backends.rust_renderer import RustSkiaRenderer
from core.typography import DEFAULT_FONT_FAMILY, FontConfig
from layout import LayoutNode, Rect
from rendering import LayoutTreePainter
from text.measure import TextCluster, TextLayout, TextLine


def test_renderer_batches_positioned_clusters_per_font():
    class FakeFonts:
        def resolve_runs(self, config, text):
            return (SimpleNamespace(family=config.family, text=text),)

        def font_path_for_family(self, _family, _config):
            return None

    class FakeSurface:
        def __init__(self):
            self.calls = []

        def draw_text_clusters(self, *args):
            self.calls.append(args)

    renderer = object.__new__(RustSkiaRenderer)
    renderer._surface = FakeSurface()
    renderer._fonts = FakeFonts()
    renderer._font_data_cache = {}

    renderer.draw_text_clusters(
        (("Y", 0.0), ("u", 7.5), ("k", 15.0)),
        2.0,
        18.0,
        color=0xFF000000,
        font=FontConfig(),
    )

    assert len(renderer._surface.calls) == 1
    clusters, x, baseline, color, size, font_data, family, weight, italic = (
        renderer._surface.calls[0]
    )
    assert clusters == (("Y", 0.0), ("u", 7.5), ("k", 15.0))
    assert (x, baseline, color, size, font_data, family, weight, italic) == (
        2.0,
        18.0,
        0xFF000000,
        14.0,
        None,
        DEFAULT_FONT_FAMILY,
        0,
        False,
    )


def test_renderer_falls_back_when_native_cluster_method_is_unavailable():
    class FakeFonts:
        def resolve_runs(self, config, text):
            return (SimpleNamespace(family=config.family, text=text),)

        def font_path_for_family(self, _family, _config):
            return None

    class OlderFakeSurface:
        def __init__(self):
            self.calls = []

        def draw_text(self, *args):
            self.calls.append(args)

    renderer = object.__new__(RustSkiaRenderer)
    renderer._surface = OlderFakeSurface()
    renderer._fonts = FakeFonts()
    renderer._font_data_cache = {}

    renderer.draw_text_clusters(
        (("Y", 0.0), ("u", 7.5)),
        2.0,
        18.0,
        color=0xFF000000,
        font=FontConfig(),
    )

    assert renderer._surface.calls == [
        ("Y", 2.0, 18.0, 0xFF000000, 14.0, None, DEFAULT_FONT_FAMILY, 0, False),
        ("u", 9.5, 18.0, 0xFF000000, 14.0, None, DEFAULT_FONT_FAMILY, 0, False),
    ]


def test_tree_painter_uses_renderer_cluster_batching():
    class FakeRenderer:
        def __init__(self):
            self.calls = []

        def draw_text_clusters(self, *args, **kwargs):
            self.calls.append((args, kwargs))

    renderer = FakeRenderer()
    node = LayoutNode("text", text="Yuk")
    node.text_letter_spacing = 1.5
    node.bounds = Rect(3.0, 4.0, 40.0, 20.0)
    node.content_bounds = Rect(3.0, 4.0, 40.0, 20.0)
    node.text_layout = TextLayout(
        lines=(
            TextLine(
                text="Yuk",
                width=18.0,
                baseline=14.0,
                clusters=(
                    TextCluster(0, 1, 0.0, 5.0),
                    TextCluster(1, 2, 6.5, 5.0),
                    TextCluster(2, 3, 13.0, 5.0),
                ),
            ),
        ),
        width=18.0,
        height=18.0,
        ascent=11.0,
        descent=3.0,
        leading=0.0,
        line_height=14.0,
    )

    LayoutTreePainter(renderer).paint(node)

    assert len(renderer.calls) == 1
    (clusters, x, baseline), _options = renderer.calls[0]
    assert clusters == [("Y", 0.0), ("u", 6.5), ("k", 13.0)]
    assert (x, baseline) == (3.0, 18.0)