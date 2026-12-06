import pytest

from yuktara_ui import CustomPaint, LinearGradient, Paint, Path, RadialGradient
from yuktara_ui.native.graphics import CanvasContext
from yuktara_ui.native.layout import Rect
from yuktara_ui.native.layout import Rect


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

    def draw_path(self, *args, **kwargs):
        self.calls.append(("path", args, kwargs))

    def draw_linear_gradient_rect(self, *args, **kwargs):
        self.calls.append(("linear_gradient", args, kwargs))

    def draw_gradient_path(self, *args, **kwargs):
        self.calls.append(("gradient_path", args, kwargs))

    def clip_path(self, *args):
        self.calls.append(("clip_path", args, {}))

    def draw_radial_gradient_rect(self, *args, **kwargs):
        self.calls.append(("radial_gradient", args, kwargs))

    def translate(self, *args):
        self.calls.append(("translate", args, {}))

    def scale(self, *args):
        self.calls.append(("scale", args, {}))

    def rotate(self, *args, **kwargs):
        self.calls.append(("rotate", args, kwargs))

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
    node.bounds = Rect(35, 45, 120, 80)
    node.paint_callback(renderer, node)

    assert seen == [Rect(0, 0, 120, 80)]
    assert [call[0] for call in renderer.calls] == [
        "save", "translate", "clip", "rect", "save", "clip", "restore", "restore"
    ]
    assert renderer.calls[1][1] == (35, 45)
    assert renderer.calls[2][1] == (0, 0, 120, 80)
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


def test_canvas_context_routes_paths_and_transforms_through_renderer_contract():
    renderer = FakeRenderer()
    canvas = CanvasContext(renderer, None)
    path = Path().move_to(0, 0).line_to(10, 0).line_to(10, 10).close()
    canvas.draw_path(path, Paint(color=0xFF123456))
    canvas.translate(2, 3)
    canvas.scale(2)
    canvas.rotate(45, pivot_x=5, pivot_y=5)

    assert renderer.calls[0][0] == "path"
    assert renderer.calls[0][1][0] == path.commands
    assert renderer.calls[1] == ("translate", (2.0, 3.0), {})
    assert renderer.calls[2] == ("scale", (2.0, 2.0), {})
    assert renderer.calls[3][0] == "rotate"


def test_gradient_models_validate_and_dispatch_to_renderer():
    renderer = FakeRenderer()
    canvas = CanvasContext(renderer, None)
    linear = LinearGradient((0xFF000000, 0xFFFFFFFF), vertical=True)
    radial = RadialGradient((0xFF000000, 0x00FFFFFF), 40, 30, 25)

    canvas.draw_linear_gradient_rect(0, 0, 100, 50, linear, radius=8)
    canvas.draw_radial_gradient_rect(0, 0, 100, 50, radial, radius=8)

    assert renderer.calls[0][0] == "linear_gradient"
    assert renderer.calls[0][2]["vertical"] is True
    assert renderer.calls[1][0] == "radial_gradient"
    assert renderer.calls[1][1][6] == 25

    with pytest.raises(ValueError):
        LinearGradient((0xFFFFFFFF,))
    with pytest.raises(ValueError):
        RadialGradient((0xFFFFFFFF, 0xFF000000), 0, 0, 0)


def test_saved_scope_restores_after_exception():
    renderer = FakeRenderer()
    canvas = CanvasContext(renderer, None)

    with pytest.raises(RuntimeError):
        with canvas.saved():
            canvas.translate(4, 5)
            raise RuntimeError("painter failed")

    assert [call[0] for call in renderer.calls] == ["save", "translate", "restore"]


def test_transformed_scope_applies_order_and_restores():
    renderer = FakeRenderer()
    canvas = CanvasContext(renderer, None)

    with canvas.transformed(x=8, y=9, scale=(2, 3), rotation=45, pivot_x=4, pivot_y=5):
        canvas.draw_circle(0, 0, 2, Paint())

    assert [call[0] for call in renderer.calls] == [
        "save", "translate", "rotate", "scale", "circle", "restore"
    ]
    assert renderer.calls[1][1] == (8.0, 9.0)
    assert renderer.calls[3][1] == (2.0, 3.0)


def test_transformed_scope_validates_scale():
    canvas = CanvasContext(FakeRenderer(), None)
    with pytest.raises(ValueError):
        with canvas.transformed(scale=(1, 0)):
            pass


def test_clipped_rect_scope_restores_after_exception():
    renderer = FakeRenderer()
    canvas = CanvasContext(renderer, None)

    with pytest.raises(ValueError):
        with canvas.clipped_rect(0, 0, 20, 20):
            raise ValueError("stop")

    assert [call[0] for call in renderer.calls] == ["save", "clip", "restore"]


def test_linear_gradient_supports_explicit_vector_endpoints():
    gradient = LinearGradient((0xFF000000, 0xFFFFFFFF), start=(10, 20), end=(90, 60))
    renderer = FakeRenderer()
    CanvasContext(renderer, None).draw_linear_gradient_rect(0, 0, 100, 50, gradient)
    assert renderer.calls[0][2]["start"] == (10, 20)
    assert renderer.calls[0][2]["end"] == (90, 60)


def test_gradient_path_and_scoped_path_clip_dispatch():
    renderer = FakeRenderer()
    canvas = CanvasContext(renderer, None)
    path = Path().move_to(0, 0).line_to(30, 0).line_to(15, 20).close()
    canvas.draw_gradient_path(path, LinearGradient((0xFF000000, 0xFFFFFFFF)))
    with canvas.clipped_path(path):
        canvas.draw_circle(10, 10, 2, Paint())
    assert [call[0] for call in renderer.calls] == [
        "gradient_path", "save", "clip_path", "circle", "restore"
    ]


def test_linear_gradient_requires_distinct_endpoint_pair():
    with pytest.raises(ValueError):
        LinearGradient((0xFF000000, 0xFFFFFFFF), start=(1, 1), end=(1, 1))
    with pytest.raises(ValueError):
        LinearGradient((0xFF000000, 0xFFFFFFFF), start=(0, 0))



def test_custom_paint_restores_renderer_state_when_painter_raises():
    renderer = FakeRenderer()

    def fail(_canvas):
        raise RuntimeError("paint failed")

    node = CustomPaint(painter=fail, width=40, height=30).build()
    node.bounds = Rect(12, 18, 40, 30)

    with pytest.raises(RuntimeError, match="paint failed"):
        node.paint_callback(renderer, node)

    assert [call[0] for call in renderer.calls] == [
        "save", "translate", "clip", "restore"
    ]
