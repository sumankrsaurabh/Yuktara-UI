import pytest

from layout import Alignment, Insets, LayoutEngine, LayoutNode, Rect
import layout._rust_accel as rust_accel
from backends.fonts import FontResolver
from text.measure import TextMeasurer


def _text_measurer():
    resolver = FontResolver()
    resolver.glyph_widths = lambda _config, text: [1.0] * len(text)
    resolver.measure_text = lambda _config, text: float(len(text))
    measurer = TextMeasurer(font_resolver=resolver)
    measurer._font = lambda _config: object()
    measurer._font_metrics = lambda _font: (8.0, 2.0, 0.0)
    return measurer


def _tree():
    label = LayoutNode(
        "text",
        text="Native label",
        font_size=10,
        text_wrap=False,
        padding=Insets(2, 1, 1, 3),
    )
    root = LayoutNode.row(
        label,
        LayoutNode.box(width=10, height=8),
        spacing=2,
        cross_align=Alignment.BASELINE,
    )
    return root, label


def _geometry(node):
    return (
        node.measured_size,
        node.bounds,
        node.content_bounds,
        node.first_baseline,
    )


@pytest.mark.skipif(
    rust_accel._native_layout_tree is None,
    reason="optional Rust layout extension is not installed",
)
def test_native_layout_uses_renderer_metrics_for_unwrapped_text(monkeypatch):
    native_root, native_label = _tree()
    native_engine = LayoutEngine(text_measurer=_text_measurer())
    bounds = Rect(0, 0, 120, 32)
    python_measurements = []
    original_measure = LayoutEngine.measure

    def track_measure(self, *args, **kwargs):
        python_measurements.append(self)
        return original_measure(self, *args, **kwargs)

    monkeypatch.setattr(LayoutEngine, "measure", track_measure)
    native_engine.layout(native_root, bounds)

    assert native_engine.__dict__["_rust_layout_cache"] is not None
    assert python_measurements == []
    assert native_label.text_layout is not None
    native_tree_before_text_change = native_engine.__dict__["_rust_layout_cache"][8]
    native_label.text = "Updated native label"
    native_engine.layout(native_root, bounds)
    assert native_engine.__dict__["_rust_layout_cache"][8] is not native_tree_before_text_change
    assert python_measurements == []

    python_root, python_label = _tree()
    python_label.text = native_label.text
    monkeypatch.setattr(rust_accel, "_native_layout_tree", None)
    LayoutEngine(text_measurer=_text_measurer()).layout(python_root, bounds)

    assert len(python_measurements) == 3
    assert _geometry(native_root) == _geometry(python_root)
    assert _geometry(native_label) == _geometry(python_label)
    assert native_label.text_layout == python_label.text_layout


def test_wrapped_text_keeps_python_measurement_fallback():
    node = LayoutNode("text", text="alpha beta gamma", text_wrap=True)
    engine = LayoutEngine(text_measurer=_text_measurer())

    engine.layout(node, Rect(0, 0, 6, 40))

    assert engine.__dict__.get("_rust_layout_cache") is None
    assert engine.measure_calls == 1
    assert node.text_layout is not None