"""End-to-end tests for the documented action and slot authoring contract."""
from inspect import signature

import pytest

from yuktara import dp, percent
from yuktara.ui import (
    BorderStroke, Button, ButtonDefaults, CircularProgressIndicator, Column,
    ElevatedButton, FilledTonalButton, FloatingActionButton, Icon, IconButton,
    IconToggleButton, InteractionSource, Modifier, OutlinedButton, Shape,
    Text, TextButton,
)
from yuktara.ui.lifecycle import composable, flush_recompositions, mutable_state_of
import yuktara.ui as ui


@pytest.mark.parametrize("action", [Button, TextButton, FilledTonalButton, ElevatedButton, OutlinedButton])
def test_text_actions_have_one_label_and_zero_argument_activation(action):
    assert list(signature(action).parameters)[:2] == ["on_click", "text"]
    calls = []
    node = action(lambda: calls.append("save"), "Save")
    assert node.text == node.accessibility_label == "Save"
    node.on_click(object())
    assert calls == ["save"]
    with pytest.raises(ValueError):
        action(lambda: None)
    with pytest.raises(ValueError):
        action(lambda: None, "Duplicate", content=lambda: Text("Duplicate"))


def test_loading_slot_is_owned_and_recomposes_once():
    busy = mutable_state_of(False)

    @composable
    def Screen():
        with Column():
            Button(
                lambda: setattr(busy, "value", True),
                enabled=not busy.value,
                content=lambda: (
                    CircularProgressIndicator(size=dp(18)) if busy.value else Icon("check"),
                    Text("Submit"),
                ),
            )

    root = Screen()
    scope = root._recompose_scope
    submit, = root.children
    assert len(submit.children) == 2 and submit.accessibility_label == "Submit"
    submit.on_click(None)
    flush_recompositions()
    pending, = scope._node.children
    assert pending.accessibility_disabled and pending.on_click is None
    assert len(pending.children) == 2
    assert pending.children[0].accessibility_role == "progressbar"


def test_action_styles_and_interactions():
    interaction = InteractionSource()
    node = OutlinedButton(
        lambda: None, "Export", modifier=Modifier.fillMaxWidth(),
        border=BorderStroke(dp(2), 0xFF112233), shape=Shape(dp(12)),
        colors=ButtonDefaults.button_colors(container_color=0xFF334455),
        interaction_source=interaction,
    )
    assert node.width == "100%" and node.radius == 12
    assert node.border_width == 2 and node.border_color == 0xFF112233
    assert node.background == 0xFF334455
    node.on_pointer_down(None)
    assert interaction.pressed
    node.on_pointer_cancel(None)
    assert not interaction.pressed
    assert Modifier().size(dp(24), percent(50)).content_size() == (24, "50%")


def test_icon_actions_are_named_and_toggles_request_a_new_value():
    changes = []
    toggle = IconToggleButton(False, changes.append, "check", content_description="Complete")
    toggle.on_click(None)
    assert changes == [True] and toggle.accessibility_checked is False
    for factory in (IconButton, FloatingActionButton):
        icon = factory(lambda: None, "plus", content_description="New document")
        assert icon.accessibility_label == "New document"
        with pytest.raises(ValueError):
            factory(lambda: None, "plus", content_description="  ")


def test_slot_can_emit_without_return_and_failed_slot_restores_collector():
    def invalid():
        Text("Discard me")
        raise ValueError("failed slot")

    def label():
        Icon("check")
        Text("Done")

    @composable
    def Screen():
        with Column():
            with pytest.raises(ValueError, match="failed slot"):
                Button(lambda: None, content=invalid)
            Button(lambda: None, content=label)

    button, = Screen().children
    assert button.accessibility_label == "Done"
    assert len(button.children) == 2


@pytest.mark.parametrize("factory", [ui.Checkbox, ui.Switch, ui.TriStateCheckbox])
def test_rejected_toggle_does_not_change_displayed_state(factory):
    requests = []
    node = factory(False, requests.append, label="Notifications")
    node.on_click(None)
    node.on_click(None)
    assert requests == [True, True]
    assert node.accessibility_checked is False


def test_accepted_change_is_committed_on_recomposition():
    state = mutable_state_of(False)

    @composable
    def Screen():
        return ui.Switch(state.value, lambda v: setattr(state, "value", v), label="Wi-Fi")

    root = Screen()
    scope = root._recompose_scope
    root.on_click(None)
    flush_recompositions()
    assert scope._node.accessibility_checked is True


def test_controlled_segment_and_keyboard_slider_report_without_committing():
    from types import SimpleNamespace
    from components._keys import _KEY_RIGHT

    requests = []
    control = ui.SegmentedButton("Day", requests.append, options=("Day", "Week"))
    control.children[1].on_click(None)
    assert requests == ["Week"]
    assert control.accessibility_value == "Day"
    slider = ui.Slider(10, requests.append, step=1)
    slider.on_key_down(SimpleNamespace(key=SimpleNamespace(keycode=_KEY_RIGHT)))
    assert requests == ["Week", 11]
    assert slider.accessibility_range_value == 10


def test_lazy_builder_stays_deferred_and_navigation_header_is_owned():
    created = []

    @composable
    def Screen():
        with Column():
            ui.NavigationRail(header=lambda: Text("Workspace"))
            ui.LazyColumn(item_count=100, item_builder=lambda i: created.append(i) or Text(str(i)))

    rail, viewport = Screen().children
    assert rail.children[0].text == "Workspace"
    assert created == []
    assert viewport.accessibility_role == "list"


def test_button_constructors_have_no_legacy_aliases():
    import components
    import components.button as actions
    import components.material3 as retained

    assert actions.Button is ui.Button
    assert actions.IconButton is ui.IconButton
    for name in ("Button", "IconButton", "FloatingActionButton", "ButtonColors"):
        assert not hasattr(components, name)
        assert not hasattr(retained, name)
    for name in (
        "BackButton", "CloseButton", "ExpandButton", "LinkButton", "LoadingButton",
        "MediaButton", "OverflowButton", "ToggleButton", "ButtonInteractionSource",
        "SegmentedControl",
    ):
        for namespace in (ui, components, actions, retained):
            assert not hasattr(namespace, name)
    with pytest.raises(TypeError):
        actions.Button(lambda: None, "Save", variant="outline")
    with pytest.raises(TypeError):
        actions.Button(components.Text("Save"), on_click=lambda: None)


def test_compound_buttons_dispatch_without_events_and_keep_internal_children_local():
    from components import SplitButton

    calls = []
    split = SplitButton(
        lambda: calls.append("primary"), "Publish", on_menu_click=lambda: calls.append("menu"),
    ).build()
    for child in split.children:
        child.on_click(object())
    assert calls == ["primary", "menu"]

    @composable
    def Screen():
        with Column():
            ui.AlertDialog("Publish?", on_confirm=lambda: calls.append("confirm"))

    dialog, = Screen().children
    assert dialog.accessibility_role == "dialog"
