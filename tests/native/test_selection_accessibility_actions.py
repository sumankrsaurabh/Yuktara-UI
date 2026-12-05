from yuktara_ui.native import Checkbox, Switch, build_accessibility_tree


def _find_role(node, role):
    if node.role == role:
        return node
    for child in node.children:
        found = _find_role(child, role)
        if found is not None:
            return found
    return None


def test_checkbox_and_switch_publish_activation_actions():
    checkbox = build_accessibility_tree(Checkbox("Accept terms").build())
    switch_tree = build_accessibility_tree(Switch("Notifications").build())
    switch = _find_role(switch_tree, "switch")

    assert checkbox.role == "checkbox"
    assert checkbox.actions == ("activate",)
    assert switch is not None
    assert switch.label == "Notifications"
    assert switch.actions == ("activate",)


def test_disabled_checkbox_and_switch_do_not_publish_activation_actions():
    checkbox = build_accessibility_tree(Checkbox("Accept terms", disabled=True).build())
    switch_tree = build_accessibility_tree(Switch("Notifications", disabled=True).build())
    switch = _find_role(switch_tree, "switch")

    assert checkbox.disabled is True
    assert checkbox.actions == ()
    assert switch is not None
    assert switch.disabled is True
    assert switch.actions == ()
