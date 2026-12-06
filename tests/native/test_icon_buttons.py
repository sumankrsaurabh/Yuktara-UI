import pytest

from yuktara_ui.native.layout import Rect
from yuktara_ui.native.rendering.tree_painter import LayoutTreePainter
from yuktara_ui.native.widgets.core import Button, FloatingActionButton, IconButton
from yuktara_ui.native.theme import NativeTheme


def test_icon_button_uses_vector_paint_instead_of_font_glyph():
    node = IconButton("menu", "Open navigation").build()
    assert node.text is None
    assert callable(node.paint_callback)
    assert node.accessibility_label == "Open navigation"
    assert node.accessibility_role == "button"


def test_icon_button_icon_is_half_the_actual_button_size():
    from unittest.mock import MagicMock

    node = IconButton("search", "Search").build()
    node.bounds = Rect(0, 0, 60, 60)
    renderer = MagicMock()

    node.paint_callback(renderer, node)

    assert renderer.draw_svg.call_args.args[3:5] == (30.0, 30.0)


def test_icon_button_legacy_back_arrow_uses_lucide_asset():
    from unittest.mock import MagicMock

    node = IconButton("←", "Back").build()
    renderer = MagicMock()

    node.paint_callback(renderer, node)

    renderer.draw_svg.assert_called_once()
    svg, *_args = renderer.draw_svg.call_args.args
    assert "<svg" in svg
    assert "M19 12H5" in svg


def test_filled_icon_button_paints_with_on_primary_foreground():
    from unittest.mock import MagicMock

    theme = NativeTheme()
    node = IconButton("add", "Create", variant="filled", theme=theme).build()
    renderer = MagicMock()

    node.paint_callback(renderer, node)

    assert node.background == theme.primary
    assert renderer.draw_svg.call_args.kwargs["color"] == theme.on_primary


def test_extended_fab_aligns_icon_and_label_in_a_single_row():
    node = FloatingActionButton("Create", icon="add", extended=True).build()
    assert node.kind == "row"
    icon, label = node.children
    assert node.padding.left == node.padding.right
    assert label.text == "Create"
    from yuktara_ui.native.layout import Alignment, LayoutEngine, LayoutNode
    LayoutEngine().layout(
        LayoutNode.row(node, cross_align=Alignment.CENTER),
        Rect(0, 0, 320, 100),
    )
    assert node.bounds.height == 56
    assert icon.bounds.y + icon.bounds.height / 2 == pytest.approx(
        label.bounds.y + label.bounds.height / 2
    )


def test_icon_button_preserves_disabled_accessibility_state():
    node = IconButton("search", "Search", disabled=True).build()
    assert node.text is None
    assert node.accessibility_disabled is True
    assert node.on_click is None


def test_icon_button_uses_theme_metrics_for_square_touch_target():
    theme = NativeTheme()
    node = IconButton("add", "Create", theme=theme).build()
    assert node.width == theme.minimum_touch_target
    assert node.min_width == theme.minimum_touch_target
    assert node.min_height == theme.minimum_touch_target


def test_text_buttons_and_extended_fabs_increase_label_letter_spacing():
    button = Button("Continue").build()
    composite_button = Button("Continue", icon="check").build()
    extended_fab = FloatingActionButton("Create", extended=True).build()

    from yuktara_ui.native.design_math import tracking_em
    assert button.text_letter_spacing == pytest.approx(tracking_em(15) * 15)
    assert button.font_weight == "medium"
    composite_label = next(child for child in composite_button.children if child.text)
    assert composite_label.font_weight == "medium"
    assert composite_label.text_letter_spacing == pytest.approx(tracking_em(15) * 15)
    assert extended_fab.children[1].text_letter_spacing == pytest.approx(
        tracking_em(14) * 14
    )
    assert extended_fab.children[1].font_weight == "medium"


@pytest.mark.parametrize(
    ("size", "expected_icon_size"),
    (("small", 24.0), ("regular", 24.0), ("large", 32.0)),
)
def test_fab_icon_size_matches_its_size_variant(size, expected_icon_size):
    from unittest.mock import MagicMock

    node = FloatingActionButton("Create", size=size).build()
    node.bounds = Rect(0, 0, node.width, node.height)
    renderer = MagicMock()

    node.paint_callback(renderer, node)

    assert renderer.draw_svg.call_args.args[3:5] == (
        expected_icon_size,
        expected_icon_size,
    )


def test_icon_aliases_resolve_to_assets_and_unknown_names_are_rejected():
    from yuktara_ui.native.widgets._lucide import canonical_icon_name, lucide_svg

    assert canonical_icon_name("⚙") == "settings"
    assert canonical_icon_name("⌂") == "house"
    assert canonical_icon_name("success") == "circle-check"
    assert canonical_icon_name("warning") == "triangle-alert"
    with pytest.raises(ValueError, match="Unsupported icon name"):
        canonical_icon_name("not-in-pack")
    assert "currentColor" in lucide_svg("settings")


def test_every_supported_icon_has_a_loadable_vector_asset():
    from yuktara_ui.native.widgets._lucide import _SUPPORTED, lucide_svg

    for name in _SUPPORTED:
        assert "<svg" in lucide_svg(name)


def test_icon_widget_provides_vector_paint_and_accessible_name():
    from yuktara_ui.native import Icon

    node = Icon("search", label="Search").build()

    assert callable(node.paint_callback)
    assert node.accessibility_role == "image"
    assert node.accessibility_label == "Search"
    assert not node.accessibility_hidden


def test_decorative_icon_is_hidden_from_accessibility_and_unknown_icon_fails():
    from yuktara_ui.native import Icon

    assert Icon("search").build().accessibility_hidden
    with pytest.raises(ValueError, match="Unsupported icon name"):
        Icon("missing-icon")


def test_skia_renderer_renders_and_caches_lucide_svg():
    import pytest

    pytest.importorskip("skia")
    from importlib.resources import files
    from yuktara_ui.native.rendering.renderer import RenderSize, SkiaRenderer

    icon_dir = files("yuktara_ui.native").joinpath("assets", "icons", "lucide")
    icons = tuple(path for path in icon_dir.iterdir() if path.name.endswith(".svg"))
    renderer = SkiaRenderer(RenderSize(400, 400))
    renderer.clear(0xFFFFFFFF)
    for index, path in enumerate(icons):
        x = (index % 5) * 80 + 20
        y = (index // 5) * 80 + 20
        renderer.draw_svg(path.read_text(encoding="utf-8"), x, y, 40, 40, color=0xFF0071E3)

    assert renderer.snapshot() is not None
    assert len(renderer._svg_cache) == len(icons)

from yuktara_ui.native.widgets.core import Button


def test_button_labels_are_centered_with_symmetric_vertical_insets():
    node = Button("Primary").build()
    assert node.text_align == "center"
    assert node.text_vertical_align == "center"
    assert node.padding.top == node.padding.bottom == 10
    assert node.padding.left == node.padding.right == NativeTheme().rules.space(4)


@pytest.mark.parametrize(
    "kwargs",
    [
        {},
        {"icon": "check"},
        {"trailing_icon": "chevron-right"},
        {"icon": "check", "trailing_icon": "chevron-right"},
        {"loading": True},
    ],
)
def test_button_padding_ratio_is_consistent_across_compositions(kwargs):
    theme = NativeTheme()
    node = Button("Continue", theme=theme, **kwargs).build()
    assert node.padding.top == node.padding.bottom == 10
    assert node.padding.left == node.padding.right == theme.rules.space(4)
    if node.kind == "row":
        assert node.main_align.value == "center"
        label = next(child for child in node.children if child.text is not None)
        assert label.text_align == "center"
        assert label.text_vertical_align == "center"


@pytest.mark.parametrize("density", ["compact", "regular", "spacious"])
@pytest.mark.parametrize("size", sorted(Button.SIZES))
def test_button_sizes_stay_canonical_while_density_scales_spacing(density, size):
    from yuktara_ui.design_rules import LayoutRules
    from yuktara_ui.native.layout import LayoutEngine, LayoutNode, Rect

    theme = NativeTheme(rules=LayoutRules(density=density))
    expected_height = {"small": 32, "medium": 40, "large": 48}[size]
    for variant in Button.VARIANTS:
        node = Button("Continue", size=size, variant=variant, theme=theme).build()
        assert node.height == expected_height
        font_size = {
            "small": theme.type_label_medium,
            "medium": theme.type_label_large,
            "large": theme.type_body_medium,
        }[size]
        expected_vertical_padding = {"small": 8, "medium": 10, "large": 12}[size]
        assert node.padding.top == node.padding.bottom == expected_vertical_padding
        expected_horizontal_padding = {"small": 12, "medium": 16, "large": 20}[size]
        assert node.padding.left == node.padding.right == expected_horizontal_padding
        LayoutEngine().layout(
            LayoutNode.row(node),
            Rect(0, 0, 240, theme.minimum_touch_target + 16),
        )
        assert node.bounds.height >= theme.minimum_touch_target
        assert node.background_bounds.height == expected_height


def test_button_text_baseline_is_centered_in_available_content_height():
    from types import SimpleNamespace

    class RecordingRenderer:
        def __init__(self):
            self.baselines = []

        def draw_rect(self, *args, **kwargs):
            pass

        def draw_text(self, text, x, baseline, *, color, font):
            self.baselines.append(baseline)

    node = Button("Save settings").build()
    node.bounds = Rect(0, 0, 180, node.height)
    node.content_bounds = node.bounds.inset(node.padding)
    node.text_layout = SimpleNamespace(
        height=16,
        lines=(
            SimpleNamespace(
                alignment="inherit",
                width=90,
                x_offset=0,
                paint_runs=(),
                glyph_runs=(),
                text=node.text,
                baseline=12,
            ),
        ),
        paragraphs=(),
    )
    renderer = RecordingRenderer()

    LayoutTreePainter(renderer).paint(node)

    expected_baseline = (
        node.content_bounds.y
        + (node.content_bounds.height - node.text_layout.height) / 2
        + node.text_layout.lines[0].baseline
    )
    assert renderer.baselines == [expected_baseline]


def test_full_width_button_keeps_its_label_centered():
    node = Button("Continue", full_width=True).build()
    assert node.weight == 1
    assert node.min_width == node.height
    assert node.text_align == "center"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"icon": "check"},
        {"trailing_icon": "chevron-right"},
        {"variant": "ghost"},
    ],
)
def test_composite_buttons_share_hover_pressed_and_keyboard_states(kwargs):
    theme = NativeTheme()
    node = Button("Continue", theme=theme, **kwargs).build()
    resting = node.background

    node.on_pointer_enter(None)
    hovered = node.background
    assert hovered != resting
    node.on_pointer_down(None)
    assert node.background != hovered
    node.on_pointer_up(None)
    assert node.background == resting
    assert node.on_key_down is not None
    assert node.focus_ring_color == theme.focus


def test_loading_button_remains_non_interactive():
    node = Button("Continue", loading=True).build()
    assert node.accessibility_disabled is True
    assert node.on_click is None
    assert node.on_pointer_enter is None



def test_icon_button_rejects_invalid_theme_and_icon():
    with pytest.raises(TypeError, match="NativeTheme"):
        IconButton("search", "Search", theme=object())
    with pytest.raises(ValueError, match="icon"):
        IconButton("   ", "Search")


def test_floating_action_button_rejects_invalid_theme_and_icon():
    with pytest.raises(TypeError, match="NativeTheme"):
        FloatingActionButton("Create", theme=object())
    with pytest.raises(ValueError, match="icon"):
        FloatingActionButton("Create", icon=" ")


def test_floating_action_button_rejects_non_string_icon_and_size():
    with pytest.raises(ValueError, match="icon"):
        FloatingActionButton("Create", icon=123)
    with pytest.raises(ValueError, match="size"):
        FloatingActionButton("Create", size=[])
