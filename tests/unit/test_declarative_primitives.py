from yuktara.theme import dp
from compose.dsl import UI
from compose.modifier import Modifier
from core.theme import NativeTheme


def test_layout_primitives_accept_compose_style_modifiers():
    node = UI.Column(
        UI.Text("Hello"),
        modifier=Modifier().padding(dp(12)).background(0xFF112233, radius=dp(8)),
        theme=NativeTheme.light(),
    )

    assert node.children[0].children[0].text == "Hello"
    assert node.padding.top == 12
    assert node.background == 0xFF112233
    assert node.radius == 8


def test_surface_and_spacer_are_first_class_declarative_primitives():
    content = UI.Text("Content")
    surface = UI.Surface(content, theme=NativeTheme.light())
    spacer = UI.Spacer(modifier=Modifier().weight(1), theme=NativeTheme.light())

    assert surface.children[0].text == "Content"
    assert spacer.weight == 1
