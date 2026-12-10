from __future__ import annotations

import pytest

from yuktara_ui.native import ColumnGridMetrics, Grid, LayoutRules, NativeTheme, Text
from yuktara_ui.native.layout import LayoutEngine, Rect


@pytest.mark.parametrize(
    ("width", "breakpoint", "columns", "gutter", "content_width", "margin"),
    [
        (320, "xs", 4, 16, 288, 16),
        (599, "xs", 4, 16, 567, 16),
        (600, "sm", 8, 16, 552, 24),
        (904, "sm", 8, 16, 856, 24),
        (905, "md", 12, 24, 857, 24),
        (1239, "md", 12, 24, 1191, 24),
        (1240, "lg", 12, 24, 1176, 32),
        (1300, "lg", 12, 24, 1200, 50),
        (1600, "xl", 12, 24, 1440, 80),
        (1800, "xl", 12, 24, 1440, 180),
    ],
)
def test_responsive_column_grid_profiles(
    width, breakpoint, columns, gutter, content_width, margin
):
    metrics = LayoutRules().column_grid(width)

    assert isinstance(metrics, ColumnGridMetrics)
    assert metrics.breakpoint == breakpoint
    assert metrics.columns == columns
    assert metrics.gutter == gutter
    assert metrics.content_width == pytest.approx(content_width)
    assert metrics.margin == pytest.approx(margin)
    assert metrics.column_width == pytest.approx(
        (content_width - gutter * (columns - 1)) / columns
    )


def test_column_grid_spans_include_only_internal_gutters():
    metrics = LayoutRules().column_grid(1240)

    x, width = metrics.span_bounds(2, 3)

    assert x == pytest.approx(32 + 2 * (76 + 24))
    assert width == pytest.approx(3 * 76 + 2 * 24)
    assert metrics.span_width(12) == pytest.approx(metrics.content_width)


def test_column_grid_tracks_fill_the_content_width_without_rounding_each_track():
    metrics = LayoutRules().column_grid(905)
    final_edge = metrics.column_x(11) + metrics.column_width

    assert final_edge == pytest.approx(metrics.margin + metrics.content_width)
    assert metrics.column_width % 1 != 0


@pytest.mark.parametrize("width", [-1, float("nan"), float("inf"), float("-inf")])
def test_column_grid_rejects_invalid_viewport_widths(width):
    with pytest.raises((TypeError, ValueError)):
        LayoutRules().column_grid(width)


@pytest.mark.parametrize(
    ("start", "span"),
    [(-1, 1), (0, 0), (11, 2), (True, 1), (0, True)],
)
def test_column_grid_rejects_invalid_spans(start, span):
    metrics = LayoutRules().column_grid(1240)
    with pytest.raises((TypeError, ValueError)):
        metrics.span_bounds(start, span)


def test_column_grid_handles_viewports_narrower_than_outer_margins():
    metrics = LayoutRules().column_grid(20)

    assert metrics.columns == 4
    assert metrics.content_width == 0
    assert metrics.margin == 10
    assert metrics.column_width == 0



@pytest.mark.parametrize(
    ("viewport", "columns", "margin", "gutter"),
    [
        (390, 4, 16, 16),
        (768, 8, 24, 16),
        (1024, 12, 24, 24),
        (1366, 12, 83, 24),
        (1920, 12, 240, 24),
    ],
)
def test_grid_widget_uses_the_same_resolved_page_grid(
    viewport, columns, margin, gutter
):
    rules = LayoutRules()
    metrics = rules.column_grid(viewport)
    grid = Grid.for_viewport((Text("First"), Text("Second")), viewport, theme=NativeTheme()).build()
    LayoutEngine().layout(grid, Rect(0, 0, viewport, 240))

    assert grid.content_bounds.x == pytest.approx(margin)
    assert grid.content_bounds.width == pytest.approx(viewport - 2 * margin)
    assert grid.grid_actual_columns == columns
    assert grid.grid_column_widths == pytest.approx([metrics.column_width] * columns)
    assert grid.width == viewport
    assert grid.grid_columns == columns
    assert grid.grid_column_gap == gutter
    assert grid.padding.left == pytest.approx(margin)
    assert grid.padding.right == pytest.approx(margin)



def test_regular_grid_keeps_its_existing_auto_column_behavior():
    grid = Grid((Text("First"), Text("Second")), columns=12).build()
    LayoutEngine().layout(grid, Rect(0, 0, 1200, 200))

    assert grid.grid_actual_columns == 2
