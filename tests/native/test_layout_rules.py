from __future__ import annotations

import pytest

from yuktara_ui.design_rules import (
    LayoutRules,
    golden_split,
    modular_scale,
    nested_radius,
    nested_radius_for_insets,
    snap_to_grid,
)


def test_snap_to_grid_rounds_halves_up_and_guards_bad_input():
    assert snap_to_grid(6) == 8          # banker's rounding would give 4
    assert snap_to_grid(10) == 12
    assert snap_to_grid(-3) == 0 and snap_to_grid(float("nan")) == 0
    assert snap_to_grid(10, unit=0) == 0


def test_golden_split_is_grid_snapped_and_sums_to_the_grid_total():
    major, minor = golden_split(1000)
    assert major % 4 == 0 and minor % 4 == 0
    assert major + minor == 1000
    assert major > minor
    assert golden_split(0) == (0.0, 0.0)


def test_space_uses_the_density_factor_but_stays_on_the_grid():
    assert LayoutRules().space(4) == 16
    for density in ("compact", "regular", "spacious"):
        rules = LayoutRules(density=density)
        assert all(rules.space(u) % 4 == 0 for u in (0.5, 1, 2, 3, 5, 8))
    assert LayoutRules(density="compact").space(4) < LayoutRules(density="spacious").space(4)
    assert LayoutRules().space(-1) == 0


def test_density_never_changes_control_heights_or_hit_targets():
    base, compact = LayoutRules(), LayoutRules(density="compact")
    for size in ("small", "medium", "large"):
        assert base.control_height(size) == compact.control_height(size)
    assert compact.hit_target(20, touch=True) == 48
    assert compact.hit_target(20) == 32
    assert compact.icon_button_target() == 48


def test_control_heights_and_row_heights_match_the_guidelines():
    rules = LayoutRules()
    assert [rules.control_height(s) for s in ("small", "medium", "large")] == [32, 40, 48]
    assert rules.row_height() == 48 and rules.row_height(compact=True) == 32


def test_radius_scale_is_the_standard_scale():
    rules = LayoutRules()
    assert (rules.radius_none, rules.radius_xs, rules.radius_sm, rules.radius_md, rules.radius_lg, rules.radius_xl) == (4, 4, 8, 12, 16, 28)
    assert rules.radius_full >= 999
    assert rules.radius_xs < rules.radius_sm


def test_modal_and_drawer_widths_respect_their_maximums():
    rules = LayoutRules()
    assert rules.modal_max_width == 560 and rules.drawer_max_width == 400
    assert max(rules.dialog_width_sm, rules.dialog_width_md, rules.dialog_width_lg) <= rules.modal_max_width


@pytest.mark.parametrize("width,name", [(0, "xs"), (599, "xs"), (600, "sm"), (904, "sm"), (905, "md"),
                                        (1239, "md"), (1240, "lg"), (1599, "lg"), (1600, "xl")])
def test_breakpoint_names_follow_the_token_thresholds(width, name):
    assert LayoutRules().breakpoint(width) == name


def test_content_width_is_capped_only_on_wide_windows():
    rules = LayoutRules()
    assert rules.max_content_width(1000) is None
    assert rules.max_content_width(1300) == 1200
    assert rules.max_content_width(1800) == 1440


def test_window_size_class_is_unchanged():
    rules = LayoutRules()
    assert [rules.window_size_class(w) for w in (0, 599, 600, 904, 905, 3000)] == [
        "compact", "compact", "medium", "medium", "expanded", "expanded"]
    with pytest.raises(ValueError):
        rules.window_size_class(-1)


def test_type_metrics_never_drop_below_the_minimum_font_size():
    rules = LayoutRules()
    size, line = rules.type_metrics(-6)
    assert size == 12 and line > size
    assert rules.type_role("body") == (16, 24)
    assert rules.type_role("caption") == (12, 16)
    with pytest.raises(ValueError):
        rules.type_role("huge")


def test_nested_radius_adds_the_smallest_inset():
    assert nested_radius(8, 4) == 12
    assert nested_radius_for_insets(8, 16, 4, 12) == 12
    with pytest.raises(ValueError):
        nested_radius(-1, 4)
    with pytest.raises(TypeError):
        nested_radius(True, 4)
    with pytest.raises(ValueError):
        nested_radius_for_insets(8)


def test_split_panes_keeps_the_secondary_pane_usable():
    rules = LayoutRules()
    major, minor = rules.split_panes(1200)
    assert minor >= rules.sidebar_width and major + minor == 1200
    major, minor = rules.split_panes(300)
    assert minor <= 300 * 0.4 + 4 and major + minor <= 300 + 4


def test_invalid_rules_are_rejected():
    with pytest.raises(ValueError):
        LayoutRules(density="tight")
    with pytest.raises(ValueError):
        LayoutRules(grid_unit=0)
    assert modular_scale(16, 0) == 16
