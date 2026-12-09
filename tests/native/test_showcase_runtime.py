from yuktara_ui.native import Image, LayoutEngine, Rect
from yuktara_ui.native.rendering.tree_painter import LayoutTreePainter


def test_image_passes_its_layout_bounds_to_renderer():
    class RecordingRenderer:
        def __init__(self):
            self.calls = []

        def draw_image(self, *args, **kwargs):
            self.calls.append((args, kwargs))

    source = b"encoded-image"
    image = Image(source, width=96, height=64, fit="cover", radius=8).build()
    LayoutEngine().layout(image, Rect(10, 20, 96, 64))
    renderer = RecordingRenderer()

    LayoutTreePainter(renderer).paint(image)

    args, kwargs = renderer.calls[0]
    assert args == (source, 10, 20, 96, 64)
    assert kwargs["fit"] == "cover"
    assert kwargs["radius"] == 8