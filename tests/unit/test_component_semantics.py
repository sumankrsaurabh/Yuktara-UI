from yuktara.ui import Text, Icon
import pytest

from component import Button
from components.display import _as_node
from core.theme import NativeTheme


def test_button_build_exposes_accessible_role_label_and_disabled_state():
    button = Button(
        lambda: None,
        content=lambda: (Icon("sun"), Text("Delete")),
        enabled=False,
        theme=NativeTheme.light(),
    )

    node = button

    assert node.accessibility_role == "button"
    assert node.accessibility_label == "Delete"
    assert node.accessibility_disabled is True


def test_component_content_accepts_explicit_text_but_rejects_arbitrary_values():
    assert _as_node("Hello").text == "Hello"

    with pytest.raises(TypeError, match="component content"):
        _as_node(42)
