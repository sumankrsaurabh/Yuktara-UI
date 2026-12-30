from pathlib import Path

import pytest

from yuktara.theme import sp
from core.typography import FontConfig, FontRun
from backends.fonts import FontResolver
import text.measure as measure
import text.shaping as shaping


@pytest.mark.skipif(
    measure._get_native_grapheme_spans() is None,
    reason="native Unicode grapheme segmenter is not installed",
)
def test_native_grapheme_segmentation_handles_extended_unicode_rules():
    text = "\U0001f469\u200d\U0001f4bb\r\n\u1100\u1161\u11a8"
    assert measure.grapheme_spans(text) == ((0, 3), (3, 5), (5, 8))


@pytest.mark.skipif(
    shaping._get_native_shape_font() is None,
    reason="optional Rust layout extension is not installed",
)
def test_rustybuzz_shapes_unicode_without_uharfbuzz():
    font_path = (
        Path(__file__).resolve().parents[2]
        / "src"
        / "assets"
        / "fonts"
        / "SourceSans3-Regular.ttf"
    )
    config = FontConfig(font_path=str(font_path), size=sp(16))

    class Resolver:
        def resolve_runs(self, _config, text):
            return [FontRun(text, 0, len(text), config.family, object())]

        def font_path_for_family(self, _family, font_config):
            return font_config.path_for_family(config.family)

    shaper = shaping.HarfBuzzShaper()
    result = shaper.shape("office café", config, Resolver())

    assert result is not None
    assert result.runs
    assert result.width > 0
    assert shaper._hb is None
    assert all(0 <= cluster.start < cluster.end <= len("office café") for cluster in result.clusters)


@pytest.mark.skipif(
    measure._get_native_text_wrap() is None
    or shaping._get_native_shape_font() is None,
    reason="optional Rust text extension is not installed",
)
def test_native_wrap_shapes_mixed_unicode_paragraph_once(monkeypatch):
    font_path = (
        Path(__file__).resolve().parents[2]
        / "src"
        / "assets"
        / "fonts"
        / "SourceSans3-Regular.ttf"
    )
    config = FontConfig(font_path=str(font_path), size=sp(16))
    text = "alpha e\u0301 beta gamma delta epsilon zeta eta theta"

    def resolve_runs(_resolver, font_config, value):
        return [FontRun(value, 0, len(value), font_config.family, object())]

    monkeypatch.setattr(FontResolver, "resolve_runs", resolve_runs)
    monkeypatch.setattr(
        FontResolver,
        "font_path_for_family",
        lambda _resolver, _family, font_config: font_config.path_for_family(
            font_config.family
        ),
    )
    measurer = measure.TextMeasurer(
        font_resolver=FontResolver(), shaper=shaping.HarfBuzzShaper()
    )
    monkeypatch.setattr(measurer, "_font", lambda _config: object())
    monkeypatch.setattr(measurer, "_font_metrics", lambda _font: (8.0, 2.0, 0.0))

    calls = []
    original_shape = shaping.HarfBuzzShaper.shape

    def count_shape(shaper, value, *args, **kwargs):
        calls.append(value)
        return original_shape(shaper, value, *args, **kwargs)

    monkeypatch.setattr(shaping.HarfBuzzShaper, "shape", count_shape)
    result = measurer.measure(text, config, max_width=55, letter_spacing=0.25)

    assert len(result.lines) > 1
    assert len(calls) <= len(result.lines) + 1
