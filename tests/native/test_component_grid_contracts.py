from __future__ import annotations

import pytest

from yuktara_ui.native import (
    Breadcrumbs,
    Calendar,
    Card,
    DataTable,
    ContextMenu,
    DatePicker,
    DisclosureGroup,
    Dropdown,
    MenuItem,
    ListDetailItem,
    ListDetailPane,
    NativeTheme,
    ProgressSteps,
    TreeItem,
    TreeView,
    Text,
)
from yuktara_ui.native.layout import LayoutEngine, Rect


def test_dropdown_options_use_the_shared_interaction_target():
    theme = NativeTheme()
    dropdown = Dropdown(("One", "Two"), theme=theme)
    dropdown.build()

    assert all(
        option.min_width == theme.minimum_touch_target
        and option.min_height == theme.minimum_touch_target
        for option in dropdown._option_nodes()
    )


def test_clickable_breadcrumbs_have_full_target_height():
    theme = NativeTheme()
    crumbs = Breadcrumbs(
        ("Home", "Settings"),
        on_navigate=lambda _index: None,
        theme=theme,
    ).build()

    assert crumbs.children[0].min_width == theme.minimum_touch_target
    assert crumbs.children[0].min_height == theme.minimum_touch_target
    assert crumbs.children[-1].min_height is None


def test_progress_steps_keep_32px_visuals_inside_48px_targets():
    theme = NativeTheme()
    steps = ProgressSteps(
        ("Account", "Review"),
        on_change=lambda _index: None,
        theme=theme,
    ).build()

    for step in steps.children:
        target = step.children[0]
        visual = target.children[0]
        assert target.min_width == theme.minimum_touch_target
        assert target.min_height == theme.minimum_touch_target
        assert visual.width == 32
        assert visual.height == 32


def test_calendar_uses_base_grid_gutters_and_touch_sized_day_cells():
    theme = NativeTheme()
    calendar = Calendar(theme=theme).build()
    weekday_grid = calendar.children[1]
    day_grid = calendar.children[2]
    LayoutEngine().layout(calendar, Rect(0, 0, theme.rules.calendar_width, 520))

    assert weekday_grid.grid_column_gap == theme.rules.space(1)
    assert weekday_grid.grid_row_gap == theme.rules.space(1)
    assert day_grid.grid_column_gap == theme.rules.space(1)
    assert day_grid.grid_row_gap == theme.rules.space(1)
    assert calendar.width == theme.rules.calendar_width == 376
    assert day_grid.grid_column_widths == pytest.approx([48] * 7)
    assert all(
        wrapper.children[0].min_width == theme.minimum_touch_target
        and wrapper.children[0].min_height == theme.minimum_touch_target
        for wrapper in day_grid.children
    )
    assert DatePicker(theme=theme).width == theme.rules.date_picker_width == 280
    assert Calendar(width=320, theme=theme).width == 376
    expanded_picker = DatePicker(expanded=True, theme=theme).build()
    assert expanded_picker.width == 376
    assert expanded_picker.children[-1].width == 376



def test_context_menu_and_tree_rows_use_the_shared_interaction_target():
    theme = NativeTheme()
    menu = ContextMenu(
        (MenuItem("Copy", on_click=lambda: None),),
        theme=theme,
    ).build()
    tree = TreeView(
        (TreeItem("Documents"),),
        on_select=lambda _item: None,
        theme=theme,
    ).build()

    assert menu.children[0].min_width == theme.minimum_touch_target
    assert menu.children[0].min_height == theme.minimum_touch_target
    assert tree.children[0].min_width == theme.minimum_touch_target
    assert tree.children[0].min_height == theme.minimum_touch_target



def test_disclosure_and_master_detail_rows_use_shared_targets():
    theme = NativeTheme()
    disclosure = DisclosureGroup("Advanced", Text("Options"), theme=theme).build()
    pane_widget = ListDetailPane(
        (ListDetailItem("Inbox", Text("Messages")),),
        on_select=lambda _item: None,
        theme=theme,
    )
    pane_widget.build()

    header = disclosure.children[0]
    assert header.min_width == theme.minimum_touch_target
    assert header.min_height == theme.minimum_touch_target
    item_nodes = (
        *pane_widget._item_nodes.values(),
        *pane_widget._wide_item_nodes.values(),
    )
    assert all(
        node.min_width == theme.minimum_touch_target
        and node.min_height == theme.minimum_touch_target
        for node in item_nodes
    )



def test_clickable_cards_and_selectable_table_rows_keep_minimum_targets():
    theme = NativeTheme()
    card = Card(
        children=(Text("Open"),),
        on_click=lambda _event: None,
        accessibility_label="Open card",
        theme=theme,
    ).build()
    table = DataTable(
        columns=("Name",),
        rows=((Text("A"),),),
        on_row_select=lambda _index: None,
        theme=theme,
    ).build()
    table_row = table.children[1]

    assert card.min_width >= theme.minimum_touch_target
    assert card.min_height >= theme.minimum_touch_target
    assert table_row.min_width >= theme.minimum_touch_target
    assert table_row.min_height >= theme.minimum_touch_target
