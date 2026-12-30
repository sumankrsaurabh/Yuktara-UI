"""Unit tests for yuktara.architecture UDF primitives."""
from __future__ import annotations

from dataclasses import dataclass

import yuktara
from yuktara.architecture import UiState, UiViewModel


@dataclass(frozen=True, slots=True)
class _SampleState(UiState):
    count: int = 0
    label: str = "idle"


class _SampleViewModel(UiViewModel[_SampleState]):
    def __init__(self) -> None:
        super().__init__(_SampleState())

    def bump(self) -> None:
        self.update_state(lambda s: s.copy(count=s.count + 1, label="updated"))


def test_architecture_exported_from_yuktara():
    assert "architecture" in yuktara.__all__
    assert yuktara.architecture.UiState is UiState
    assert yuktara.architecture.UiViewModel is UiViewModel


def test_ui_state_copy_is_immutable():
    original = _SampleState(count=1, label="a")
    updated = original.copy(count=2)
    assert original == _SampleState(count=1, label="a")
    assert updated == _SampleState(count=2, label="a")


def test_ui_view_model_updates_reactive_state():
    vm = _SampleViewModel()
    seen: list[int] = []
    sub = vm.ui_state.subscribe(lambda new, _old: seen.append(new.count))
    try:
        vm.bump()
        vm.bump()
    finally:
        sub.cancel()
    assert vm.state == _SampleState(count=2, label="updated")
    assert seen == [1, 2]


def test_reducers_are_serialized_and_exceptions_do_not_publish():
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    import pytest

    vm = _SampleViewModel()
    entered, pending, release = Event(), Event(), Event()

    def slow(state):
        entered.set()
        assert release.wait(5)
        return state.copy(count=state.count + 1)

    def increment():
        pending.set()
        vm.bump()

    with ThreadPoolExecutor(2) as executor:
        first = executor.submit(vm.update_state, slow)
        try:
            assert entered.wait(5)
            second = executor.submit(increment)
            assert pending.wait(5)
        finally:
            release.set()
        first.result(timeout=5)
        second.result(timeout=5)
    assert vm.state.count == 2
    with pytest.raises(ZeroDivisionError):
        vm.update_state(lambda s: s.copy(count=1 // 0))
    assert vm.state.count == 2


def test_ui_state_is_read_only_and_tracks_derived_reads():
    import pytest
    from yuktara.state import ReadOnlyState, derived_state_of

    vm = _SampleViewModel()
    view = vm.ui_state
    assert isinstance(view, ReadOnlyState) and view is vm.ui_state
    with pytest.raises(AttributeError):
        view.value = _SampleState(count=9)
    assert not hasattr(view, "update")
    derived = derived_state_of(lambda: view.value.count * 2)
    assert derived.value == 0
    vm.bump()
    assert derived.value == 2


def test_counter_screen_restores_owner_state_and_detaches_when_cleared():
    from examples.clean_compose_app import CounterScreen, CounterViewModel
    from yuktara.state import flush_recompositions
    from yuktara.app import Activity
    from yuktara.lifecycle import LocalSavedStateHandle, LocalViewModelStoreOwner, saved_state_view_model

    owner = Activity()
    with LocalViewModelStoreOwner.provides(owner), LocalSavedStateHandle.provides(owner.saved_state_handle):
        screen = CounterScreen()
        scope = screen._recompose_scope

        def texts(node):
            yield node.text
            for child in node.children:
                yield from texts(child)

        try:
            vm = saved_state_view_model(CounterViewModel)
            assert vm is saved_state_view_model(CounterViewModel, owner=owner)
            assert "Count: 0" in texts(screen)
            vm.increment()
            flush_recompositions()
            assert "Count: 1" in texts(scope._node)
            snapshot = owner.save_state()
        finally:
            scope.dispose()
        recreated = Activity(saved_state=snapshot)
        other = saved_state_view_model(CounterViewModel, owner=recreated)
        assert other is not vm and other.state.count == 1
        other.increment()
        assert recreated.save_state()["counter"]["count"] == 2
        assert owner.save_state() == snapshot
    owner.view_model_store.clear()
    assert vm.is_cleared
    vm.increment()
    assert owner.save_state() == snapshot
    recreated.view_model_store.clear()


def test_concurrent_reducers_preserve_all_increments():
    from concurrent.futures import ThreadPoolExecutor
    from time import sleep

    vm = _SampleViewModel()

    def increment(state):
        sleep(0)  # Yield between the read and write to exercise lost updates.
        return state.copy(count=state.count + 1)

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(vm.update_state, [increment] * 100))
    assert sorted(state.count for state in results) == list(range(1, 101))
    assert vm.state.count == 100
