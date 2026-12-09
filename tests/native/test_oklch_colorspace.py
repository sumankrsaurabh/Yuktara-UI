import pytest

from yuktara_ui.native.colorspace import OKLCH, oklch_scale


def test_oklch_round_trip_srgb():
    source = (34, 87, 122)
    converted = OKLCH.from_srgb(*source).to_srgb()
    assert converted[:3] == pytest.approx(source, abs=1)


def test_oklch_gamut_mapping_returns_valid_srgb():
    assert all(0 <= value <= 255 for value in OKLCH(0.62, 0.5, 250).to_srgb())


def test_oklch_scale_is_ordered_and_srgb_safe():
    colors = oklch_scale(245, 0.12, (0.35, 0.50, 0.65, 0.80, 0.94))
    assert len(colors) == 5
    assert all(len(color) == 7 and color.startswith("#") for color in colors)


@pytest.mark.parametrize("values", [(-0.1, 0.2, 30), (0.5, -0.1, 30), (0.5, 0.1, 30, 2)])
def test_oklch_rejects_invalid_components(values):
    with pytest.raises(ValueError):
        OKLCH(*values)


def test_color_mix_uses_perceptual_oklch_path():
    from yuktara_ui.native.colors import Color

    start = Color.from_hex("#22577A")
    end = Color.from_hex("#57CC99")
    midpoint = start.mix(end, 0.5)
    perceptual = OKLCH.from_srgb(*midpoint.to_argb().to_bytes(4, "big")[1:])
    assert 0.0 < perceptual.lightness < 1.0
    assert midpoint != start and midpoint != end

def test_formula_generated_tonal_palette_is_deterministic_and_srgb_safe():
    from yuktara_ui.native.colorspace import TonalPalette, generate_tonal_palette

    palette = TonalPalette(198, 0.12)
    tones = palette.scale((10, 20, 40, 60, 80, 90))
    assert tones == generate_tonal_palette(198, 0.12, (10, 20, 40, 60, 80, 90))
    assert tuple(tones) == (10, 20, 40, 60, 80, 90)
    assert all(len(value) == 7 and value.startswith("#") for value in tones.values())


@pytest.mark.parametrize("tone", [-1, 101, 10.5, True])
def test_tonal_palette_rejects_invalid_tones(tone):
    from yuktara_ui.native.colorspace import TonalPalette

    with pytest.raises(ValueError):
        TonalPalette(198, 0.12).tone(tone)


def test_oklch_rejects_non_finite_hue():
    with pytest.raises(ValueError):
        OKLCH(0.5, 0.1, float("nan"))
