"""Components consume theme tokens instead of private values."""
from __future__ import annotations

import pytest

from yuktara_ui.native import Chip, NativeTheme, Table, Toast, Tooltip
from yuktara_ui.native.layout import LayoutNode


def _walk(node):
    yield node
    for child in node.children:
        yield from _walk(child)


@pytest.mark.parametrize("theme", [NativeTheme(), NativeTheme.dark(), NativeTheme.high_contrast()])
def test_tooltip_uses_the_inverse_surface_roles_of_the_active_theme(theme):
    node = Tooltip("Save", theme=theme).build()
    assert node.background == theme.inverse_surface
    assert node.text_color == theme.inverse_on_surface
    assert node.font_size >= 12


def test_toast_default_duration_is_five_seconds_and_none_stays_persistent():
    assert Toast("Saved").duration_ms == 5000
    assert Toast("Saved", duration_ms=None).duration_ms is None
    with pytest.raises(ValueError):
        Toast("Saved", duration_ms=0)


def test_table_rows_default_to_48_and_compact_rows_to_32_unless_explicit():
    rows = [["a", "b"], ["c", "d"]]

    def row_nodes(table):
        return [n for n in _walk(table.build()) if n.accessibility_role == "row"]

    assert {r.min_height for r in row_nodes(Table(rows))} == {48}
    assert {r.min_height for r in row_nodes(Table(rows, compact=True))} == {32}
    explicit = row_nodes(Table(rows, row_height=60))
    assert all(r.height == 60 for r in explicit)


def test_chip_visual_height_is_the_pointer_target_token():
    theme = NativeTheme()
    assert Chip("Filter", theme=theme).build().min_height == theme.minimum_touch_target


def test_layout_node_defaults_come_from_the_token_palette():
    node = LayoutNode()
    light = NativeTheme()
    assert node.text_color == light.foreground
    assert node.focus_ring_color == light.focus
    assert node.text_selection_color == light.selection
