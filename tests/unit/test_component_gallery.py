from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import pytest

from integrations import PlatformServices
from compose.application import TitleBar
from integrations.events import EventType, InputEvent
from layout import LayoutEngine, Rect
pytest.importorskip("examples.component_gallery")
from examples.component_gallery import (
    Appearance, CATEGORIES, PAGE_SIZE, ComponentGallery, LocalStore, Workspace, _API_COMPONENT_NAMES, _component_preview,
)


def test_every_export_has_one_family_and_a_measurable_preview():
    names = [name for _, members in CATEGORIES for name in members]
    assert len(names) == len(set(names))
    assert set(names) == _API_COMPONENT_NAMES
    engine = LayoutEngine()
    for name in names:
        engine.layout(_component_preview(name), Rect(0, 0, 212, 112))


def test_search_can_reach_every_match_and_resets_page():
    gallery = ComponentGallery()
    gallery._filter("A")
    expected = sorted(name for name in _API_COMPONENT_NAMES if "a" in name.casefold())
    assert len(expected) > PAGE_SIZE
    results = []
    for start in range(0, len(expected), PAGE_SIZE):
        gallery._set_page_number(start // PAGE_SIZE + 1)
        cards = gallery.catalog()[-1].children[-1].children
        results.extend(card.children[0].text for card in cards)
    assert results == expected
    gallery._filter("does-not-exist")
    assert gallery.location.value.number == 1
    assert len(gallery.catalog()) == 1
    gallery.navigate("Overview")
    assert gallery.location.value.query == ""


def test_form_edits_survive_navigation_and_theme_changes():
    gallery = ComponentGallery(initial_page="Inputs & Forms")

    def name_editor():
        pending = list(gallery.inputs())
        while pending:
            node = pending.pop()
            if node.on_text_input and node.accessibility_label == "Full name":
                return node
            pending.extend(node.children)
        raise AssertionError("Missing full name field")

    name_editor().on_text_input(InputEvent(EventType.TEXT_INPUT, text="Ada"))
    gallery.navigate("Overview")
    gallery.switch_theme("dark")
    gallery.navigate("Inputs & Forms")
    assert name_editor().text == "Ada"
    assert ComponentGallery().form_values == {}


def test_review_round_trip_and_filtered_queue():
    with TemporaryDirectory(dir=".") as directory:
        store = LocalStore(directory)
        gallery = ComponentGallery(store=store)
        assert not gallery.save_review()
        gallery.form_values.update({"Full name": "Ada", "Verdict": "Needs work"})
        assert not gallery.save_review()
        gallery.form_values["Notes"] = "Check keyboard focus"
        assert gallery.save_review()
        assert gallery.toggle_pin("Button")
        gallery.review("Slider")
        assert gallery.form_values == {}

        window = Mock()
        reopened = ComponentGallery(store=store, services=PlatformServices(window))
        reopened.pinned_only.value = True
        reopened.filter_by.value = "Needs work"
        assert reopened._queue() == ["Button"]
        assert reopened.form_values["Notes"] == "Check keyboard focus"
        reopened.form_values["Verdict"] = "Ready"
        assert reopened.save_review()
        assert reopened._queue() == []
        reopened.export()
        backup = store.directory / "export.json"
        window.show_save_file_dialog.call_args.args[0]((str(backup),), 0)
        assert Workspace.decode(backup.read_text(encoding="utf-8")) == store.load()
        assert reopened.delete_review("Button")
        assert reopened.form_values == {}
        state = store.load()
        assert state.reviews == {} and state.pins == ["Button"]
        assert state.history[0][:2] == ("Button", "Review deleted")


def test_invalid_workspace_is_preserved():
    with TemporaryDirectory(dir=".") as directory:
        store = LocalStore(directory)
        path = store.directory / "reviews.json"
        path.write_text("{", encoding="utf-8")
        gallery = ComponentGallery(store=store)
        assert gallery.storage_error
        gallery.toggle_pin("Button")
        assert path.read_text(encoding="utf-8") == "{"


def test_appearance_preview_save_reset_and_copy():
    with TemporaryDirectory(dir=".") as directory:
        store = LocalStore(directory)
        gallery = ComponentGallery(store=store)
        settings = Appearance(TitleBar.MICA_ALT, TitleBar.VIBRANCY, True)
        gallery.preview_appearance(settings)
        gallery.toggle_pin("Button")
        assert store.load().appearance is None
        assert gallery.save_appearance()
        window = Mock()
        reopened = ComponentGallery(store=store, window=window)
        window.configure_native_title_bar.assert_called_once_with(mode=settings.mode(), dark=True)
        assert reopened.preferences.value == settings and reopened.theme.is_dark
        namespace = {}
        exec(reopened.preferences.value.snippet(), namespace)
        assert namespace["app"].title_bar_mode == settings.mode()
        assert namespace["app"].theme.is_dark
        reopened.preview_appearance(Appearance())
        assert not reopened.theme.is_dark and store.load().appearance == settings
        assert reopened.save_appearance()
        assert store.load().pins == ["Button"]
        assert store.load().appearance == Appearance()


def test_workspace_without_appearance_loads():
    old = '{"version":1,"pins":["Button"],"reviews":{},"history":[]}'
    assert Workspace.decode(old) == Workspace(pins=["Button"])


def test_two_sessions_merge_and_protect_conflicting_drafts():
    with TemporaryDirectory(dir=".") as directory:
        store = LocalStore(directory)
        first, second = ComponentGallery(store=store), ComponentGallery(store=store)
        first.form_values["Full name"] = "Ada"
        second.form_values["Full name"] = "Grace"
        assert first.toggle_pin("Button") and first.save_review()
        assert second.toggle_pin("Slider")
        assert store.load().pins == ["Slider", "Button"]
        assert len(store.load().history) == 3
        assert not second.save_review()
        assert second.form_values["Full name"] == "Grace"
        assert store.load().reviews["Button"].reviewer == "Ada"
        second.review("Slider")
        second.form_values["Full name"] = "Grace"
        assert second.save_review()
        assert set(store.load().reviews) == {"Button", "Slider"}


def test_next_pending_wraps_skips_reviewed_and_keeps_draft():
    gallery = ComponentGallery()
    gallery.pinned_only.value = True
    assert gallery._next_pending() is None
    for name in ("Button", "Slider", "TextField"):
        gallery.toggle_pin(name)
    gallery.form_values["Full name"] = "Ada"
    gallery._next_button().on_click(None)
    assert gallery.selected.value == "Slider"
    gallery.form_values["Full name"] = "Grace"
    assert gallery.save_review()
    gallery._next_button().on_click(None)
    assert gallery.selected.value == "TextField"
    gallery._next_button().on_click(None)
    assert gallery.form_values["Full name"] == "Ada"
    gallery.toggle_pin("TextField")
    assert gallery._next_pending() is None
    gallery.filter_by.value = "Ready"
    assert gallery._next_pending() is None


def test_pending_uses_the_sorted_filtered_grid_order():
    gallery = ComponentGallery()
    for name in ("Button", "Slider", "TextField"):
        gallery.toggle_pin(name)
    gallery.pinned_only.value = True
    grid = gallery.selection()[-1]
    header = grid.children[0].children[0]
    header.on_click(None)
    header.on_click(None)
    LayoutEngine().layout(grid, Rect(0, 0, 660, 300))
    grid.children[1].children[0].on_click(None)
    assert gallery.selected.value == "TextField"
    assert gallery._next_pending() == "Slider"


def _pin_from_process(directory, name, barrier):
    gallery = ComponentGallery(store=LocalStore(directory))
    barrier.wait(timeout=30)
    return gallery.toggle_pin(name)


def test_concurrent_desktop_processes_keep_both_pins():
    ctx = get_context("spawn")
    with TemporaryDirectory(dir=".") as directory, ctx.Manager() as manager:
        barrier = manager.Barrier(2)
        with ProcessPoolExecutor(max_workers=2, mp_context=ctx) as workers:
            saves = [workers.submit(_pin_from_process, directory, name, barrier)
                     for name in ("Slider", "Button")]
            assert all(task.result(timeout=60) for task in saves)
        state = LocalStore(directory).load()
        assert set(state.pins) == {"Button", "Slider"}
        assert len(state.history) == 2


def test_write_failure_keeps_disk_and_draft_and_unlocks():
    with TemporaryDirectory(dir=".") as directory:
        store = LocalStore(directory)
        gallery = ComponentGallery(store=store)
        assert gallery.toggle_pin("Slider")
        before = store.load()
        gallery.form_values["Full name"] = "Ada"
        with patch("pathlib.Path.replace", side_effect=PermissionError("Locked")):
            assert not gallery.save_review()
        assert store.load() == before == gallery.workspace.value
        assert gallery.form_values["Full name"] == "Ada"
        assert {p.name for p in store.directory.iterdir()} == {"reviews.lock", "reviews.json"}
        assert gallery.save_review()


def test_review_conflict_choices_and_dirty_delete():
    with TemporaryDirectory(dir=".") as directory:
        store = LocalStore(directory)
        a, b = ComponentGallery(store=store), ComponentGallery(store=store)
        a.form_values["Full name"] = "Ada"
        b.form_values["Full name"] = "Grace"
        assert a.save_review() and not b.save_review()
        assert "Button" in b.conflicts.value
        assert not b.delete_review("Button")
        b.resolve_review("Button", keep=True)
        assert b.save_review()
        a.form_values["Notes"] = "Local changes"
        assert not a.save_review()
        a.resolve_review("Button", keep=False)
        assert a.form_values["Full name"] == "Grace"
        a.form_values["Notes"] = "Uncommitted"
        assert a.delete_review("Button")
        assert a.form_values["Notes"] == "Uncommitted"
        assert not store.load().reviews
