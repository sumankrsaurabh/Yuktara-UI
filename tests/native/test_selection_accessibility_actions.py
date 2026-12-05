from yuktara_ui.native import Checkbox, Switch, build_accessibility_tree


def test_checkbox_and_switch_publish_activation_actions():
    checkbox = build_accessibility_tree(Checkbox("Accept terms").build())
    switch = build_accessibility_tree(Switch("Notifications").build())

    assert checkbox.role == "checkbox"
    assert checkbox.actions == ("activate",)
    assert switch.role == "switch"
    assert switch.actions == ("activate",)


def test_disabled_checkbox_and_switch_do_not_publish_activation_actions():
    checkbox = build_accessibility_tree(Checkbox("Accept terms", disabled=True).build())
    switch = build_accessibility_tree(Switch("Notifications", disabled=True).build())

    assert checkbox.disabled is True
    assert checkbox.actions == ()
    assert switch.disabled is True
    assert switch.actions == ()
