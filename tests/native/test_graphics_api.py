import pytest

from yuktara_ui import CustomPaint, Paint, Path
from yuktara_ui.native.graphics import CanvasContext


class FakeRenderer:
    def __init__(self):
        self.calls = []

    def draw_rect(self, *args, **kwargs):
        self.calls.append(("rect", args, kwargs))

    def draw_stroke_rect(self, *args, **kwargs):
        self.calls.append(("stroke_rect", args, kwargs))

    def draw_line(self, *args, **kwargs):
        self.calls.append(("line", args, kwargs))

    def draw_circle(self, *args, **kwargs):
        self.calls.append(("circle", args, kwargs))

    def draw_text(self, *args, **kwargs):
        self.calls.append(("text", args, kwargs))

    def draw_image(self, *args, **kwargs):
        self.calls.append(("image", args, kwargs))

    def save(self):
        self.calls.append(("save", (), {}))
        return 1

    def restore(self):
        self.calls.append(("restore", (), {}))

    def clip_rect(self, *args):
        self.calls.append(("clip", args, {}))


def test_path_builders_are_immutable_and_chainable():
    first = Path().move_to(0, 0)
    second = first.line_to(10, 0).quad_to(12, 5, 10, 10).close()

    assert first.commands == (("move", 0.0, 0.0),)
    assert second.commands[-1] == ("close",)
    assert len(second.commands) == 4


@pytest.mark.parametrize("args", [(float("nan"), 0), (0, float("inf"))])
def test_path_rejects_non_finite_coordinates(args):
    with pytest.raises(ValueError):
        Path().move_to(*args)


def test_paint_validates_style_and_stroke_width():
    with pytest.raises(ValueError):
        Paint(style="gradient")
    with pytest.raises(ValueError):
        Paint(style="stroke", stroke_width=0)


def test_custom_paint_builds_layout_node_and_invokes_public_context():
    renderer = FakeRenderer()
    seen = []

    def painter(canvas):
        seen.append(canvas.bounds)
        canvas.draw_rect(1, 2, 30, 40, Paint(color=0xFF123456), radius=4)
        canvas.save()
        canvas.clip_rect(0, 0, 20, 20)
        canvas.restore()

    node = CustomPaint(
        painter=painter,
        width=120,
        height=80,
        accessibility_label="Decorative preview",
    ).build()

    assert node.width == 120
    assert node.height == 80
    assert node.accessibility_label == "Decorative preview"
    node.paint_callback(renderer, node)

    assert seen == [node.bounds]
    assert [call[0] for call in renderer.calls] == ["rect", "save", "clip", "restore"]
    assert not hasattr(CanvasContext(renderer, node.bounds), "renderer")


def test_custom_paint_rejects_invalid_painter_and_dimensions():
    with pytest.raises(TypeError):
        CustomPaint(painter="not callable")
    with pytest.raises(ValueError):
        CustomPaint(painter=lambda canvas: None, width=-1)


def test_canvas_context_draws_strokes_and_lines_through_backend_contract():
    renderer = FakeRenderer()
    canvas = CanvasContext(renderer, None)
    canvas.draw_rect(0, 0, 10, 10, Paint(color=0xFF000000, style="stroke", stroke_width=2))
    canvas.draw_line(0, 0, 10, 10, Paint(style="stroke", stroke_width=3))

    assert renderer.calls[0][0] == "stroke_rect"
    assert renderer.calls[0][2]["stroke_width"] == 2
    assert renderer.calls[1][0] == "line"
    assert renderer.calls[1][2]["stroke_width"] == 3
