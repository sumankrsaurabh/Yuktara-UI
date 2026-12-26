import pytest

from compose.state import (
    composable,
    flush_recompositions,
    mutable_state_of,
    remember_updated_state,
    snapshot_transaction,
)
from layout import LayoutNode


def test_snapshot_transaction_coalesces_scope_invalidation():
    a = mutable_state_of(1)
    b = mutable_state_of(2)
    builds = []

    @composable
    def view():
        builds.append((a.value, b.value))
        return LayoutNode("text", text=f"{a.value}+{b.value}")

    root = view()
    scope = root._recompose_scope
    assert builds == [(1, 2)]

    with snapshot_transaction():
        a.value = 10
        b.value = 20
        assert flush_recompositions() == 0

    assert flush_recompositions() == 1
    assert builds == [(1, 2), (10, 20)]
    assert scope._node.text == "10+20"


def test_snapshot_transaction_rolls_back_on_error():
    a = mutable_state_of("before")
    b = mutable_state_of(0)
    notifications = []
    sub = a.subscribe(lambda new, old: notifications.append((old, new)))
    try:
        with pytest.raises(RuntimeError, match="boom"):
            with snapshot_transaction():
                a.value = "after"
                b.update(lambda n: n + 5)
                assert a.value == "after"
                assert b.value == 5
                raise RuntimeError("boom")
    finally:
        sub.cancel()

    assert a.value == "before"
    assert b.value == 0
    assert notifications == []


def test_snapshot_transaction_supports_nesting():
    x = mutable_state_of(0)
    notifications = []
    sub = x.subscribe(lambda new, old: notifications.append((old, new)))
    try:
        with snapshot_transaction():
            x.value = 1
            with snapshot_transaction():
                x.value = 2
            assert notifications == []
        assert notifications == [(0, 1), (1, 2)]
    finally:
        sub.cancel()


def test_remember_updated_state_keeps_latest_value_without_self_recompose():
    holder = {}
    trigger = mutable_state_of(0)
    builds = []

    @composable
    def view():
        n = trigger.value
        latest = remember_updated_state(n * 10)
        holder["latest"] = latest
        builds.append(n)
        return LayoutNode("text", text=str(n))

    view()
    assert builds == [0]
    assert holder["latest"].value == 0

    trigger.value = 3
    flush_recompositions()
    assert builds == [0, 3]
    assert holder["latest"].value == 30
    assert flush_recompositions() == 0
