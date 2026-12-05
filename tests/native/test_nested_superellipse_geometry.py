import pytest

from yuktara_ui.native.layout.surface_geometry import (
    normalize_corner_radii, resolve_nested_radius,
)


def test_nested_radius_tracks_inset_until_half_radius_threshold():
    assert resolve_nested_radius(24, 6, 12) == 12
    assert resolve_nested_radius(24, 10, 12) == 12
    assert resolve_nested_radius(24, 11, 12) == 12


def test_deep_padding_restores_declared_inner_radius():
    assert resolve_nested_radius(24, 12, 8) == 8
    assert resolve_nested_radius(24, 18, 8) == 8


def test_overlapping_corner_radii_are_scaled_proportionally():
    result = normalize_corner_radii(100, 60, 80, 80, 80, 80)
    assert result == pytest.approx((30, 30, 30, 30))


def test_invalid_geometry_is_rejected():
    with pytest.raises(ValueError):
        resolve_nested_radius(10, -1, 4)
    with pytest.raises(ValueError):
        normalize_corner_radii(10, 10, 2, float("inf"), 2, 2)
