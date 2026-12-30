from yuktara.theme import dp
import pytest

from backends.fonts import FontResolver
from compose.modifier import Modifier
import layout.engine as layout_engine
from layout import (
    Alignment,
    CustomLayout,
    Insets,
    LayoutEngine,
    LayoutNode,
    MainAxisAlignment,
    Rect,
    Size,
)
import layout._rust_accel as rust_accel
import text.measure as text_measure
from text.measure import ParagraphStyle, TextMeasurer


def _simple_tree():
    return LayoutNode.column(
        LayoutNode.row(
            LayoutNode("text", intrinsic_size=Size(24, 12)),
            LayoutNode.box(width=10, height=8),
            spacing=4,
            cross_align=Alignment.CENTER,
        ),
        LayoutNode.box(width=8, height=6),
        spacing=3,
        main_align=MainAxisAlignment.SPACE_BETWEEN,
        cross_align=Alignment.CENTER,
        padding=Insets.all(2),
    )


def _geometry_snapshot(root):
    snapshot = []
    pending = [root]
    while pending:
        node = pending.pop()
        snapshot.append((
            node.measured_size,
            node.bounds,
            node.content_bounds,
            node.background_bounds,
            node.first_baseline,
            node.content_size,
            node.max_scroll_x,
            node.max_scroll_y,
            node.scroll_x,
            node.scroll_y,
        ))
        pending.extend(reversed(node.children))
    return snapshot


def _flex_lines_snapshot(node):
    return [
        (
            len(line["children"]),
            tuple(line["sizes"]),
            line["items_main"],
            line["main"],
            line["cross"],
        )
        for line in node.flex_lines
    ]


def test_layout_uses_python_when_native_extension_is_unavailable(monkeypatch):
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    root = _simple_tree()
    engine = LayoutEngine()

    result = engine.layout(root, Rect(0, 0, 100, 40))

    assert result.bounds == root.bounds == Rect(0, 0, 100, 40)
    assert engine.measure_calls == 5
    assert engine.arrange_calls == 5


def test_layout_preserves_custom_engine_measure_overrides():
    class CustomEngine(LayoutEngine):
        def __init__(self):
            super().__init__()
            self.custom_measure_calls = 0

        def measure(self, node, constraints=None):
            self.custom_measure_calls += 1
            return super().measure(node, constraints)

    engine = CustomEngine()
    engine.layout(_simple_tree(), Rect(0, 0, 100, 40))

    assert engine.custom_measure_calls > 0


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_layout_matches_python_for_simple_tree(monkeypatch):
    native_root = _simple_tree()
    python_root = _simple_tree()
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()
    bounds = Rect(0, 0, 100, 40)

    native_engine.layout(native_root, bounds)
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)

    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)
    assert native_engine.measure_calls == python_engine.measure_calls
    assert native_engine.arrange_calls == python_engine.arrange_calls
    assert native_root.children[0].flex_lines == python_root.children[0].flex_lines


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_box_uses_first_flow_child_and_multiple_absolute_children(monkeypatch):
    def tree():
        return LayoutNode(
            "box",
            [
                LayoutNode.box(
                    width=8, height=6, position="absolute", left=2, top=3
                ),
                LayoutNode.box(width=20, height=12),
                LayoutNode.box(width=400, height=300),
                LayoutNode.box(
                    width=5, height=7, position="absolute", right=4, bottom=2
                ),
            ],
            width=80,
            height=50,
            align=Alignment.CENTER,
            padding=Insets.all(3),
        )

    native_root = tree()
    python_root = tree()
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()
    bounds = Rect(0, 0, 100, 70)

    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"] is not None
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)

    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)
    assert native_root.children[2].measured_size == Size()


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_offset_modifier_matches_python(monkeypatch):
    def tree():
        shifted = Modifier().offset(dp(7), dp(-3)).apply(LayoutNode.box(width=20, height=10))
        following = LayoutNode.box(width=10, height=10)
        return LayoutNode.row(shifted, following, spacing=4)

    native_root = tree()
    python_root = tree()
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()
    bounds = Rect(0, 0, 100, 30)

    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"] is not None
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)

    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)
    assert native_root.children[0].children[0].bounds == Rect(7, -3, 20, 10)
    assert native_root.children[1].bounds == Rect(24, 0, 10, 10)

    monkeypatch.undo()
    native_root.children[0].custom_layout.x = 9
    python_root.children[0].custom_layout.x = 9
    native_engine.layout(native_root, bounds)
    python_engine.layout(python_root, bounds)

    assert native_engine.__dict__["_rust_layout_cache"] is None
    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)
    assert native_root.children[0].children[0].bounds == Rect(9, -3, 20, 10)


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_zoom_transform_matches_python_and_tracks_pan(monkeypatch):
    def tree():
        preview = [0.0, 0.0]

        def measure(children, constraints, measure_child):
            return measure_child(children[0], constraints.loosen())

        def place(children, bounds):
            extra_x = bounds.width
            extra_y = bounds.height
            x = bounds.x - min(extra_x, max(0.0, extra_x / 2 - preview[0]))
            y = bounds.y - min(extra_y, max(0.0, extra_y / 2 - preview[1]))
            return (Rect(x, y, bounds.width * 2, bounds.height * 2),)

        node = LayoutNode(
            "custom",
            [LayoutNode.box(width=100, height=80)],
            custom_layout=CustomLayout(measure, place),
            clip_children=True,
        )
        node._native_zoom = (2.0, 0.0, 0.0)

        def pan(_phase, dx, dy):
            preview[0] = max(-30.0, min(30.0, preview[0] + dx))
            preview[1] = max(-20.0, min(20.0, preview[1] + dy))
            node._native_zoom = (2.0, preview[0], preview[1])

        node.on_drag = pan
        return node

    native_root = tree()
    python_root = tree()
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()
    bounds = Rect(0, 0, 60, 40)

    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"] is not None
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)
    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)

    native_root.on_drag("move", 10, 5)
    python_root.on_drag("move", 10, 5)
    native_engine.layout(native_root, bounds)
    python_engine.layout(python_root, bounds)

    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)
    assert native_root.children[0].bounds == Rect(-20, -15, 120, 80)


@pytest.mark.parametrize("kind", ["row", "column"])
@pytest.mark.parametrize(
    "main_align",
    [
        MainAxisAlignment.START,
        MainAxisAlignment.CENTER,
        MainAxisAlignment.END,
        MainAxisAlignment.SPACE_BETWEEN,
        MainAxisAlignment.SPACE_AROUND,
        MainAxisAlignment.SPACE_EVENLY,
    ],
)
@pytest.mark.parametrize(
    "cross_align",
    [Alignment.START, Alignment.CENTER, Alignment.END, Alignment.STRETCH],
)
@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_linear_alignments_match_python(kind, main_align, cross_align, monkeypatch):
    def tree():
        return getattr(LayoutNode, kind)(
            LayoutNode.box(width=12, height=8),
            LayoutNode.box(width=7, height=11),
            spacing=3,
            main_align=main_align,
            cross_align=cross_align,
            padding=Insets(1, 2, 3, 4),
        )

    native_root = tree()
    python_root = tree()
    bounds = Rect(5, 6, 100, 60)
    LayoutEngine().layout(native_root, bounds)
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    LayoutEngine().layout(python_root, bounds)

    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_text_clip_keeps_layout_parity(monkeypatch):
    def tree():
        return LayoutNode(
            "text",
            intrinsic_size=Size(42, 14),
            text_clip=True,
            text_letter_spacing=2,
            text_layout_provider=lambda *_args, **_kwargs: pytest.fail(
                "provider is unused without a text measurer"
            ),
            on_text_layout=lambda *_args: None,
        )

    native_root = tree()
    python_root = tree()
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()
    bounds = Rect(0, 0, 80, 30)

    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"] is not None
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)

    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_non_text_tree_runs_with_custom_text_measurer_installed():
    root = LayoutNode.row(
        LayoutNode.box(width=20, height=10),
        LayoutNode.box(width=15, height=12),
        spacing=4,
    )
    engine = LayoutEngine(text_measurer=object())

    engine.layout(root, Rect(0, 0, 100, 30))

    assert engine.__dict__["_rust_layout_cache"] is not None
    assert root.children[0].bounds == Rect(0, 0, 20, 10)
    assert root.children[1].bounds == Rect(24, 0, 15, 12)


@pytest.mark.skipif(
    rust_accel._native_lazy_range is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_lazy_scroll_window_matches_python(monkeypatch):
    native_range = rust_accel.lazy_visible_range
    native_calls = []

    def tree():
        built = []

        def build(index):
            built.append(index)
            return LayoutNode.box(width=20, height=10)

        node = LayoutNode(
            "scroll",
            width=20,
            height=25,
            scroll_axis="vertical",
        )
        node._lazy_collection = (100, build, 10.0, 2.0, "vertical", 1)
        node.scroll_y = 50
        return node, built

    def record_native_range(*args):
        native_calls.append(args)
        return native_range(*args)

    native_root, native_built = tree()
    monkeypatch.setattr(layout_engine, "_lazy_visible_range_rust", record_native_range)
    LayoutEngine().layout(native_root, Rect(0, 0, 20, 25))
    native_snapshot = (
        native_root._lazy_start_index,
        native_built,
        native_root.scroll_y,
        native_root.max_scroll_y,
        [child.bounds for child in native_root.children],
    )

    python_root, python_built = tree()
    monkeypatch.setattr(layout_engine, "_lazy_visible_range_rust", lambda *_args: None)
    LayoutEngine().layout(python_root, Rect(0, 0, 20, 25))
    python_snapshot = (
        python_root._lazy_start_index,
        python_built,
        python_root.scroll_y,
        python_root.max_scroll_y,
        [child.bounds for child in python_root.children],
    )

    assert native_calls
    assert native_snapshot == python_snapshot
    assert native_root._lazy_start_index == 3
    assert native_built == [3, 4, 5, 6, 7]


@pytest.mark.skipif(
    rust_accel._native_lazy_boxes_type is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_lazy_boxes_builds_and_measures_visible_items_in_rust():
    colors = [0xFF000000 | index for index in range(100)]
    source = rust_accel.create_native_lazy_boxes(colors)
    root = LayoutNode(
        "scroll",
        width=20,
        height=25,
        scroll_axis="vertical",
    )
    root._lazy_collection = (len(colors), None, 10.0, 2.0, "vertical", 1)
    root._native_lazy_boxes = source
    root.scroll_y = 50
    engine = LayoutEngine()

    engine.layout(root, Rect(0, 0, 20, 25))

    assert engine.measure_calls == 1
    assert root._lazy_start_index == 3
    assert [child.background for child in root.children] == colors[3:8]
    assert [child.measured_size for child in root.children] == [Size(20, 10)] * 5
    assert [child.bounds.y for child in root.children] == [-14, -2, 10, 22, 34]


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None
    or text_measure._get_native_text_wrap() is None,
    reason="optional Rust layout extension is not installed",
)
@pytest.mark.parametrize(
    ("text", "max_width", "paragraph_styles"),
    [
        ("alpha beta gamma", 7.0, ()),
        ("alpha   beta", 6.0, ()),
        ("one-two-three", 5.0, ()),
        ("a\u00a0b cdef", 3.0, ()),
        ("first line\nsecond line", 8.0, (ParagraphStyle(first_line_indent=2),)),
        ("alpha beta gamma", 0.0, ()),
    ],
)
def test_native_text_wrapping_matches_python(
    text, max_width, paragraph_styles, monkeypatch
):
    def measurer():
        resolver = FontResolver()
        resolver.glyph_widths = lambda _config, value: [1.0] * len(value)
        resolver.measure_text = lambda _config, value: float(len(value))
        value = TextMeasurer(font_resolver=resolver)
        value._font = lambda _config: object()
        value._font_metrics = lambda _font: (8.0, 2.0, 0.0)
        return value

    native_layout = measurer().measure(
        text, max_width=max_width, paragraph_styles=paragraph_styles
    )

    monkeypatch.setattr(text_measure, "_native_text_wrap", None)
    monkeypatch.setattr(text_measure, "_native_text_wrap_loaded", True)
    python_layout = measurer().measure(
        text, max_width=max_width, paragraph_styles=paragraph_styles
    )

    assert native_layout == python_layout


@pytest.mark.parametrize(
    "align",
    [Alignment.START, Alignment.CENTER, Alignment.END, Alignment.STRETCH],
)
@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_stack_matches_python(align, monkeypatch):
    def tree():
        return LayoutNode.stack(
            LayoutNode.box(width=12, height=8),
            LayoutNode.box(width=7, height=11),
            LayoutNode("text", intrinsic_size=Size(9, 6)),
            align=align,
            padding=Insets(1, 2, 3, 4),
            intrinsic_size=Size(20, 15),
        )

    native_root = tree()
    python_root = tree()
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()
    bounds = Rect(5, 6, 100, 60)

    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"] is not None
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)

    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)


@pytest.mark.parametrize("kind", ["row", "column"])
@pytest.mark.parametrize(
    "align_content",
    [Alignment.START, Alignment.CENTER, Alignment.END, Alignment.STRETCH],
)
@pytest.mark.parametrize(
    "cross_align",
    [Alignment.START, Alignment.CENTER, Alignment.END, Alignment.STRETCH],
)
@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_flex_wrap_matches_python(kind, align_content, cross_align, monkeypatch):
    native_tree_type = rust_accel._native_layout_tree

    def tree():
        if kind == "row":
            children = [
                LayoutNode.box(width=26, intrinsic_size=Size(0, height))
                for height in (10, 14, 12, 16, 8, 11)
            ]
            bounds = Rect(10, 20, 65, 58)
        else:
            children = [
                LayoutNode.box(height=28, intrinsic_size=Size(width, 0))
                for width in (10, 14, 12, 16, 8, 11)
            ]
            bounds = Rect(10, 20, 58, 65)
        return (
            getattr(LayoutNode, kind)(
                *children,
                spacing=2,
                flex_wrap=True,
                wrap_spacing=3,
                align_content=align_content,
                main_align=MainAxisAlignment.SPACE_BETWEEN,
                cross_align=cross_align,
                padding=Insets(1, 2, 3, 4),
            ),
            bounds,
        )

    native_root, bounds = tree()
    python_root, _ = tree()
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()

    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"] is not None
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)

    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)
    assert _flex_lines_snapshot(native_root) == _flex_lines_snapshot(python_root)

    monkeypatch.setattr(rust_accel, "_native_layout_tree", native_tree_type)
    previous_tree = native_engine.__dict__["_rust_layout_cache"][-2]
    native_root.wrap_spacing = python_root.wrap_spacing = 5
    native_engine.layout(native_root, bounds)
    python_engine.layout(python_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"][-2] is not previous_tree
    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)
    assert _flex_lines_snapshot(native_root) == _flex_lines_snapshot(python_root)


@pytest.mark.parametrize("kind", ["row", "column"])
@pytest.mark.parametrize("flex_wrap", [False, True])
@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_weighted_linear_layout_matches_python(kind, flex_wrap, monkeypatch):
    def tree():
        if kind == "row":
            children = [
                LayoutNode.box(height=8, weight=1, flex_basis=10, intrinsic_size=Size(0, 8)),
                LayoutNode.box(width=20, height=8),
                LayoutNode.box(width=12, height=8, weight=2),
                LayoutNode.box(width=40, height=8),
            ]
            bounds = Rect(0, 0, 60 if flex_wrap else 100, 60)
        else:
            children = [
                LayoutNode.box(width=8, weight=1, flex_basis=10, intrinsic_size=Size(8, 0)),
                LayoutNode.box(width=8, height=20),
                LayoutNode.box(width=8, height=12, weight=2),
                LayoutNode.box(width=8, height=40),
            ]
            bounds = Rect(0, 0, 60, 60 if flex_wrap else 100)
        return (
            getattr(LayoutNode, kind)(
                *children,
                spacing=2,
                flex_wrap=flex_wrap,
                wrap_spacing=3,
                align_content=Alignment.STRETCH,
                main_align=MainAxisAlignment.START,
            ),
            bounds,
        )

    native_root, bounds = tree()
    python_root, _ = tree()
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()

    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"] is not None
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)

    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)
    assert _flex_lines_snapshot(native_root) == _flex_lines_snapshot(python_root)


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_numeric_size_constraints_match_python(monkeypatch):
    def tree():
        return LayoutNode.row(
            LayoutNode.box(intrinsic_size=Size(5, 4), min_width=12, max_height=6),
            LayoutNode.box(width=30, height=8, min_width=10, max_width=15),
            spacing=2,
            min_width=50,
            max_width=60,
            min_height=20,
            max_height=25,
        )

    native_root = tree()
    python_root = tree()
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()
    bounds = Rect(0, 0, 40, 30)

    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"] is not None
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)

    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)
    assert native_root.measured_size == Size(40, 30)
    assert native_root.children[0].measured_size == Size(12, 4)
    assert native_root.children[1].measured_size == Size(15, 8)


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_percentage_size_constraints_match_python():
    child = LayoutNode.box(intrinsic_size=Size(10, 8), min_width="50%")
    root = LayoutNode.row(child)
    engine = LayoutEngine()

    engine.layout(root, Rect(0, 0, 100, 40))

    assert engine.__dict__["_rust_layout_cache"] is not None
    assert child.measured_size == Size(50, 8)


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_mixed_percentage_and_pixel_constraints_match_python(monkeypatch):
    def tree():
        return LayoutNode.box(
            intrinsic_size=Size(10, 8),
            min_width="50%",
            max_width=60,
            min_height=10,
            max_height="50%",
        )

    native_root = tree()
    python_root = tree()
    bounds = Rect(0, 0, 100, 40)
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()

    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"] is not None
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)

    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)


@pytest.mark.parametrize(
    ("minimum", "maximum", "axis", "extent"),
    [
        ("80%", 60, "width", 100),
        (80, "50%", "height", 100),
    ],
)
@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_mixed_constraints_keep_python_errors(
    minimum, maximum, axis, extent, monkeypatch
):
    def tree():
        constraints = {
            f"min_{axis}": minimum,
            f"max_{axis}": maximum,
        }
        return LayoutNode.box(**constraints)

    root = tree()
    engine = LayoutEngine()
    bounds = Rect(0, 0, extent, extent)
    message = f"Resolved min_{axis} cannot exceed max_{axis}"

    with pytest.raises(ValueError, match=message):
        engine.layout(root, bounds)

    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    with pytest.raises(ValueError, match=message):
        LayoutEngine().layout(tree(), bounds)


@pytest.mark.parametrize("flex_wrap", [False, True])
@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_linear_baseline_and_self_alignment_match_python(flex_wrap, monkeypatch):
    def tree():
        return LayoutNode.row(
            LayoutNode.box(width=25, height=20, baseline=15),
            LayoutNode.box(width=25, height=10, baseline=4),
            LayoutNode.box(width=25, height=8, baseline=0, align_self=Alignment.END),
            cross_align=Alignment.BASELINE,
            flex_wrap=flex_wrap,
            wrap_spacing=3,
        )

    native_root = tree()
    python_root = tree()
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()
    bounds = Rect(0, 0, 60 if flex_wrap else 100, 60)

    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"] is not None
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)

    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)
    assert native_root.children[0].bounds.y == 0
    assert native_root.children[1].bounds.y == 11
    assert native_root.children[2].bounds.y == (24 if flex_wrap else 52)


@pytest.mark.parametrize("kind", ["row", "column"])
@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_percentage_dimensions_and_constraints_match_python(kind, monkeypatch):
    def tree():
        if kind == "row":
            children = [
                LayoutNode.box(width="25%", height=8, intrinsic_size=Size(0, 8)),
                LayoutNode.box(
                    intrinsic_size=Size(90, 10),
                    min_width="20%",
                    max_width="30%",
                    min_height="50%",
                ),
            ]
        else:
            children = [
                LayoutNode.box(width=8, height="25%", intrinsic_size=Size(8, 0)),
                LayoutNode.box(
                    intrinsic_size=Size(10, 90),
                    min_width="50%",
                    max_height="30%",
                ),
            ]
        return getattr(LayoutNode, kind)(*children)

    native_root = tree()
    python_root = tree()
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()
    bounds = Rect(0, 0, 200, 100)

    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"] is not None
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)

    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_percentage_flex_basis_matches_python(monkeypatch):
    def tree():
        return LayoutNode.row(
            LayoutNode.box(weight=1, flex_basis="25%", height=8),
            LayoutNode.box(width=20, height=8),
        )

    native_root = tree()
    python_root = tree()
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()
    bounds = Rect(0, 0, 100, 20)

    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"] is not None
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)

    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)
    assert native_root.children[0].measured_size.width == 80


@pytest.mark.parametrize("kind", ["box", "row", "column", "stack"])
@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_absolute_children_match_python(kind, monkeypatch):
    def tree():
        fixed = LayoutNode.box(
            width=20,
            height=10,
            left=-3,
            top=7,
            position="absolute",
        )
        fill = LayoutNode.box(
            intrinsic_size=Size(4, 4),
            left="10%",
            right=5,
            top="25%",
            bottom=2,
            position="absolute",
        )
        if kind == "box":
            parent = LayoutNode.box(fixed)
        else:
            flow_children = [LayoutNode.box(width=12, height=8)]
            if kind == "row":
                flow_children = [
                    LayoutNode.box(width=60, height=8),
                    LayoutNode.box(width=60, height=8),
                ]
            parent = getattr(LayoutNode, kind)(
                *flow_children,
                fixed,
                fill,
                spacing=4 if kind in ("row", "column") else 0,
                flex_wrap=kind == "row",
                wrap_spacing=3,
            )
        parent.padding = Insets.all(2)
        return parent, fixed, fill

    native_root, native_fixed, native_fill = tree()
    python_root, python_fixed, python_fill = tree()
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()
    bounds = Rect(0, 0, 100, 60)

    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"] is not None
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)

    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)
    assert native_fixed.bounds == Rect(-1, 9, 20, 10)
    if kind == "box":
        assert native_fill not in native_root.children
    else:
        assert native_fill.bounds == Rect(11.6, 16, 81.4, 40)
        assert (native_root.children[0].bounds.x, native_root.children[0].bounds.y) == (2, 2)
        if kind == "row":
            assert _flex_lines_snapshot(native_root) == _flex_lines_snapshot(python_root)
            assert len(native_root.flex_lines) == 2


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_scroll_absolute_child_matches_python(monkeypatch):
    def tree():
        return LayoutNode.scroll(
            LayoutNode.box(position="absolute", left=4, top=5),
            height=30,
        )

    native_root = tree()
    python_root = tree()
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()
    bounds = Rect(0, 0, 100, 30)

    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"] is not None
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)

    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_scroll_preserves_first_child_semantics_with_extra_children(monkeypatch):
    def tree():
        return LayoutNode(
            "scroll",
            [
                LayoutNode.box(width=90, height=70),
                LayoutNode.box(width=400, height=300),
            ],
            width=50,
            height=40,
        )

    native_root = tree()
    python_root = tree()
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()
    bounds = Rect(0, 0, 50, 40)

    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"] is not None
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)

    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)
    assert native_root.content_size == Size(50, 70)
    assert native_root.children[1].measured_size == Size()


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_fit_background_bounds_match_python(monkeypatch):
    def tree():
        return LayoutNode.column(
            LayoutNode.box(width=12, height=10),
            LayoutNode.box(
                width=12,
                height=40,
                position="absolute",
                left=3,
                top=4,
            ),
            padding=Insets(top=2, right=0, bottom=3, left=0),
            fit_background_to_content=True,
            background_min_height=24,
        )

    native_root = tree()
    python_root = tree()
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()
    bounds = Rect(0, 0, 80, 60)

    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"] is not None
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)

    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)
    assert native_root.background_bounds == Rect(0, 18, 80, 24)


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_text_fit_background_matches_python(monkeypatch):
    def tree():
        return LayoutNode(
            "text",
            intrinsic_size=Size(15, 30),
            text_line_height=12,
            padding=Insets(top=2, right=0, bottom=3, left=0),
            fit_background_to_content=True,
        )

    native_root = tree()
    python_root = tree()
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()
    bounds = Rect(0, 0, 80, 40)

    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"] is not None
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)

    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)
    assert native_root.background_bounds == Rect(0, 11.5, 80, 17)


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_responsive_variants_match_python_and_switch_children(monkeypatch):
    def tree():
        return LayoutNode(
            "responsive",
            responsive_variants=(
                (0, LayoutNode.box(width=24, height=12)),
                (80, LayoutNode.row(
                    LayoutNode.box(width=20, height=16),
                    LayoutNode.box(width=12, height=10),
                    spacing=4,
                )),
            ),
            align=Alignment.CENTER,
        )

    native_root = tree()
    python_root = tree()
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()

    for width in (60, 120):
        bounds = Rect(0, 0, width, 50)
        native_engine.layout(native_root, bounds)
        assert native_engine.__dict__["_rust_layout_cache"] is not None
        monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
        python_engine.layout(python_root, bounds)
        monkeypatch.undo()

        assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)
        assert native_root.responsive_active_index == python_root.responsive_active_index
        assert native_root.children[0].measured_size == python_root.children[0].measured_size


@pytest.mark.parametrize(
    ("bounds", "expected_index"),
    [
        (Rect(0, 0, 30, 30), 0),
        (Rect(0, 0, 100, 30), 1),
        (Rect(0, 0, 60, 70), 2),
    ],
)
@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_adaptive_variants_match_python(bounds, expected_index, monkeypatch):
    def tree():
        return LayoutNode(
            "adaptive",
            adaptive_variants=(
                (0, 0, LayoutNode.box(width=20, height=10)),
                (80, 20, LayoutNode.box(width=40, height=16)),
                (40, 60, LayoutNode.box(width=30, height=30)),
            ),
            align=Alignment.CENTER,
        )

    native_root = tree()
    python_root = tree()
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()

    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"] is not None
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)

    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)
    assert native_root.responsive_active_index == python_root.responsive_active_index == expected_index


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_responsive_threshold_uses_content_constraints(monkeypatch):
    def tree():
        return LayoutNode(
            "responsive",
            responsive_variants=(
                (0, LayoutNode.box(width=20, height=10)),
                (40, LayoutNode.box(width=30, height=12)),
            ),
            width=50,
            padding=Insets.all(10),
        )

    native_root = tree()
    python_root = tree()
    bounds = Rect(0, 0, 120, 60)
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()

    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"] is not None
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)

    assert native_root.responsive_active_index == python_root.responsive_active_index == 0
    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_auto_grid_matches_python(monkeypatch):
    def tree():
        children = [
            LayoutNode.box(intrinsic_size=Size(10 + index, 8 + index * 3))
            for index in range(5)
        ]
        children.append(
            LayoutNode.box(
                width=7,
                height=6,
                position="absolute",
                right=4,
                bottom=5,
            )
        )
        return LayoutNode(
            "grid",
            children,
            grid_columns=4,
            grid_min_column_width=40,
            grid_column_gap=4,
            grid_row_gap=5,
        )

    native_root = tree()
    python_root = tree()
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()
    bounds = Rect(0, 0, 100, 100)

    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"] is not None
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)

    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)
    assert native_root.grid_actual_columns == python_root.grid_actual_columns == 2
    assert native_root.grid_actual_rows == python_root.grid_actual_rows == 3
    assert native_root.grid_column_widths == python_root.grid_column_widths
    assert native_root.grid_row_heights == python_root.grid_row_heights
    assert [
        (row, column, row_span, column_span)
        for _child, row, column, row_span, column_span in native_root.grid_placements
    ] == [
        (row, column, row_span, column_span)
        for _child, row, column, row_span, column_span in python_root.grid_placements
    ]


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_explicit_grid_placement_and_spans_match_python():
    root = LayoutNode(
        "grid",
        [
            LayoutNode.box(width=20, height=12, grid_row=1, grid_column=1,
                           grid_row_span=2, grid_column_span=2),
            LayoutNode.box(width=14, height=9, grid_column=0),
            LayoutNode.box(width=8, height=11),
            LayoutNode.box(width=10, height=18, grid_row_span=2),
            LayoutNode.box(width=7, height=6),
        ],
        grid_columns=3,
        grid_column_gap=3,
        grid_row_gap=4,
    )
    python_root = LayoutNode(
        "grid",
        [
            LayoutNode.box(width=20, height=12, grid_row=1, grid_column=1,
                           grid_row_span=2, grid_column_span=2),
            LayoutNode.box(width=14, height=9, grid_column=0),
            LayoutNode.box(width=8, height=11),
            LayoutNode.box(width=10, height=18, grid_row_span=2),
            LayoutNode.box(width=7, height=6),
        ],
        grid_columns=3,
        grid_column_gap=3,
        grid_row_gap=4,
    )
    engine = LayoutEngine()
    python_engine = LayoutEngine()
    bounds = Rect(0, 0, 120, 100)

    engine.layout(root, bounds)
    native_tree = engine.__dict__["_rust_layout_cache"][-2]
    python_engine.layout(python_root, bounds)

    assert _geometry_snapshot(root) == _geometry_snapshot(python_root)
    assert [
        (row, column, row_span, column_span)
        for _child, row, column, row_span, column_span in root.grid_placements
    ] == [
        (row, column, row_span, column_span)
        for _child, row, column, row_span, column_span in python_root.grid_placements
    ]
    assert root.grid_actual_columns == python_root.grid_actual_columns == 3
    assert root.grid_actual_rows == python_root.grid_actual_rows

    root.children[2].grid_row = 4
    python_root.children[2].grid_row = 4
    engine.layout(root, bounds)
    python_engine.layout(python_root, bounds)

    assert engine.__dict__["_rust_layout_cache"][-2] is not native_tree
    assert _geometry_snapshot(root) == _geometry_snapshot(python_root)


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_overlapping_explicit_grid_cells_use_python_error():
    root = LayoutNode(
        "grid",
        [
            LayoutNode.box(width=10, height=10, grid_row=0, grid_column=1),
            LayoutNode.box(width=10, height=10, grid_row=0, grid_column=1),
        ],
        grid_columns=2,
    )
    engine = LayoutEngine()

    with pytest.raises(ValueError, match="overlapping explicit cells"):
        engine.layout(root, Rect(0, 0, 100, 50))

    assert engine.__dict__.get("_rust_layout_cache") is None


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_empty_grid_tracks_and_config_invalidation():
    root = LayoutNode("grid", grid_columns=3)
    engine = LayoutEngine()
    bounds = Rect(0, 0, 100, 50)

    engine.layout(root, bounds)
    assert root.grid_actual_columns == 3
    assert root.grid_actual_rows == 0
    assert root.grid_column_widths == [0, 0, 0]

    root.children = [
        LayoutNode.box(width=10, height=8),
        LayoutNode.box(width=12, height=9),
    ]
    engine.layout(root, bounds)
    assert root.grid_actual_columns == 2
    root.grid_columns = 1
    engine.layout(root, bounds)

    assert root.grid_actual_columns == 1
    assert root.grid_actual_rows == 2
    assert engine.__dict__["_rust_layout_cache"] is not None


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_layout_reuses_tree_and_invalidates_mutations(monkeypatch):
    native = rust_accel._native_layout_tree
    tree_ids = []

    class RecordingTree:
        def __init__(self, specs):
            self.inner = native(specs)

        def layout(self, bounds, scroll_offsets):
            tree_ids.append(id(self))
            return self.inner.layout(bounds, scroll_offsets)

    monkeypatch.setattr(rust_accel, "_native_layout_tree", RecordingTree)
    root = _simple_tree()
    engine = LayoutEngine()
    bounds = Rect(0, 0, 100, 40)

    engine.layout(root, bounds)
    engine.layout(root, bounds)
    assert tree_ids[0] == tree_ids[1]

    root.children[0].children[1].width = 14
    engine.layout(root, bounds)
    assert tree_ids[2] != tree_ids[1]
    assert root.children[0].children[1].bounds.width == 14

    root.children.append(LayoutNode.box(width=5, height=5))
    engine.layout(root, bounds)
    assert tree_ids[3] != tree_ids[2]
    assert root.children[-1].bounds.width == 5

    root.children[0] = LayoutNode.row(LayoutNode.box(width=6, height=7))
    engine.layout(root, bounds)
    assert tree_ids[4] != tree_ids[3]
    assert root.children[0].children[0].bounds.width == 6


@pytest.mark.parametrize("axis", ["vertical", "horizontal", "both"])
@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_scroll_matches_python_for_runtime_offsets(axis, monkeypatch):
    def tree():
        return LayoutNode.scroll(
            LayoutNode.box(width=140, height=120),
            width=70,
            height=50,
            scroll_axis=axis,
            padding=Insets.all(2),
            scroll_x=20,
            scroll_y=25,
        )

    native_root = tree()
    python_root = tree()
    native_engine = LayoutEngine()
    python_engine = LayoutEngine()
    bounds = Rect(0, 0, 70, 50)

    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"] is not None
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    python_engine.layout(python_root, bounds)
    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)

    native_root.scroll_x = python_root.scroll_x = 1000
    native_root.scroll_y = python_root.scroll_y = 1000
    native_engine.layout(native_root, bounds)
    python_engine.layout(python_root, bounds)
    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)

    updated_axis = "vertical" if axis != "vertical" else "both"
    native_root.scroll_axis = python_root.scroll_axis = updated_axis
    native_engine.layout(native_root, bounds)
    python_engine.layout(python_root, bounds)
    assert _geometry_snapshot(native_root) == _geometry_snapshot(python_root)


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_layout_reuses_unchanged_immutable_geometry():
    root = _simple_tree()
    engine = LayoutEngine()
    bounds = Rect(0, 0, 100, 40)

    engine.layout(root, bounds)
    geometry = [
        (node.measured_size, node.bounds, node.content_bounds)
        for node in (root, *root.children, *root.children[0].children)
    ]
    engine.layout(root, bounds)

    for node, previous in zip(
        (root, *root.children, *root.children[0].children), geometry
    ):
        assert node.measured_size is previous[0]
        assert node.bounds is previous[1]
        assert node.content_bounds is previous[2]

    previous_root_bounds = root.bounds
    engine.layout(root, Rect(0, 0, 120, 40))
    assert root.bounds == Rect(0, 0, 120, 40)
    assert root.bounds is not previous_root_bounds
    assert previous_root_bounds == Rect(0, 0, 100, 40)
