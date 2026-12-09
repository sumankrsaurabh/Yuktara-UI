import pytest

from yuktara_ui.native.layout import LayoutEngine, Rect
from yuktara_ui.native.rendering import LayoutTreePainter
from yuktara_ui.native.widgets.display import Image


class RecordingRenderer:
    def __init__(self):
        self.image_calls = []

    def draw_image(self, *args, **kwargs):
        self.image_calls.append((args, kwargs))


def test_image_uses_native_renderer_callback_and_accessibility_label():
    node = Image(
        b"encoded-image",
        width=96,
        height=64,
        fit="cover",
        alt="Mountain landscape",
        radius=8,
    ).build()
    LayoutEngine().layout(node, Rect(0, 0, 96, 64))
    renderer = RecordingRenderer()

    LayoutTreePainter(renderer).paint(node)

    args, kwargs = renderer.image_calls[0]
    assert args[0] == b"encoded-image"
    assert kwargs["fit"] == "cover"
    assert kwargs["radius"] == 8
    assert node.accessibility_role == "image"
    assert node.accessibility_label == "Mountain landscape"


def test_image_rejects_unsupported_fit_and_non_positive_dimensions():
    with pytest.raises(ValueError):
        Image(b"image", fit="stretch")
    with pytest.raises(ValueError):
        Image(b"image", width=0)