from __future__ import annotations

import pytest

from yuktara_ui.native.design_math import (
    CARD_RADII, LG, MD, N, SIGMA, SM, U, baseline, corner_extent,
    control, font_size, inner_radius, line_height, pixel_snap, snap,
    space, tracking_em,
)


def test_canonical_constants_and_spacing_steps():
    assert (U, N, SIGMA) == (4.0, 5.0, 0.6)
    assert [space(n) for n in (1, 2, 3, 4, 6, 8, 12, 16, 24)] == [
        4, 8, 12, 16, 24, 32, 48, 64, 96
    ]
    assert CARD_RADII == {"sm": 12, "md": 16, "lg": 24, "xl": 28}


@pytest.mark.parametrize(
    ("metrics", "expected"),
    [
        (SM, (32, 12, 16, 12, 8, 16, 6, 9.6, 48)),
        (MD, (40, 15, 20, 16, 10, 20, 8, 12, 48)),
        (LG, (48, 18, 24, 20, 12, 24, 10, 14.4, 48)),
    ],
)
def test_control_metrics_match_design_table(metrics, expected):
    actual = tuple(metrics[k] for k in (
        "height", "font", "line", "pad_x", "pad_y", "icon", "gap", "radius", "hit"
    ))
    assert actual == pytest.approx(expected)


def test_spacing_and_device_pixel_snapping():
    assert snap(13) == 12
    assert pixel_snap(1.24, 2) == 1.0
    assert pixel_snap(1.26, 2) == 1.5


def test_type_scale_and_tracking_are_formula_driven():
    assert [font_size(n) for n in range(-2, 7)] == [11, 13, 16, 19, 23, 28, 33, 40, 48]
    assert line_height(16, 0) == 24
    assert line_height(40, 5) == 40
    assert tracking_em(16) == pytest.approx(-0.0109, abs=0.002)


def test_corner_extent_and_nested_radius():
    assert corner_extent(12, 100, 80) == pytest.approx(19.2)
    assert corner_extent(30, 40, 20) == 10
    assert inner_radius(24, 8) == 16
    assert inner_radius(8, 20) == U


def test_baseline_and_validation():
    assert baseline(10, 40, 14) == 37
    with pytest.raises(ValueError):
        space(5)
    with pytest.raises(ValueError):
        control(36)
    with pytest.raises(ValueError):
        corner_extent(-1, 20, 20)

@pytest.mark.parametrize(
    ("value", "stroke", "scale", "expected"),
    [
        (2.2, 1, 1, 2.5),
        (2.2, 2, 1, 2.0),
        (2.2, 1, 2, 2.0),
        (2.2, 0.5, 1, 2.0),
    ],
)
def test_stroke_center_alignment_uses_physical_pixel_parity(value, stroke, scale, expected):
    from yuktara_ui.native.design_math import pixel_snap_stroke

    assert pixel_snap_stroke(value, stroke, scale) == pytest.approx(expected)


def test_rectangle_snapping_aligns_edges_independently():
    from yuktara_ui.native.design_math import pixel_snap_rect

    assert pixel_snap_rect(0.24, 0.26, 10.24, 20.24, 2) == pytest.approx(
        (0.0, 0.5, 10.5, 20.0)
    )


def test_pixel_geometry_rejects_invalid_dimensions():
    from yuktara_ui.native.design_math import pixel_snap_rect, pixel_snap_stroke

    with pytest.raises(ValueError):
        pixel_snap_stroke(1, 0)
    with pytest.raises(ValueError):
        pixel_snap_rect(0, 0, -1, 10)
