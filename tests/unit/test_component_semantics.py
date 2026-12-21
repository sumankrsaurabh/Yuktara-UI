import pytest

from component import Button
from component.display import _as_node
from core.theme import NativeTheme


def test_button_build_exposes_accessible_role_label_and_disabled_state():
    button = Button(
        "Delete",
        icon="sun",
        disabled=True,
        theme=NativeTheme.light(),
    )

    node = button.build()

    assert node.accessibility_role == "button"
    assert node.accessibility_label == "Delete"
    assert node.accessibility_disabled is True


def test_component_content_accepts_explicit_text_but_rejects_arbitrary_values():
    assert _as_node("Hello").text == "Hello"

    with pytest.raises(TypeError, match="component content"):
        _as_node(42)
