from contextvars import ContextVar

from compose.state import composable, flush_recompositions, mutable_state_of
from layout import LayoutNode


def test_parent_recomposition_skips_clean_child_scope():
    parent_value = mutable_state_of(0)
    child_value = mutable_state_of(0)
    child_builds = []

    @composable
    def child():
        value = child_value.value
        child_builds.append(value)
        return LayoutNode("text", text=str(value))

    @composable
    def screen():
        value = parent_value.value
        return LayoutNode.column(
            child(),
            LayoutNode("text", text=str(value)),
        )

    root = screen()
    scope = root._recompose_scope
    assert child_builds == [0]
    original_child = root.children[0]

    parent_value.value = 1
    flush_recompositions()

    root = scope._node
    assert child_builds == [0]
    assert root.children[0] is original_child
    assert root.children[1].text == "1"

    child_value.value = 2
    flush_recompositions()

    assert child_builds == [0, 2]
    assert root.children[0].text == "2"
    scope.dispose()


def test_child_scope_recomposes_when_arguments_change():
    value = mutable_state_of(0)
    child_inputs = []

    @composable
    def child(label):
        child_inputs.append(label)
        return LayoutNode("text", text=label)

    @composable
    def screen():
        return LayoutNode.column(child(str(value.value)))

    root = screen()
    scope = root._recompose_scope
    value.value = 1
    flush_recompositions()

    assert child_inputs == ["0", "1"]
    assert scope._node.children[0].text == "1"
    scope.dispose()


def test_child_scope_recomposes_when_context_value_changes():
    value = mutable_state_of(0)
    local_value = ContextVar("test_local_value")
    child_inputs = []

    @composable
    def child():
        current = local_value.get()
        child_inputs.append(current)
        return LayoutNode("text", text=current)

    @composable
    def screen():
        token = local_value.set(str(value.value))
        try:
            node = child()
        finally:
            local_value.reset(token)
        return LayoutNode.column(node)

    root = screen()
    scope = root._recompose_scope
    value.value = 1
    flush_recompositions()

    assert child_inputs == ["0", "1"]
    assert scope._node.children[0].text == "1"
    scope.dispose()