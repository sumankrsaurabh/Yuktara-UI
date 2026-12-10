"""Pixel-level regression tests for the native Skia CPU renderer.

These tests are run by the dedicated Skia visual workflow, not the dependency-free
cross-platform unit-test matrix.
"""
from __future__ import annotations

from io import BytesIO

import pytest

skia = pytest.importorskip("skia")
Image = pytest.importorskip("PIL.Image")

from yuktara_ui.native import Alert, Button, Card, Checkbox, Dialog, Dropdown, LayoutEngine, NativeTheme, Popover, ProgressBar, RadioGroup, Rect, SegmentedControl, Slider, Switch, TextField, Toast, Tooltip
from yuktara_ui.native.layout import LayoutNode
from yuktara_ui.native.rendering import LayoutTreePainter
from yuktara_ui.native.rendering.renderer import RenderSize, SkiaRenderer


PALETTES = ("teal", "blue")
SCHEMES = ("light", "dark", "light-high-contrast", "dark-high-contrast")


def _rgba(argb: int) -> tuple[int, int, int, int]:
    return (
        (argb >> 16) & 0xFF,
        (argb >> 8) & 0xFF,
        argb & 0xFF,
        (argb >> 24) & 0xFF,
    )


def _render(root: LayoutNode, theme: NativeTheme, size=(160, 64)):
    renderer = SkiaRenderer(RenderSize(*size))
    LayoutEngine().layout(root, Rect(0, 0, *size))
    LayoutTreePainter(renderer, default_text_color=theme.foreground).paint(
        root, clear_color=theme.background
    )
    png = renderer.to_png_bytes()
    rendered = Image.open(BytesIO(png)).convert("RGBA")
    renderer.release_gpu()
    return rendered


@pytest.mark.parametrize("palette", PALETTES)
@pytest.mark.parametrize("scheme", SCHEMES)
def test_skia_rasterizes_theme_surface_and_primary_component_pixels(palette, scheme):
    theme = NativeTheme.for_palette(palette, scheme)
    root = LayoutNode(
        kind="box",
        background=theme.surface,
        children=[
            LayoutNode(
                kind="box",
                width=24,
                height=24,
                background=theme.primary,
            )
        ],
    )
    rendered = _render(root, theme, size=(64, 64))

    assert rendered.size == (64, 64)
    assert rendered.getpixel((12, 12)) == _rgba(theme.primary)
    assert rendered.getpixel((48, 48)) == _rgba(theme.surface)


@pytest.mark.parametrize("palette", PALETTES)
@pytest.mark.parametrize("scheme", SCHEMES)
def test_skia_rasterizes_real_primary_button_fill(palette, scheme):
    """Verify the actual Button widget's fill reaches the CPU raster output."""
    theme = NativeTheme.for_palette(palette, scheme)
    button = Button("Continue", variant="primary", theme=theme).build()
    rendered = _render(button, theme)

    assert button.background == theme.primary
    sample_x = max(1, min(6, int(button.background_bounds.width * 0.1)))
    sample_y = int(button.background_bounds.y + button.background_bounds.height / 2)
    assert rendered.getpixel((sample_x, sample_y)) == _rgba(theme.primary)


@pytest.mark.parametrize("palette", PALETTES)
@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize(
    ("variant", "color_role"),
    (
        ("filled", "surface_container_low"),
        ("elevated", "surface_container_high"),
        ("outlined", "surface"),
    ),
)
def test_skia_rasterizes_real_card_surface_variants(palette, scheme, variant, color_role):
    """Check semantic card fills from real widget construction through Skia."""
    theme = NativeTheme.for_palette(palette, scheme)
    card = Card((), variant=variant, theme=theme).build()
    rendered = _render(card, theme)

    expected_color = getattr(theme, color_role)
    assert card.background == expected_color
    assert rendered.getpixel((16, 32)) == _rgba(expected_color)


@pytest.mark.parametrize("palette", PALETTES)
@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize(
    ("disabled", "color_role"),
    ((False, "surface_container_lowest"), (True, "disabled_surface")),
)
def test_skia_rasterizes_real_text_field_surface(palette, scheme, disabled, color_role):
    """Verify enabled and disabled TextField fills in actual CPU raster output."""
    theme = NativeTheme.for_palette(palette, scheme)
    field = TextField(
        value="Yuktara UI",
        placeholder="Project name",
        width=140,
        height=48,
        disabled=disabled,
        theme=theme,
    )
    node = field.build()
    rendered = _render(node, theme)

    expected_color = getattr(theme, color_role)
    assert node.background == expected_color
    # The inset sample avoids the border, rounded corners, and text glyphs.
    assert rendered.getpixel((8, 24)) == _rgba(expected_color)


@pytest.mark.parametrize("palette", PALETTES)
@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize(
    ("checked", "color_role"),
    ((False, "surface"), (True, "primary")),
)
def test_skia_rasterizes_real_checkbox_indicator(palette, scheme, checked, color_role):
    """Verify unchecked and checked Checkbox fills from widget through Skia."""
    theme = NativeTheme.for_palette(palette, scheme)
    checkbox = Checkbox("Enable feature", checked=checked, theme=theme)
    node = checkbox.build()
    rendered = _render(node, theme)

    indicator = node.children[0]
    expected_color = getattr(theme, color_role)
    # Sample away from the rounded edge and the check glyph.
    sample_x = int(indicator.bounds.x + (4 if checked else 10))
    sample_y = int(indicator.bounds.y + (4 if checked else 10))
    assert rendered.getpixel((sample_x, sample_y)) == _rgba(expected_color)


@pytest.mark.parametrize("palette", PALETTES)
@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize(
    ("checked", "color_role", "sample_offset"),
    ((False, "border", 36), (True, "primary", 6)),
)
def test_skia_rasterizes_real_switch_track(palette, scheme, checked, color_role, sample_offset):
    """Verify the actual Switch track's on/off color reaches Skia CPU pixels."""
    theme = NativeTheme.for_palette(palette, scheme)
    switch = Switch("Enable feature", checked=checked, theme=theme)
    root = switch.build()
    track = root.children[0].children[0]
    rendered = _render(root, theme)

    expected_color = getattr(theme, color_role)
    sample_x = int(track.bounds.x + sample_offset)
    sample_y = int(track.bounds.y + track.bounds.height / 2)
    assert rendered.getpixel((sample_x, sample_y)) == _rgba(expected_color)


@pytest.mark.parametrize("palette", PALETTES)
@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize(
    ("value", "expected_role"),
    (("Option A", "primary"), ("Option B", "background")),
)
def test_skia_rasterizes_real_radio_group_selection(palette, scheme, value, expected_role):
    """Verify selected and unselected RadioGroup centers in Skia CPU pixels."""
    theme = NativeTheme.for_palette(palette, scheme)
    group = RadioGroup(("Option A", "Option B"), value=value, theme=theme)
    root = group.build()
    indicator = root.children[0].children[0]
    rendered = _render(root, theme, size=(160, 100))

    expected_color = getattr(theme, expected_role)
    sample_x = int(indicator.bounds.x + indicator.bounds.width / 2)
    sample_y = int(indicator.bounds.y + indicator.bounds.height / 2)
    assert rendered.getpixel((sample_x, sample_y)) == _rgba(expected_color)


@pytest.mark.parametrize("palette", PALETTES)
@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize(
    ("value", "option", "color_role"),
    (("A", "A", "surface"), ("A", "B", "surface_container")),
)
def test_skia_rasterizes_real_segmented_control_surfaces(palette, scheme, value, option, color_role):
    """Verify selected and unselected segment fills reach Skia CPU pixels."""
    theme = NativeTheme.for_palette(palette, scheme)
    control = SegmentedControl(("A", "B"), value=value, theme=theme)
    root = control.build()
    segment = control._nodes[option]
    rendered = _render(root, theme, size=(160, 64))

    expected_color = getattr(theme, color_role)
    assert segment.background == expected_color
    # Sample inside the segment's padded background, away from its label glyph.
    sample_x = int(segment.bounds.x + 4)
    sample_y = int(segment.bounds.y + segment.bounds.height / 2)
    assert rendered.getpixel((sample_x, sample_y)) == _rgba(expected_color)


@pytest.mark.parametrize("palette", PALETTES)
@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize(
    ("disabled", "active_role"),
    ((False, "primary"), (True, "disabled_text")),
)
def test_skia_rasterizes_real_slider_track_and_active_fill(palette, scheme, disabled, active_role):
    """Verify Slider active and inactive track pixels in the real Skia CPU path."""
    theme = NativeTheme.for_palette(palette, scheme)
    slider = Slider(value=50, minimum=0, maximum=100, width=140, disabled=disabled, theme=theme)
    root = slider.build()
    rendered = _render(root, theme, size=(160, 64))

    center_y = int(root.bounds.y + root.bounds.height / 2)
    # These points are on either side of the thumb and away from rounded endpoints.
    assert rendered.getpixel((30, center_y)) == _rgba(getattr(theme, active_role))
    assert rendered.getpixel((110, center_y)) == _rgba(theme.border)


@pytest.mark.parametrize("palette", PALETTES)
@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize(
    ("disabled", "color_role"),
    ((False, "surface_container_lowest"), (True, "disabled_surface")),
)
def test_skia_rasterizes_real_dropdown_header_surface(palette, scheme, disabled, color_role):
    """Verify enabled and disabled Dropdown header surfaces in Skia CPU pixels."""
    theme = NativeTheme.for_palette(palette, scheme)
    dropdown = Dropdown(
        ("Option A", "Option B"),
        value="Option A",
        width=140,
        disabled=disabled,
        theme=theme,
    )
    root = dropdown.build()
    rendered = _render(root, theme, size=(160, 80))

    expected_color = getattr(theme, color_role)
    assert dropdown._header.background == expected_color
    sample_x = int(dropdown._header.bounds.x + 8)
    sample_y = int(dropdown._header.bounds.y + dropdown._header.bounds.height / 2)
    assert rendered.getpixel((sample_x, sample_y)) == _rgba(expected_color)


@pytest.mark.parametrize("palette", PALETTES)
@pytest.mark.parametrize("scheme", SCHEMES)
def test_skia_rasterizes_real_dropdown_active_and_selected_options(palette, scheme):
    """Verify active, selected, and ordinary Dropdown option fills through Skia."""
    theme = NativeTheme.for_palette(palette, scheme)
    dropdown = Dropdown(
        ("Option A", "Option B", "Option C"),
        value="Option B",
        width=140,
        theme=theme,
    )
    root = dropdown.build()
    dropdown._set_open(True)
    options = root.children[1:]
    rendered = _render(root, theme, size=(160, 220))

    expected_roles = ("surface", "surface_container", "surface")
    for option, color_role in zip(options, expected_roles):
        expected = getattr(theme, color_role)
        assert option.background == expected
        sample_x = int(option.bounds.x + 8)
        sample_y = int(option.bounds.y + option.bounds.height / 2)
        assert rendered.getpixel((sample_x, sample_y)) == _rgba(expected)



@pytest.mark.parametrize("palette", PALETTES)
@pytest.mark.parametrize("scheme", SCHEMES)
def test_skia_rasterizes_real_dialog_surface(palette, scheme):
    """Verify the real Dialog surface reaches Skia CPU pixels."""
    theme = NativeTheme.for_palette(palette, scheme)
    dialog = Dialog("Confirm action", content="Continue with this operation?", width=140, theme=theme)
    root = dialog.build()
    rendered = _render(root, theme, size=(160, 180))

    assert root.background == theme.surface_container_low
    # Sample the right interior edge, clear of title/body text and rounded corners.
    assert rendered.getpixel((130, 100)) == _rgba(theme.surface_container_low)


@pytest.mark.parametrize("palette", PALETTES)
@pytest.mark.parametrize("scheme", SCHEMES)
def test_skia_rasterizes_real_popover_surface(palette, scheme):
    """Verify the real Popover surface reaches Skia CPU pixels."""
    theme = NativeTheme.for_palette(palette, scheme)
    popover = Popover("Popover content", width=140, theme=theme)
    root = popover.build()
    rendered = _render(root, theme, size=(160, 100))

    assert root.background == theme.surface_container
    # Sample inside the right padding, away from the text and rounded corners.
    assert rendered.getpixel((130, 48)) == _rgba(theme.surface_container)



@pytest.mark.parametrize("palette", PALETTES)
@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize(
    ("value", "expected_samples"),
    (
        (0, ((70, "surface_container_highest"),)),
        (50, ((35, "primary"), (105, "surface_container_highest"))),
        (100, ((70, "primary"),)),
    ),
)
def test_skia_rasterizes_real_progress_bar_fill_and_track(
    palette, scheme, value, expected_samples
):
    """Verify determinate ProgressBar fill and track pixels in Skia CPU output."""
    theme = NativeTheme.for_palette(palette, scheme)
    progress = ProgressBar(value=value, width=140, height=16, theme=theme)
    root = progress.build()
    rendered = _render(root, theme, size=(160, 48))

    # Sample the bar centerline, well inside each rendered segment.
    for sample_x, color_role in expected_samples:
        assert rendered.getpixel((sample_x, 8)) == _rgba(getattr(theme, color_role))



@pytest.mark.parametrize("palette", PALETTES)
@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize(
    ("variant", "color_role"),
    (
        ("info", "info_soft"),
        ("success", "success_soft"),
        ("warning", "warning_soft"),
        ("danger", "danger_soft"),
    ),
)
def test_skia_rasterizes_real_alert_semantic_surface(palette, scheme, variant, color_role):
    """Verify all semantic Alert surfaces reach the real Skia CPU raster output."""
    theme = NativeTheme.for_palette(palette, scheme)
    alert = Alert("A concise status message", title="Status", variant=variant, theme=theme)
    root = alert.build()
    rendered = _render(root, theme, size=(160, 96))

    expected_color = getattr(theme, color_role)
    assert root.background == expected_color
    # The far-right interior sample avoids the icon, text, border, and rounded corner.
    sample_x = int(root.bounds.right - max(10, root.radius + 3))
    sample_y = int(root.bounds.y + root.bounds.height / 2)
    assert rendered.getpixel((sample_x, sample_y)) == _rgba(expected_color)



@pytest.mark.parametrize("palette", PALETTES)
@pytest.mark.parametrize("scheme", SCHEMES)
def test_skia_rasterizes_real_tooltip_inverse_surface(palette, scheme):
    """Verify Tooltip inverse-surface styling reaches Skia CPU pixels."""
    theme = NativeTheme.for_palette(palette, scheme)
    tooltip = Tooltip("Tooltip sample", theme=theme)
    root = tooltip.build()
    rendered = _render(root, theme, size=(160, 64))

    assert root.background == theme.inverse_surface
    assert root.text_color == theme.inverse_on_surface
    # Sample the left interior padding: outside the text glyphs and clear of
    # the stroked border and rounded corners.
    sample_x = int(root.bounds.x + 3)
    sample_y = int(root.bounds.y + root.bounds.height / 2)
    assert rendered.getpixel((sample_x, sample_y)) == _rgba(theme.inverse_surface)


@pytest.mark.parametrize("palette", PALETTES)
@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize(
    ("variant", "border_role"),
    (
        ("info", "info"),
        ("success", "success"),
        ("warning", "warning"),
        ("danger", "danger"),
    ),
)
def test_skia_rasterizes_real_toast_surface_and_semantic_border(
    palette, scheme, variant, border_role
):
    """Verify Toast surface pixels and semantic border colors through Skia CPU rasterization."""
    theme = NativeTheme.for_palette(palette, scheme)
    toast = Toast("A concise notification", variant=variant, theme=theme)
    root = toast.build()
    rendered = _render(root, theme, size=(160, 64))

    assert root.background == theme.surface_container_high
    assert root.text_color == theme.foreground
    assert root.border_color == getattr(theme, border_role)
    assert root.border_width == 1.5
    # Sample the left interior padding, clear of the border and message glyphs.
    sample_x = int(root.bounds.x + 4)
    sample_y = int(root.bounds.y + root.bounds.height / 2)
    assert rendered.getpixel((sample_x, sample_y)) == _rgba(theme.surface_container_high)

@pytest.mark.parametrize("palette", PALETTES)
@pytest.mark.parametrize("scheme", SCHEMES)
def test_skia_rasterizes_yuktara_n5_superellipse_corner(palette, scheme):
    """The corner extent and exponent are shared design-math constants."""
    from yuktara_ui.native.design_math import N, SIGMA

    theme = NativeTheme.for_palette(palette, scheme)
    radius, width, height = 18, 48, 48
    extent = min(radius * (1 + SIGMA), min(width, height) / 2)
    assert N == 5
    assert extent == 24

    root = LayoutNode(
        kind="box", width=width, height=height,
        background=theme.primary, radius=radius,
    )
    rendered = _render(root, theme, size=(width, height))

    # The corner origin lies outside; (8, 8) lies safely inside the n=5 curve.
    assert rendered.getpixel((0, 0)) == _rgba(theme.background)
    assert rendered.getpixel((8, 8)) == _rgba(theme.primary)
    assert rendered.getpixel((24, 24)) == _rgba(theme.primary)


@pytest.mark.parametrize(
    ("scale", "stroke_width", "coordinate", "expected"),
    [
        (1.0, 1.0, 8.2, 8.5),
        (1.0, 2.0, 8.2, 8.0),
        (2.0, 1.0, 8.2, 8.0),
        (1.5, 1.0, 8.2, 8.0),
    ],
)
def test_skia_stroke_coordinate_uses_physical_pixel_parity(
    scale, stroke_width, coordinate, expected
):
    renderer = SkiaRenderer(RenderSize(32, 32, scale=scale))
    assert renderer._snap_stroke_coordinate(coordinate, stroke_width, "x") == pytest.approx(expected)
    assert renderer._snap_stroke_coordinate(coordinate, stroke_width, "y") == pytest.approx(expected)


def test_skia_stroke_alignment_accounts_for_letterbox_offset():
    renderer = SkiaRenderer(RenderSize(32, 32, scale=2.0, scale_y=1.0))
    snapped = renderer._snap_stroke_coordinate(8.2, 1.0, "x")
    physical_center = snapped * renderer.size.content_scale + renderer.size.content_offset_x
    assert physical_center == pytest.approx(round(physical_center - 0.5) + 0.5)


def test_skia_renders_layered_superellipse_shadow():
    renderer = SkiaRenderer(RenderSize(80, 60))
    renderer.clear(0xFFFFFFFF)
    renderer.draw_shadow_rect(20, 16, 40, 32, level=3, radius=12)
    rendered = Image.open(BytesIO(renderer.to_png_bytes())).convert("RGBA")
    shadow_pixels = [
        rendered.getpixel((x, y))
        for x in range(16, 64)
        for y in range(12, 54)
        if rendered.getpixel((x, y)) != (255, 255, 255, 255)
    ]
    assert shadow_pixels
    assert all(red == green == blue for red, green, blue, alpha in shadow_pixels)
    assert all(alpha == 255 for red, green, blue, alpha in shadow_pixels)
