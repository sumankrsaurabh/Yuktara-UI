import pytest

from yuktara_ui.native.elevation import Elevation, ShadowLayer, elevation


@pytest.mark.parametrize("level", range(6))
def test_elevation_shadow_tokens_are_monotonic_and_deterministic(level):
    token = elevation(level)
    assert token == Elevation.from_level(level)
    assert token.level == level
    if level == 0:
        assert token.layers == ()
    else:
        assert len(token.layers) == 2
        assert token.ambient.sigma == pytest.approx(2 * level**0.5)
        assert token.key.sigma == pytest.approx(1.25 * level**0.5)
        assert token.key.offset_y == pytest.approx(0.5 * level)
        assert token.ambient.alpha <= 0.12
        assert token.key.alpha <= 0.18


@pytest.mark.parametrize("level", [-1, 6, 1.5, True])
def test_elevation_rejects_invalid_levels(level):
    with pytest.raises(ValueError):
        elevation(level)


@pytest.mark.parametrize(
    "values",
    [(float("nan"), 0, 0), (1, float("inf"), 0), (1, 0, 1.1), (-1, 0, 0)],
)
def test_shadow_layer_rejects_invalid_values(values):
    with pytest.raises(ValueError):
        ShadowLayer(*values)
