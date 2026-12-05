from __future__ import annotations

import pytest

from yuktara_ui.native import (
    Button,
    Dropdown,
    IconButton,
    Label,
    NativeTheme,
    Surface,
    Table,
    TextField,
    Toast,
)
from yuktara_ui.native.animations import AnimationManager
from yuktara_ui.native.layout import Alignment, LayoutNode, MainAxisAlignment


def _contrast_ratio(foreground, background):
    def luminance(color):
        channels = [((color >> shift) & 0xFF) / 255 for shift in (16, 8, 0)]
        linear = [
            value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
            for value in channels
        ]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

    first, second = luminance(foreground), luminance(background)
    return (max(first, second) + 0.05) / (min(first, second) + 0.05)


def test_teal_theme_uses_quiet_neutral_light_palette_and_teal_accent():
    theme = NativeTheme()
    assert theme.name == "yuktara-teal-light"
    assert theme.background == 0xFFF5F7FA
    assert theme.foreground == 0xFF172033
    assert theme.muted == 0xFF526074
    assert theme.primary == 0xFF22577A
    assert theme.surface == 0xFFFFFFFF


def test_dark_theme_is_purpose_designed_not_a_light_palette_inversion():
    light, dark = NativeTheme(), NativeTheme.dark()
    assert dark.name == "yuktara-teal-dark"
    assert dark.background == 0xFF11161F
    assert dark.surface == 0xFF1B2330
    assert dark.primary == 0xFF80ED99
    assert dark.outline_variant == 0xFF3B485B
    assert dark.on_surface != light.on_surface
    assert dark.surface_container_lowest != light.surface_container_lowest


@pytest.mark.parametrize("theme", [NativeTheme(), NativeTheme.dark()])
def test_palette_uses_accessible_contrast_for_text_and_semantic_states(theme):
    assert _contrast_ratio(theme.foreground, theme.background) >= 4.5
    assert _contrast_ratio(theme.muted, theme.surface) >= 4.5
    assert _contrast_ratio(theme.on_primary, theme.primary) >= 4.5
    assert _contrast_ratio(theme.primary, theme.primary_soft) >= 4.5
    assert _contrast_ratio(theme.on_success, theme.success) >= 4.5
    assert _contrast_ratio(theme.success, theme.success_soft) >= 4.5
    assert _contrast_ratio(theme.on_warning, theme.warning) >= 4.5
    assert _contrast_ratio(theme.warning_text, theme.warning_soft) >= 4.5
    assert _contrast_ratio(theme.on_danger, theme.danger) >= 4.5
    assert _contrast_ratio(theme.danger, theme.danger_soft) >= 4.5


def test_theme_exposes_consistent_shape_spacing_type_and_touch_tokens():
    theme = NativeTheme()
    assert theme.surface_container_lowest == theme.surface
    assert theme.surface_container_highest != theme.surface_container_lowest
    assert theme.radius_extra_large > theme.radius_large
    assert theme.radius_large > theme.radius_medium > theme.radius_small
    assert [theme.space_1, theme.space_2, theme.space_3, theme.space_4] == [4, 8, 12, 16]
    assert theme.control_height_medium == 40
    assert theme.minimum_touch_target == 48
    assert theme.type_title_large > theme.type_body_large
    assert theme.type_display_line_height == 56
    assert theme.type_h1_line_height == 44


def test_standard_layout_alignment_and_density_spacing_are_consistent():
    rules = NativeTheme().rules
    row, column = LayoutNode.row(), LayoutNode.column()
    assert row.main_align is MainAxisAlignment.START
    assert row.cross_align is Alignment.STRETCH
    assert column.main_align is MainAxisAlignment.START
    assert column.cross_align is Alignment.STRETCH
    assert [rules.space(n) for n in (1, 2, 3, 4)] == [4, 8, 12, 16]
    assert rules.control_height("small") == 32
    assert rules.control_height("medium") == 40
    assert rules.control_height("large") == 48
    assert [rules.icon_sm, rules.icon_md, rules.icon_lg, rules.icon_xl] == [16, 20, 24, 32]


def test_layout_rules_expose_token_roles_and_component_contract_metrics():
    rules = NativeTheme().rules

    assert rules.type_role("body") == (16, 24)
    assert rules.type_role("body-lg") == (18, 28)
    assert rules.icon_button_target() == 48
    assert rules.row_height() == 48
    assert rules.row_height(compact=True) == 32
    assert rules.radius_none == 4
    assert (rules.radius_xs, rules.radius_sm, rules.radius_md, rules.radius_lg, rules.radius_xl) == (
        4, 8, 12, 16, 28
    )
    assert rules.radius_xs < rules.radius_sm

    with pytest.raises(ValueError, match="unknown type role"):
        rules.type_role("headline")


def test_grid_snapping_uses_half_up_rounding_and_density_grid():
    from yuktara_ui.design_rules import LayoutRules, snap_to_grid

    assert snap_to_grid(2) == 4
    assert snap_to_grid(6) == 8
    assert [LayoutRules(density=density).space(1) for density in (
        "compact", "regular", "spacious"
    )] == [4, 4, 4]
    assert LayoutRules(density="spacious").space(2) == 12


def test_breakpoint_content_caps_and_inset_radius_helpers():
    from yuktara_ui.design_rules import LayoutRules, nested_radius_for_insets

    rules = LayoutRules()
    assert [rules.breakpoint(width) for width in (599, 600, 905, 1240, 1600)] == [
        "xs", "sm", "md", "lg", "xl"
    ]
    assert rules.max_content_width(1000) is None
    assert rules.max_content_width(1300) == 1200
    assert rules.max_content_width(1800) == 1440
    assert nested_radius_for_insets(8, 16, 4, 12) == 12
    with pytest.raises(ValueError, match="at least one inset"):
        nested_radius_for_insets(8)


def test_default_motion_and_feedback_use_canonical_tokens():
    class Target:
        value = 0.0

    target = Target()
    manager = AnimationManager()
    manager.animate(target, "value", 100, duration_ms=100)
    manager.advance_time(50)
    assert target.value == pytest.approx(87.5)
    assert Toast("Saved").duration_ms == 5000


def test_common_controls_share_type_surface_and_table_metrics():
    theme = NativeTheme()
    field = TextField(theme=theme).build()
    dropdown = Dropdown(("One", "Two"), theme=theme).build()
    table = Table(
        rows=(("Ada", "Engineer"),),
        headers=("Name", "Role"),
        theme=theme,
    ).build()

    assert field.font_size == 15
    assert field.height == theme.control_height_medium
    assert dropdown.children[0].min_height == theme.minimum_touch_target
    assert [row.min_height for row in table.children] == [
        theme.control_height_large,
        theme.control_height_large,
    ]


def test_common_interactive_controls_layout_to_48px_touch_targets():
    from yuktara_ui import Checkbox, IconButton, SearchBar, Switch
    from yuktara_ui.native.layout import LayoutEngine, Rect

    theme = NativeTheme()
    controls = (
        Button("Save", theme=theme).build(),
        IconButton("search", "Search", theme=theme).build(),
        Checkbox("Remember me", theme=theme).build(),
        Switch("Notifications", theme=theme).build().children[0],
        TextField(theme=theme).build(),
        SearchBar(theme=theme).build(),
        Dropdown(("One", "Two"), theme=theme).build().children[0],
    )
    for control in controls:
        LayoutEngine().layout(control, Rect(0, 0, 400, 100))
        assert control.bounds.height >= theme.minimum_touch_target


def test_scrim_tokens_preserve_the_intended_alpha_channel():
    from yuktara_ui._generated_design_tokens import (
        TOKEN_COLOR_DARK_SCRIM,
        TOKEN_COLOR_LIGHT_SCRIM,
    )

    assert TOKEN_COLOR_LIGHT_SCRIM == 0x66000000
    assert TOKEN_COLOR_DARK_SCRIM == 0x99000000


@pytest.mark.parametrize(
    ("role", "size", "line_height"),
    [
        ("display", 48, 56),
        ("headline", 36, 44),
        ("title", 28, 36),
        ("h3", 22, 30),
        ("h4", 18, 26),
        ("body", 16, 24),
        ("label", 14, 20),
        ("caption", 12, 16),
    ],
)
def test_label_roles_use_guideline_type_scale_and_line_height(role, size, line_height):
    node = Label("Typography sample", role=role).build()
    assert node.font_size == size
    assert node.text_line_height == line_height


def test_generated_design_tokens_match_the_dtcg_source():
    from pathlib import Path
    from tools.generate_design_tokens import generate

    generated_file = Path(__file__).parents[2] / "yuktara_ui" / "_generated_design_tokens.py"
    before = generated_file.read_text(encoding="utf-8")
    generate()
    assert generated_file.read_text(encoding="utf-8") == before


def test_shared_shape_tokens_follow_the_soft_rounded_radius_scale():
    theme = NativeTheme()
    radii = (
        theme.radius_extra_small,
        theme.radius_small,
        theme.radius_medium,
        theme.radius_large,
        theme.radius_extra_large,
    )
    assert radii == (4, 8, 12, 16, 28)
    assert theme.radius_2xl == 48
    assert theme.radius_pill > theme.radius_extra_large


def test_button_horizontal_padding_uses_golden_control_proportion():
    theme = NativeTheme()
    node = Button("Continue", theme=theme).build()
    assert node.padding.top == node.padding.bottom == 10
    assert node.padding.left == node.padding.right == theme.rules.space(4)


@pytest.mark.parametrize("variant", sorted(Button.VARIANTS))
def test_button_variants_share_accessibility_and_minimum_control_metrics(variant):
    theme = NativeTheme()
    node = Button("Continue", variant=variant, theme=theme).build()
    assert node.accessibility_role == "button"
    assert node.accessibility_label == "Continue"
    assert node.min_height == theme.minimum_touch_target
    assert node.on_pointer_enter is not None
    assert node.on_pointer_down is not None
    assert node.radius == NativeTheme().radius_medium


def test_button_has_distinct_hover_pressed_and_keyboard_focus_visual_states():
    theme = NativeTheme()
    node = Button("Save", theme=theme).build()
    resting = node.background
    node.on_pointer_enter(None)
    hovered = node.background
    assert hovered != resting
    node.on_pointer_down(None)
    pressed = node.background
    assert pressed != hovered
    assert node.on_focus is None
    assert node.focus_ring_color == theme.focus
    assert node.focus_ring_width == 2
    node.on_pointer_up(None)
    node.on_pointer_leave(None)
    assert node.background == resting
    assert node.border_color is None


def test_disabled_button_does_not_install_interaction_handlers():
    node = Button("Unavailable", disabled=True).build()
    assert node.on_click is None
    assert node.on_pointer_enter is None
    assert node.on_pointer_down is None
    assert node.on_focus is None
    assert node.accessibility_disabled is True


def test_icon_button_has_accessible_name_and_consistent_square_target():
    theme = NativeTheme()
    node = IconButton("＋", "Create item", theme=theme).build()
    assert node.text is None
    assert callable(node.paint_callback)
    assert node.accessibility_role == "button"
    assert node.accessibility_label == "Create item"
    assert node.width == theme.minimum_touch_target
    assert node.min_width == theme.minimum_touch_target
    assert node.min_height == theme.minimum_touch_target
    assert node.radius == theme.radius_large
    assert node.on_pointer_enter is not None
    node.bounds = type(node.bounds)(0, 0, node.width, node.height)
    calls = []

    class Renderer:
        def draw_svg(self, *args, **kwargs):
            calls.append((args, kwargs))

    node.paint_callback(Renderer(), node)
    assert calls[0][0][3:5] == (node.width / 2, node.height / 2)


def test_icon_button_requires_accessible_label_and_valid_variant():
    with pytest.raises(ValueError, match="accessible name"):
        IconButton("⚙", "")
    with pytest.raises(ValueError, match="variant"):
        IconButton("⚙", "Settings", variant="neon")


def test_surface_variants_use_semantic_container_roles():
    theme = NativeTheme()
    low = Surface(variant="low", theme=theme).build()
    high = Surface(variant="high", theme=theme).build()
    outlined = Surface(variant="outlined", theme=theme).build()
    assert low.background == theme.surface_container_low
    assert high.background == theme.surface_container_high
    assert outlined.background == theme.surface
    assert outlined.border_color == theme.outline_variant
    assert outlined.border_width == 1
    assert low.radius == theme.radius_small + theme.space_4
    assert outlined.radius == 24
    assert low.accessibility_role == "group"
    glass = Surface(variant="glass", theme=theme).build()
    assert glass.background == theme.glass_surface
    assert glass.border_color == theme.glass_border
    assert glass.radius == theme.radius_2xl + theme.space_4
    assert glass.border_width == 1.5
    assert glass.backdrop_blur > 0


@pytest.mark.parametrize(("inner", "inset"), [(4, 8), (8, 16), (0, 0)])
def test_nested_radius_adds_the_surface_inset(inner, inset):
    from yuktara_ui import nested_radius

    assert nested_radius(inner, inset) == inner + inset


@pytest.mark.parametrize(("inner", "inset"), [(-1, 0), (0, -1), (float("inf"), 1)])
def test_nested_radius_rejects_invalid_dimensions(inner, inset):
    from yuktara_ui import nested_radius

    with pytest.raises(ValueError):
        nested_radius(inner, inset)


def test_card_uses_the_smallest_inset_for_asymmetric_nested_corners():
    from yuktara_ui import Card, Insets

    theme = NativeTheme()
    card = Card(
        padding=Insets(top=16, right=8, bottom=12, left=24),
        theme=theme,
    ).build()

    assert card.radius == 24


def test_skia_renderer_draws_rounded_linear_gradient():
    from yuktara_ui.native.rendering.renderer import SkiaRenderer

    calls = []

    class Paint:
        def __init__(self, **_kwargs):
            pass

        def setShader(self, shader):
            self.shader = shader

    class Rect:
        def __init__(self, x, y, width, height):
            self.x, self.y, self.w, self.h = x, y, width, height
        @staticmethod
        def MakeXYWH(*args):
            return Rect(*args)
        def width(self): return self.w
        def height(self): return self.h
        def left(self): return self.x
        def top(self): return self.y
        def right(self): return self.x + self.w
        def bottom(self): return self.y + self.h

    class Path:
        def __init__(self): self.points = []
        def moveTo(self, x, y): self.points.append((x, y))
        def lineTo(self, x, y): self.points.append((x, y))
        def cubicTo(self, x1, y1, x2, y2, x3, y3):
            self.points.extend(((x1, y1), (x2, y2), (x3, y3)))
        def close(self): pass

    class RRect:
        @staticmethod
        def MakeRectXY(rect, rx, ry):
            return rect, rx, ry

    class Point:
        def __init__(self, x, y):
            self.x, self.y = x, y

    class GradientShader:
        @staticmethod
        def MakeLinear(points, colors, positions, tile_mode):
            result = (points, colors, positions, tile_mode)
            calls.append(("gradient", result))
            return result

    class Canvas:
        def drawPath(self, path, paint):
            calls.append(("superellipse", path.points, paint.shader))

    class FakeSkia:
        class TileMode:
            kClamp = "clamp"

    FakeSkia.Paint = Paint
    FakeSkia.Rect = Rect
    FakeSkia.Path = Path
    FakeSkia.RRect = RRect
    FakeSkia.Point = Point
    FakeSkia.GradientShader = GradientShader

    renderer = object.__new__(SkiaRenderer)
    renderer._skia = FakeSkia
    renderer._canvas = Canvas()
    renderer.draw_linear_gradient_rect(
        10, 20, 100, 8, (0xCC00AFA0, 0xCC477CF5, 0xCC8A5CF6), radius=4,
    )
    assert calls[0][0] == "gradient"
    assert calls[0][1][1] == [0xCC00AFA0, 0xCC477CF5, 0xCC8A5CF6]
    assert calls[1][0] == "superellipse"
    assert calls[1][1][0] == pytest.approx((106, 20))
    assert len(calls[1][1]) == 40
    assert calls[1][2] == calls[0][1]


def test_skia_renderer_draws_rounded_radial_gradient():
    from yuktara_ui.native.rendering.renderer import SkiaRenderer

    calls = []

    class Paint:
        def __init__(self, **_kwargs):
            pass

        def setShader(self, shader):
            self.shader = shader

    class Rect:
        def __init__(self, x, y, width, height):
            self.x, self.y, self.w, self.h = x, y, width, height

        @staticmethod
        def MakeXYWH(*args):
            return Rect(*args)

        def width(self):
            return self.w

        def height(self):
            return self.h

        def left(self):
            return self.x

        def top(self):
            return self.y

        def right(self):
            return self.x + self.w

        def bottom(self):
            return self.y + self.h

    class Path:
        def __init__(self):
            self.points = []

        def moveTo(self, x, y):
            self.points.append((x, y))

        def lineTo(self, x, y):
            self.points.append((x, y))

        def cubicTo(self, x1, y1, x2, y2, x3, y3):
            self.points.extend(((x1, y1), (x2, y2), (x3, y3)))

        def close(self):
            pass

    class Point:
        def __init__(self, x, y):
            self.x, self.y = x, y

    class GradientShader:
        @staticmethod
        def MakeRadial(center, radius, colors, positions, tile_mode):
            result = (center, radius, colors, positions, tile_mode)
            calls.append(("gradient", result))
            return result

    class Canvas:
        def drawPath(self, path, paint):
            calls.append(("superellipse", path.points, paint.shader))

    class FakeSkia:
        class TileMode:
            kClamp = "clamp"

    FakeSkia.Paint = Paint
    FakeSkia.Rect = Rect
    FakeSkia.Path = Path
    FakeSkia.Point = Point
    FakeSkia.GradientShader = GradientShader

    renderer = object.__new__(SkiaRenderer)
    renderer._skia = FakeSkia
    renderer._canvas = Canvas()
    colors = (0x8800AFA0, 0x20477CF5, 0x008A5CF6)
    renderer.draw_radial_gradient_rect(10, 20, 100, 80, 50, 60, 120, colors, radius=8)
    assert calls[0][0] == "gradient"
    assert calls[0][1][2] == list(colors)
    assert calls[1][0] == "superellipse"
    assert calls[1][1][0] == pytest.approx((97.2, 20))
    assert len(calls[1][1]) == 40
    assert calls[1][2] == calls[0][1]


def test_surface_rejects_invalid_variant_and_negative_padding():
    with pytest.raises(ValueError, match="variant"):
        Surface(variant="unsupported")
    with pytest.raises(ValueError, match="padding"):
        Surface(padding=-1)


@pytest.mark.parametrize("variant,background,bordered", [
    ("outlined", "surface", True),
    ("filled", "surface_container_low", False),
    ("flat", "surface", False),
    ("elevated", "surface_container_high", False),
    ("glass", "glass_surface", True),
])
def test_card_variants_use_shared_surface_and_shape_tokens(variant, background, bordered):
    from yuktara_ui.native import Card
    theme = NativeTheme()
    node = Card(variant=variant, theme=theme).build()
    assert node.background == getattr(theme, background)
    expected_radius = 28 if variant == "glass" else 24
    assert node.radius == expected_radius
    assert node.border_width == (
        1.5 if variant == "glass" else 1 if bordered else 0
    )
    if variant == "glass":
        assert node.backdrop_blur > 0
    assert node.accessibility_role == "group"
    assert node.paint_callback is None


def test_card_legacy_bordered_flag_remains_compatible():
    from yuktara_ui.native import Card
    theme = NativeTheme()
    outlined = Card(theme=theme).build()
    flat = Card(bordered=False, theme=theme).build()
    assert outlined.border_color == theme.border
    assert outlined.border_width == 1
    assert outlined.radius == 24
    assert flat.border_color is None
    assert flat.border_width == 0


def test_card_outline_paints_above_children_without_changing_content_insets():
    from yuktara_ui.native import Card
    from yuktara_ui.native.layout import LayoutEngine, LayoutNode, Rect
    from yuktara_ui.native.rendering import LayoutTreePainter

    theme = NativeTheme()
    card = Card(
        children=(LayoutNode.box(background=0xFFFFFFFF),),
        padding=0,
        theme=theme,
    ).build()
    LayoutEngine().layout(card, Rect(0, 0, 200, 100))
    from unittest.mock import MagicMock
    renderer = MagicMock()

    LayoutTreePainter(renderer).paint(card)

    assert card.padding.left == card.padding.right == 0
    assert renderer.mock_calls[-1][0] == "draw_stroke_rect"
    assert renderer.draw_stroke_rect.call_args.kwargs["stroke_width"] == card.border_width
    assert renderer.draw_stroke_rect.call_args.kwargs["radius"] == max(
        0, card.radius - card.border_width / 2
    )


@pytest.mark.parametrize("kwargs,match", [
    ({"variant": "unsupported"}, "variant"),
    ({"spacing": -1}, "spacing"),
    ({"padding": -1}, "padding"),
    ({"radius": -1}, "radius"),
    ({"bordered": "yes"}, "bordered"),
])
def test_card_rejects_invalid_configuration(kwargs, match):
    from yuktara_ui.native import Card
    with pytest.raises((ValueError, TypeError), match=match):
        Card(**kwargs)
