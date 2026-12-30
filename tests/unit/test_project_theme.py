from pathlib import Path

from backends.fonts import FontResolver
from core.colors import ColorTheme, colors_for_scheme
from yuktara.theme import (
    DARK_COLORS, FONT_FAMILY, LIGHT_COLORS, SHAPES, TYPOGRAPHY, FontConfig, NativeTheme, Shapes,
)
from yuktara.ui import Button, Text


def test_project_settings_reach_theme_and_controls():
    for theme, colors in ((NativeTheme.light(), LIGHT_COLORS), (NativeTheme.dark(), DARK_COLORS)):
        scheme = theme.scheme
        assert theme.primary == theme.focus == colors.primary
        assert NativeTheme.resolve(scheme).primary == colors_for_scheme(scheme).primary.to_argb() == colors.primary
        assert Button(lambda: None, "Save", theme=theme).background == colors.primary
        text = Text("Body", role="body", theme=theme)
        assert text.font_family == theme.font.family == FONT_FAMILY
        assert (text.font_size, text.text_line_height) == tuple(float(v[:-2]) for v in TYPOGRAPHY["body"])
        assert Shapes.large.radius == theme.radius_large == float(SHAPES["lg"][:-2])
        assert theme.with_overrides(primary=0xFF123456).primary == 0xFF123456
        overline = Text("Status", role="overline", theme=theme.with_overrides(
            type_overline=13, type_overline_line_height=19,
        ))
        assert (overline.font_size, overline.text_line_height) == (13, 19)
        palette = ColorTheme.for_scheme(scheme)
        assert ColorTheme.from_json(palette.to_json()) == palette


def test_inter_weight_files_are_bundled():
    for weight, style in (("normal", "Regular"), ("medium", "Medium"), ("semibold", "SemiBold"), ("bold", "Bold")):
        path = FontResolver().font_path_for_family("Inter", FontConfig(family="Inter", weight=weight))
        assert path and Path(path).name == f"Inter-{style}.ttf"
