import pytest

from yuktara_ui import (
    Color,
    ColorTheme,
    NativeTheme,
    apply_state_layer,
    audit_contrast,
    colors_for_scheme,
    contrast_failures,
    contrast_ratio,
    resolve_scheme,
    tonal_palette,
)


def test_color_hex_argb_alpha_and_compositing():
    color = Color.from_hex("#2457C580")
    assert color.to_hex() == "#2457C580"
    assert color.to_argb() == 0x802457C5
    assert color.with_alpha(1).a == 255
    assert Color.from_hex("#00000080").over(Color.from_hex("#FFFFFF")) == Color(
        127, 127, 127, 255
    )


def test_color_value_validates_channels_and_hex():
    with pytest.raises(ValueError, match="channel"):
        Color(256, 0, 0)
    with pytest.raises(ValueError, match="expected"):
        Color.from_hex("#abc")
    with pytest.raises(ValueError, match="invalid"):
        Color.from_hex("#GG0000")


def test_scheme_resolution_and_native_theme_bridge():
    assert resolve_scheme("system", system_dark=True) == "dark"
    assert resolve_scheme("light", high_contrast=True) == "light-high-contrast"
    theme = ColorTheme.for_scheme("dark-high-contrast").to_native_theme()
    assert isinstance(theme, NativeTheme)
    assert theme.background == 0xFF000000
    assert theme.foreground == 0xFFFFFFFF
    assert theme.selection == NativeTheme.dark().selection


def test_scheme_tokens_and_high_contrast_override_are_cached():
    assert colors_for_scheme("light") is colors_for_scheme("light")
    assert colors_for_scheme("light-high-contrast").foreground == Color(0, 0, 0)
    with pytest.raises(ValueError, match="scheme must"):
        colors_for_scheme("sepia")


def test_state_layer_and_contrast_audit():
    white = Color(255, 255, 255)
    black = Color(0, 0, 0)
    assert apply_state_layer(white, black, "hover") != white
    assert contrast_ratio(black, white) == pytest.approx(21)
    with pytest.raises(ValueError, match="state must"):
        apply_state_layer(white, black, "selected")
    results = audit_contrast(colors_for_scheme("light-high-contrast"))
    assert len(results) >= 30
    assert contrast_failures(colors_for_scheme("light-high-contrast")) == []


def test_oklch_tonal_palette_is_ordered_and_gamut_safe():
    seed = Color.from_hex("#22577A")
    tones = tonal_palette(seed)
    assert len(tones) == 11
    assert all(isinstance(color, Color) for color in tones)
    assert [color.luminance for color in tones] == sorted(
        (color.luminance for color in tones), reverse=True
    )
    assert tonal_palette(seed, (0.8, 0.5, 0.2)) == tuple(
        tonal_palette(seed, (0.8, 0.5, 0.2))
    )


def test_oklch_tonal_palette_rejects_invalid_tone_order():
    seed = Color.from_hex("#22577A")
    with pytest.raises(ValueError, match="descending"):
        tonal_palette(seed, (0.2, 0.8))
    with pytest.raises(ValueError, match="0..1"):
        tonal_palette(seed, (1.2,))

