from types import SimpleNamespace

import pytest

from yuktara_ui.native import (
    Breadcrumbs,
    Button,
    Callout,
    EmptyState,
    KeyValueList,
    MetricCard,
    NativeTheme,
    Pagination,
    ProgressSteps,
    Skeleton,
    StatusIndicator,
)
from yuktara_ui.native.layout import Alignment, LayoutEngine, LayoutNode, Rect


def test_breadcrumbs_marks_current_page_and_navigates_prior_items():
    selected = []
    node = Breadcrumbs(
        ("Home", "Projects", "Current"),
        on_navigate=selected.append,
    ).build()

    links = [child for child in node.children if child.text is not None]
    assert node.accessibility_role == "navigation"
    assert [link.accessibility_role for link in links] == ["link", "link", "text"]
    assert links[-1].accessibility_selected is True
    links[1].on_click(None)
    assert selected == [1]


def test_pagination_shows_a_bounded_range_and_activates_selected_page():
    changes = []
    widget = Pagination(page=5, page_count=20, on_change=changes.append, visible_pages=5)
    node = widget.build()
    buttons = node.children

    assert len(buttons) == 7
    assert [button.text for button in buttons[1:-1]] == ["3", "4", "5", "6", "7"]
    buttons[4].on_click(None)
    assert changes == [6]
    assert buttons[0].accessibility_disabled is False


def test_pagination_disables_edges_and_validates_bounds():
    first_page = Pagination(page=1, page_count=3).build()
    assert first_page.children[0].accessibility_disabled is True
    assert first_page.children[-1].accessibility_disabled is False
    with pytest.raises(ValueError, match="between"):
        Pagination(page=4, page_count=3)


def test_skeleton_reserves_size_and_is_hidden_from_accessibility():
    node = Skeleton(180, 20).build()
    LayoutEngine().layout(
        LayoutNode.row(node, cross_align=Alignment.START),
        Rect(0, 0, 300, 80),
    )

    assert node.bounds.width == 180
    assert node.bounds.height == 20
    assert node.accessibility_hidden is True
    assert node.background == NativeTheme().surface_container_high


def test_empty_state_composes_accessible_content_and_action():
    action = Button("Create project")
    node = EmptyState(
        "No projects yet",
        description="Create a project to get started.",
        icon="folder",
        action=action,
    ).build()

    assert node.accessibility_role == "status"
    assert node.accessibility_label == "No projects yet"
    assert node.children[1].text == "No projects yet"
    assert node.children[-1].accessibility_role == "button"


def test_metric_card_exposes_its_value_and_supporting_context():
    node = MetricCard("Active users", 1250, "+12% this month", icon="activity").build()

    assert node.accessibility_role == "group"
    assert node.accessibility_label == "Active users: 1250"
    assert node.children[1].text == "1250"
    assert node.children[1].accessibility_value == "1250"
    assert node.children[2].text == "+12% this month"
    assert node.background == NativeTheme().surface_container_low


@pytest.mark.parametrize(
    ("status", "color_attr"),
    [
        ("success", "success"),
        ("warning", "warning"),
        ("danger", "danger"),
        ("info", "info"),
        ("neutral", "muted"),
    ],
)
def test_status_indicator_uses_semantic_color_and_status_value(status, color_attr):
    theme = NativeTheme()
    node = StatusIndicator("Operational", status=status, theme=theme).build()
    draw_calls = []
    renderer = SimpleNamespace(
        draw_circle=lambda *args: draw_calls.append(args)
    )
    node.bounds = Rect(0, 0, 140, 48)
    node.paint_callback(renderer, node)

    assert node.accessibility_role == "status"
    assert node.accessibility_value == status
    assert draw_calls[0][-1] == getattr(theme, color_attr)


def test_patterns_reject_invalid_configuration():
    with pytest.raises(ValueError):
        Breadcrumbs(())
    with pytest.raises(ValueError):
        Skeleton(float("nan"), 20)
    with pytest.raises(ValueError):
        StatusIndicator("Ready", status="purple")


@pytest.mark.parametrize(
    ("intent", "role"),
    [("info", "status"), ("success", "status"), ("warning", "status"), ("danger", "alert")],
)
def test_callout_exposes_semantic_intent_and_dismiss_action(intent, role):
    dismissed = []
    node = Callout(
        "Connection issue",
        "Check your network and try again.",
        intent=intent,
        on_dismiss=lambda: dismissed.append(True),
    ).build()

    assert node.accessibility_role == role
    assert node.accessibility_label == "Connection issue"
    assert node.children[-1].accessibility_label == "Dismiss message"
    node.children[-1].on_click(None)
    assert dismissed == [True]


def test_progress_steps_marks_completed_current_and_upcoming_steps():
    selected = []
    widget = ProgressSteps(
        ("Details", "Review", "Finish"),
        current=1,
        on_change=selected.append,
    )
    node = widget.build()
    LayoutEngine().layout(node, Rect(0, 0, 420, 100))

    indicators = [step.children[0] for step in node.children]
    assert node.accessibility_label == "Step 2 of 3"
    assert [indicator.accessibility_value for indicator in indicators] == [
        "complete", "current", "upcoming"
    ]
    assert indicators[1].accessibility_selected is True
    indicators[0].on_click(None)
    assert selected == [0]
    lines = []
    node.paint_callback(SimpleNamespace(draw_line=lambda *args, **kwargs: lines.append(args)), node)
    assert len(lines) == 2


def test_key_value_list_builds_semantic_label_value_pairs():
    node = KeyValueList((("Owner", "Avery"), ("Status", "Active"))).build()

    assert node.accessibility_role == "list"
    assert len(node.children) == 2
    assert node.children[0].children[0].accessibility_role == "term"
    assert node.children[0].children[1].accessibility_role == "definition"
    assert node.children[1].children[1].text == "Active"


def test_new_patterns_validate_callable_and_values():
    with pytest.raises(ValueError, match="intent"):
        Callout("Message", intent="purple")
    with pytest.raises(ValueError, match="existing step"):
        ProgressSteps(("One", "Two"), current=2)
    with pytest.raises(ValueError, match="pairs"):
        KeyValueList((("Owner",),))
