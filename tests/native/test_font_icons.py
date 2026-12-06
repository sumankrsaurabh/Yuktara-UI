import pytest

from yuktara_ui.native import FontIcon, MaterialIcon
from yuktara_ui.native.layout import LayoutEngine, Rect
from yuktara_ui.native.rendering import LayoutTreePainter


class RecordingRenderer:
    def __init__(self):
        self.calls = []

    def draw_text(self, text, x, baseline_y, **kwargs):
        self.calls.append((text, x, baseline_y, kwargs))


def test_material_icon_builds_a_font_glyph_with_local_font_configuration():
    node = MaterialIcon("home", size=28, color=0xFF123456, style="rounded",
                        font_path="/fonts/MaterialSymbolsRounded.ttf").build()
    LayoutEngine().layout(node, Rect(10, 20, 28, 28))
    renderer = RecordingRenderer()

    LayoutTreePainter(renderer).paint(node)

    glyph, x, baseline, options = renderer.calls[0]
    assert glyph == chr(0xE88A)
    assert x == pytest.approx(13.36)
    assert baseline == pytest.approx(42.96)
    assert options["color"] == 0xFF123456
    assert options["font"].family == "Material Symbols Rounded"
    assert options["font"].font_path == "/fonts/MaterialSymbolsRounded.ttf"
    assert node.accessibility_label == "Home"


def test_material_icon_supports_all_three_material_symbol_families():
    for style, family in (
        ("outlined", "Material Symbols Outlined"),
        ("rounded", "Material Symbols Rounded"),
        ("sharp", "Material Symbols Sharp"),
    ):
        node = MaterialIcon("search", style=style).build()
        renderer = RecordingRenderer()
        LayoutTreePainter(renderer).paint(node)
        assert renderer.calls[0][3]["font"].family == family


def test_font_icon_is_hidden_from_accessibility_without_a_label():
    node = FontIcon("\ue900", font_family="Example Icons").build()
    assert node.accessibility_hidden is True


@pytest.mark.parametrize("name", ["unknown", "", None])
def test_material_icon_rejects_unknown_names(name):
    with pytest.raises(ValueError):
        MaterialIcon(name)


def test_material_icon_validates_style_and_font_glyph():
    with pytest.raises(ValueError):
        MaterialIcon("home", style="filled")
    with pytest.raises(ValueError):
        FontIcon("home", font_family="Material Symbols Outlined")


def test_font_icon_rejects_invalid_font_size():
    with pytest.raises(ValueError):
        FontIcon("\ue900", font_family="Example Icons", size=0)
