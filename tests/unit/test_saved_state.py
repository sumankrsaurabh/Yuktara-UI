from compose import SavedStateHandle


def test_mutable_state_persists_updates_to_saved_state_handle():
    handle = SavedStateHandle()

    count = handle.mutable_state("count", 0)
    assert count.value == 0

    count.update(lambda value: value + 1)

    assert handle["count"] == 1


def test_mutable_state_uses_existing_saved_value():
    handle = SavedStateHandle({"count": 5})

    count = handle.mutable_state("count", 0)

    assert count.value == 5