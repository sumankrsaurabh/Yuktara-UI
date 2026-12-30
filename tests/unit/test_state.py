from yuktara.ui import Arrangement
import asyncio
from threading import Event, Thread, get_ident

from compose.dsl import UI
from compose.state import (
    composable,
    derived_state_of,
    disposable_effect,
    flush_recompositions,
    launched_effect,
    mutable_state_of,
    remember,
)
from components import Text as TextComponent
from layout import LayoutNode


def test_state_suppresses_equal_updates_and_cancels_subscriptions():
    state = mutable_state_of(1)
    changes = []
    subscription = state.subscribe(lambda new, old: changes.append((old, new)))

    state.value = 1
    state.update(lambda value: value + 1)
    subscription.cancel()
    state.value = 3

    assert changes == [(1, 2)]


def test_composable_recomposes_and_preserves_remembered_value():
    state = mutable_state_of(0)
    remembered_values = []

    @composable
    def content():
        remembered_values.append(remember(object))
        return LayoutNode("text", text=str(state.value))

    root = content()
    scope = root._recompose_scope
    assert root.text == "0"

    state.value = 1
    assert flush_recompositions() == 1

    assert scope._node.text == "1"
    assert remembered_values[0] is remembered_values[1]


def test_composable_can_emit_ui_dsl_content_without_returning_it():
    state = mutable_state_of(0)

    @composable
    def content():
        UI.Column(
            UI.Text(str(state.value)),
            UI.Button(lambda: None, "Increment"),
            verticalArrangement=Arrangement.spacedBy("4dp"),
        )

    root = content()
    scope = root._recompose_scope
    assert [child.text for child in root.children] == ["0", "Increment"]

    state.value = 1
    assert flush_recompositions() == 1
    assert scope._node.children[0].text == "1"


def test_composable_collects_sibling_and_nested_composable_content():
    @composable
    def details():
        UI.Text("Details")

    @composable
    def content():
        UI.Text("Home")
        details()
        UI.Button(lambda: None, "Back")

    root = content()
    assert [child.text for child in root.children] == ["Home", "Details", "Back"]


def test_nested_state_recomposes_only_the_invalidated_child_scope():
    parent_state = mutable_state_of("parent")
    child_state = mutable_state_of("child")
    parent_builds = []
    child_builds = []

    @composable
    def child():
        child_builds.append(child_state.value)
        return LayoutNode("text", text=child_state.value)

    @composable
    def content():
        parent_builds.append(parent_state.value)
        return LayoutNode.column(child())

    root = content()
    child_scope = root.children[0]._recompose_scope

    child_state.value = "child-updated"

    assert flush_recompositions() == 1
    assert parent_builds == ["parent"]
    assert child_builds == ["child", "child-updated"]
    assert child_scope._node.text == "child-updated"


def test_keyed_reorder_retains_child_scope_state():
    order = mutable_state_of(("first", "second"))
    remembered_by_item = {}

    @composable
    def item(name):
        remembered_by_item.setdefault(name, []).append(remember(object))
        return LayoutNode("text", text=name)

    @composable
    def content():
        return LayoutNode.column(*(item(name, key=name) for name in order.value))

    root = content()
    root_scope = root._recompose_scope
    first_scope, second_scope = (
        child._recompose_scope for child in root.children
    )
    first_value = remembered_by_item["first"][0]
    second_value = remembered_by_item["second"][0]

    order.value = ("second", "first")
    assert flush_recompositions() == 1

    new_root = root_scope._node
    assert [child.text for child in new_root.children] == ["second", "first"]
    assert new_root.children[0]._recompose_scope is second_scope
    assert new_root.children[1]._recompose_scope is first_scope
    assert remembered_by_item["first"][-1] is first_value
    assert remembered_by_item["second"][-1] is second_value


def test_removed_child_disposes_effect_once():
    visible = mutable_state_of(True)
    cleanups = []

    @composable
    def child():
        disposable_effect(
            "owned",
            effect=lambda: (lambda: cleanups.append("disposed")),
        )
        return LayoutNode("text", text="child")

    @composable
    def content():
        return LayoutNode.column(child(key="stable")) if visible.value else LayoutNode.column()

    root = content()
    root_scope = root._recompose_scope
    visible.value = False
    assert flush_recompositions() == 1

    assert cleanups == ["disposed"]
    root_scope.dispose()
    assert cleanups == ["disposed"]


def test_changed_child_key_replaces_scope_and_disposes_old_state():
    identity = mutable_state_of("old")
    remembered = {}
    cleanups = []

    @composable
    def child(name):
        remembered[name] = remember(object)
        disposable_effect(name, effect=lambda: (lambda: cleanups.append(name)))
        return LayoutNode("text", text=name)

    @composable
    def content():
        name = identity.value
        return LayoutNode.column(child(name, key=name))

    root = content()
    root_scope = root._recompose_scope
    old_child_scope = root.children[0]._recompose_scope
    old_value = remembered["old"]

    identity.value = "new"
    assert flush_recompositions() == 1

    assert root_scope._node.children[0]._recompose_scope is not old_child_scope
    assert remembered["new"] is not old_value
    assert cleanups == ["old"]
    root_scope.dispose()
    assert cleanups == ["old", "new"]


def test_duplicate_composable_keys_fail_at_the_shared_call_site():
    @composable
    def item():
        return LayoutNode("text", text="item")

    @composable
    def content():
        return LayoutNode.column(*(item(key="same") for _ in range(2)))

    try:
        content()
    except ValueError as error:
        assert "duplicate composable key" in str(error)
        assert content.__qualname__ in str(error)
    else:
        raise AssertionError("duplicate composable keys must fail")


def test_successful_recomposition_replaces_stale_state_subscriptions():
    branch = mutable_state_of(False)
    left = mutable_state_of("left")
    right = mutable_state_of("right")

    @composable
    def content():
        selected = right if branch.value else left
        return LayoutNode("text", text=selected.value)

    root = content()
    scope = root._recompose_scope
    assert scope._subscriptions == {branch, left}

    branch.value = True
    assert flush_recompositions() == 1
    assert scope._subscriptions == {branch, right}
    assert scope not in left._subscribers
    assert scope in right._subscribers
    scope.dispose()


def test_failed_recomposition_keeps_previous_state_subscriptions():
    branch = mutable_state_of(False)
    stable = mutable_state_of("stable")
    tentative = mutable_state_of("tentative")

    @composable
    def content():
        if branch.value:
            tentative.value
            raise RuntimeError("composition failed")
        return LayoutNode("text", text=stable.value)

    root = content()
    scope = root._recompose_scope
    branch.value = True
    try:
        scope.compose()
    except RuntimeError as error:
        assert str(error) == "composition failed"
    else:
        raise AssertionError("the composition should fail")

    assert scope._subscriptions == {branch, stable}
    assert scope in stable._subscribers
    assert scope not in tentative._subscribers
    scope.dispose()


def test_composed_derived_state_recomputes_on_its_owner_thread():
    source = mutable_state_of(2)
    calculation_threads = []
    owner_thread = get_ident()

    def calculate():
        calculation_threads.append(get_ident())
        return source.value * 2

    @composable
    def content():
        total = derived_state_of(calculate)
        return LayoutNode("text", text=str(total.value))

    root = content()
    assert root.text == "4"
    assert calculation_threads == [owner_thread]

    worker = Thread(target=lambda: setattr(source, "value", 5))
    worker.start()
    worker.join(timeout=1.0)

    assert not worker.is_alive()
    assert calculation_threads == [owner_thread]
    assert flush_recompositions() == 1
    assert root._recompose_scope._node.text == "10"
    assert calculation_threads[-1] == owner_thread
    root._recompose_scope.dispose()


def test_launched_effect_cleanup_waits_for_worker_cancellation():
    cancelled = Event()

    @composable
    def content():
        async def worker():
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()

        launched_effect("worker", effect=worker)
        return LayoutNode("text", text="running")

    root = content()
    runner = root._recompose_scope._task_runner
    root._recompose_scope.dispose()

    assert cancelled.wait(timeout=1.0)
    assert runner.thread is not None
    assert not runner.thread.is_alive()
