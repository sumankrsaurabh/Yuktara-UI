from __future__ import annotations

import pytest

from yuktara_ui.native import NativeTheme
from yuktara_ui.native.colors import (
    CONTRAST_PAIRS,
    Color,
    ColorTheme,
    apply_state_layer,
    audit_contrast,
    colors_for_scheme,
    contrast_failures,
    contrast_ratio,
    fallback_argb,
    resolve_scheme,
)

SCHEMES = ["light", "dark", "light-high-contrast", "dark-high-contrast"]


def test_color_parses_hex_with_trailing_alpha_and_round_trips():
    c = Color.from_hex("#4A78D066")
    assert (c.r, c.g, c.b, c.a) == (0x4A, 0x78, 0xD0, 0x66)
    assert c.to_hex() == "#4A78D066"
    assert c.to_argb() == 0x664A78D0
    assert Color.from_hex("#FFFFFF").to_hex() == "#FFFFFF"
    for bad in ("red", "#12345", "#GGGGGG"):
        with pytest.raises(ValueError):
            Color.from_hex(bad)
    with pytest.raises(ValueError):
        Color(256, 0, 0)


def test_contrast_ratio_matches_wcag_reference_values():
    black, white = Color(0, 0, 0), Color(255, 255, 255)
    assert contrast_ratio(black, white) == pytest.approx(21.0)
    assert contrast_ratio(white, white) == pytest.approx(1.0)
    assert contrast_ratio(Color.from_hex("#767676"), white) == pytest.approx(4.54, abs=0.01)


def test_translucent_colors_composite_over_the_backdrop():
    half = Color(0, 0, 0, 128).over(Color(255, 255, 255))
    assert half.a == 255 and 120 <= half.r <= 135
    assert Color(255, 255, 255).with_alpha(0.0).a == 0


@pytest.mark.parametrize("scheme", SCHEMES)
def test_every_scheme_passes_the_wcag_contrast_audit(scheme):
    failures = contrast_failures(colors_for_scheme(scheme))
    assert failures == [], [(f.foreground, f.background, round(f.ratio, 2)) for f in failures]


def test_audit_covers_every_pair_and_reports_failures():
    colors = colors_for_scheme("light")
    assert len(audit_contrast(colors)) == len(CONTRAST_PAIRS)
    bad = colors.__class__(**{**colors.__dict__, "muted": colors.surface})
    assert any(r.foreground == "muted" for r in contrast_failures(bad))


def test_decorative_border_is_not_a_control_boundary():
    colors = colors_for_scheme("light")
    assert contrast_ratio(colors.border, colors.surface) < 3.0
    assert contrast_ratio(colors.outline, colors.surface) >= 3.0
    assert colors.input_outline() == colors.outline


def test_high_contrast_schemes_are_stronger_than_their_base():
    for base, hc in (("light", "light-high-contrast"), ("dark", "dark-high-contrast")):
        b, h = colors_for_scheme(base), colors_for_scheme(hc)
        assert contrast_ratio(h.foreground, h.background) >= 15
        assert contrast_ratio(h.outline, h.surface) > contrast_ratio(b.outline, b.surface)
        assert contrast_ratio(h.muted, h.background) >= 7


def test_resolve_scheme_combines_appearance_and_os_settings():
    assert resolve_scheme("system", system_dark=True) == "dark"
    assert resolve_scheme("system") == "light"
    assert resolve_scheme("light", system_dark=True) == "light"
    assert resolve_scheme("dark", high_contrast=True) == "dark-high-contrast"
    with pytest.raises(ValueError):
        resolve_scheme("sepia")
    with pytest.raises(ValueError):
        colors_for_scheme("neon")


def test_intents_and_state_layers():
    c = colors_for_scheme("light")
    assert c.intent("warning").text == c.warning_text
    assert c.intent("danger").fill == c.danger
    with pytest.raises(ValueError):
        c.intent("brand")
    hover = apply_state_layer(c.primary, c.on_primary, "hover")
    pressed = apply_state_layer(c.primary, c.on_primary, "pressed")
    assert len({c.primary, hover, pressed}) == 3
    with pytest.raises(ValueError):
        apply_state_layer(c.primary, c.on_primary, "visited")


def test_elevation_uses_tint_in_dark_and_shadow_in_light():
    light, dark = ColorTheme.for_scheme("light"), ColorTheme.for_scheme("dark")
    assert light.elevation_style(0)[1] == 0 and light.elevation_style(3)[1] == 6
    assert dark.elevation_style(3)[1] == 0
    assert dark.elevation_style(1)[0] != dark.elevation_style(4)[0]
    with pytest.raises(ValueError):
        light.elevation_style(5)


def test_native_theme_is_built_from_the_same_tokens_for_every_scheme():
    for scheme in SCHEMES:
        theme, colors = NativeTheme.for_scheme(scheme), colors_for_scheme(scheme)
        assert theme.scheme == scheme and theme.name == f"yuktara-teal-{scheme}"
        assert theme.primary == colors.primary.to_argb()
        assert theme.on_surface == theme.foreground == colors.foreground.to_argb()
        assert theme.focus == colors.focus.to_argb()
    assert NativeTheme() == NativeTheme.for_scheme("light")
    assert NativeTheme.dark().is_dark and not NativeTheme().is_dark
    assert NativeTheme.resolve("system", system_dark=True, high_contrast=True).scheme == "dark-high-contrast"
    assert NativeTheme.high_contrast().scheme == "light-high-contrast"


def test_native_theme_metrics_follow_the_guidelines():
    t = NativeTheme()
    assert (t.radius_small, t.radius_medium, t.radius_large) == (8, 12, 16)
    assert t.elevation_4 == 10 and t.toast_duration_ms == 5000
    assert t.motion_base_ms == 250 and t.easing_standard == "ease_out_cubic"
    assert min(t.type_body_small, t.type_label_small, t.type_label_medium) >= 12
    assert NativeTheme.type_role("h1") == (36, 44)
    with pytest.raises(ValueError):
        NativeTheme.type_role("giant")


def test_fallback_colors_come_from_the_light_token_palette():
    assert fallback_argb("foreground") == NativeTheme().foreground
    assert fallback_argb("muted", 0.5) >> 24 in (0x7F, 0x80)

@pytest.mark.parametrize("palette", ["teal", "blue"])
@pytest.mark.parametrize("scheme", ["light", "dark", "light-high-contrast", "dark-high-contrast"])
def test_brand_palettes_pass_wcag_contrast_audit(palette, scheme):
    theme = ColorTheme.for_palette(palette, scheme)
    assert theme.palette == palette
    assert theme.scheme == scheme
    assert contrast_failures(theme.colors) == []
    native = theme.to_native_theme()
    assert native.primary == theme.colors.primary.to_argb()
    assert native.name == f"yuktara-{palette}-{scheme}"


def test_native_theme_exposes_brand_palette_factory():
    teal = NativeTheme.for_palette("teal", "light")
    blue = NativeTheme.for_palette("blue", "dark")
    assert teal.name == "yuktara-teal-light"
    assert blue.name == "yuktara-blue-dark"
    assert teal.primary != blue.primary
    with pytest.raises(ValueError):
        ColorTheme.for_palette("purple")


def test_elevation_shadow_tokens_follow_formula_and_validate_levels():
    from yuktara_ui.native import elevation_shadow

    expected_blurs = (0, 1, 3, 6, 10)
    for level, blur in enumerate(expected_blurs):
        shadow = elevation_shadow(level)
        assert shadow.blur == blur
        assert shadow.offset_y == blur / 4
        assert shadow.spread == 0
        assert shadow.opacity == (0 if level == 0 else 0.08 + 0.02 * level)
    assert elevation_shadow(4, dark=True).opacity == pytest.approx(0.20)
    with pytest.raises(ValueError, match="0 to 4"):
        elevation_shadow(5)
    with pytest.raises(TypeError, match="dark"):
        elevation_shadow(1, dark=1)

