from yuktara_ui.native import CompositionLocal
from yuktara_ui.native.layout import LayoutNode
from yuktara_ui.native.reactivity.state import composable, flush_recompositions, mutable_state_of


def test_composable_recomposition_keeps_provided_locals_and_updates_parent_tree():
    theme_name = CompositionLocal(lambda: "default")
    value = mutable_state_of("before")

    @composable
    def content():
        return LayoutNode("text", text=f"{theme_name.current}: {value.value}")

    with theme_name.provides("showcase"):
        child = content()
    root = LayoutNode.column(child)

    assert root.children[0].text == "showcase: before"

    value.value = "after"

    assert flush_recompositions() == 1
    assert root.children[0].text == "showcase: after"