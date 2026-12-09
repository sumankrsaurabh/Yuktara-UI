import pytest

from yuktara import Button, Card, Column, Text, screen, title
from yuktara_ui.native.layout import LayoutNode


def test_function_style_components_build_nested_layout_nodes():
    node = Column(
        Text("My Profile", title),
        Card(
            Text("Account settings"),
            Button("Edit profile", lambda _event: None),
        ),
    )

    assert isinstance(node, LayoutNode)
    assert len(node.children) == 2
    assert node.children[0].text == "My Profile"
    assert node.children[0].accessibility_role == "heading"

    card = node.children[1]
    assert len(card.children) == 2
    assert card.children[0].text == "Account settings"
    assert card.children[1].accessibility_role == "button"


def test_button_accepts_positional_callback():
    calls = []
    button = Button("Save", lambda event: calls.append(event))

    assert callable(button.on_click)
    button.on_click(None)
    assert calls == [None]


def test_screen_decorator_returns_a_reactive_layout_callable():
    @screen
    def Profile():
        return Column(Text("Profile", title))

    assert Profile.__name__ == "Profile"
    node = Profile()
    assert isinstance(node, LayoutNode)
    assert node.children[0].text == "Profile"


def test_screen_supports_explicit_stable_key():
    @screen(key="profile-screen")
    def Profile():
        return Column(Text("Profile"))

    node = Profile()
    assert isinstance(node, LayoutNode)
    assert node._recompose_scope.key == "profile-screen"


def test_screen_requires_explicit_python_return():
    @screen
    def InvalidProfile():
        Column(Text("This expression is not returned"))

    with pytest.raises(TypeError, match="must return a LayoutNode"):
        InvalidProfile()
