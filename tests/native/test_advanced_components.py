from datetime import date

import pytest

from yuktara_ui.native import (
    Calendar, Container, DatePicker, Grid, Image, Label, NavigationDrawer,
    NavigationItem, ScrollView, Table, TreeItem, TreeView, build_accessibility_tree,
    column,
)
from yuktara_ui.native.layout import Insets, LayoutEngine, LayoutNode, Rect
from yuktara_ui.native.rendering import LayoutTreePainter


class RecordingRenderer:
    def __init__(self):
        self.calls = []

    def draw_rect(self, *args, **kwargs):
        self.calls.append(("rect", args, kwargs))

    def draw_stroke_rect(self, *args, **kwargs):
        self.calls.append(("stroke", args, kwargs))

    def draw_text(self, *args, **kwargs):
        self.calls.append(("text", args, kwargs))

    def draw_image(self, *args, **kwargs):
        self.calls.append(("image", args, kwargs))

    def save(self):
        self.calls.append(("save", (), {}))

    def restore(self):
        self.calls.append(("restore", (), {}))

    def clip_rounded_rect(self, *args):
        self.calls.append(("rounded_clip", args, {}))


def test_grid_reflows_to_available_width_and_arranges_children():
    grid = Grid(
        [Label("A"), Label("B"), Label("C"), Label("D")],
        columns=4, min_column_width=150, column_gap=10, row_gap=6,
    ).build()
    engine = LayoutEngine()
    engine.layout(grid, Rect(0, 0, 340, 200))
    assert grid.grid_actual_columns == 2
    assert grid.children[0].bounds.x == pytest.approx(0)
    assert grid.children[1].bounds.x > grid.children[0].bounds.x
    assert grid.children[2].bounds.y > grid.children[0].bounds.y
    engine.layout(grid, Rect(0, 0, 700, 200))
    assert grid.grid_actual_columns == 4
    assert grid.children[3].bounds.y == pytest.approx(grid.children[0].bounds.y)


def test_grid_validates_responsive_constraints():
    with pytest.raises(ValueError):
        Grid([Label("A")], columns=0)
    with pytest.raises(ValueError):
        Grid([Label("A")], min_column_width=0)


def test_container_applies_padding_margin_and_semantics():
    root = Container(
        child=Label("inside"), width=200, height=100,
        padding=10, margin=5, background=0xFFEFEFEF,
        border_color=0xFF000000, border_width=1,
    ).build()
    LayoutEngine().layout(root, Rect(0, 0, 220, 120))
    styled = root.children[0]
    assert styled.bounds.x == pytest.approx(5)
    assert styled.content_bounds.x == pytest.approx(15)
    assert styled.border_width == 1
    assert build_accessibility_tree(root).role == "group"


def test_container_rejects_ambiguous_child_inputs():
    with pytest.raises(ValueError):
        Container(child=Label("A"), children=(Label("B"),)).build()


def test_rounded_component_background_clips_child_painting():
    root = LayoutNode.box(
        Label("inside").build(),
        width=100,
        height=40,
        background=0xFFFFFFFF,
        radius=12,
    )
    LayoutEngine().layout(root, Rect(0, 0, 100, 40))
    renderer = RecordingRenderer()

    LayoutTreePainter(renderer).paint(root)

    clip = next(call for call in renderer.calls if call[0] == "rounded_clip")
    assert clip[1] == (0.0, 0.0, 100.0, 40.0, 12.0)
    assert renderer.calls.index(clip) < next(
        index for index, call in enumerate(renderer.calls) if call[0] == "text"
    )
    assert renderer.calls[-1][0] == "restore"


def test_image_uses_native_renderer_callback_and_accessibility_label():
    node = Image(b"encoded-image", width=96, height=64, fit="cover",
                 alt="Mountain landscape", radius=8).build()
    LayoutEngine().layout(node, Rect(0, 0, 96, 64))
    renderer = RecordingRenderer()
    LayoutTreePainter(renderer).paint(node)
    call = next(call for call in renderer.calls if call[0] == "image")
    assert call[1][0] == b"encoded-image"
    assert call[2]["fit"] == "cover"
    assert call[2]["radius"] == 8
    semantics = build_accessibility_tree(node)
    assert semantics.role == "image"
    assert semantics.label == "Mountain landscape"


def test_image_validates_fit_and_dimensions():
    with pytest.raises(ValueError):
        Image(b"x", fit="stretch")
    with pytest.raises(ValueError):
        Image(b"x", width=0)


def test_scroll_view_builds_clipped_scroll_node():
    root = ScrollView(column(*[Label(str(index)) for index in range(20)]),
                      height=80, axis="vertical").build()
    assert root.kind == "scroll"
    assert root.scroll_axis == "vertical"
    LayoutEngine().layout(root, Rect(0, 0, 240, 80))
    assert root.content_size.height > root.content_bounds.height
    assert root.max_scroll_y > 0


def test_table_builds_accessible_weighted_rows_and_cells():
    from yuktara_ui.native import NativeTheme

    theme = NativeTheme()
    table = Table(
        rows=(("Ada", "Engineer"), ("Linus", "Developer")),
        headers=("Name", "Role"), column_widths=(1, 2),
        striped=True, theme=theme,
    ).build()
    assert table.accessibility_role == "table"
    assert table.background == theme.surface_container_low
    assert table.radius == theme.radius_small
    assert table.children[0].children[0].background == theme.surface_container
    assert table.children[1].children[0].background == theme.surface
    assert table.children[2].children[0].background == theme.surface_container_low
    assert len(table.children) == 3
    assert table.children[0].accessibility_role == "row"
    assert table.children[0].children[0].accessibility_role == "columnheader"
    LayoutEngine().layout(table, Rect(0, 0, 600, 180))
    first = table.children[0]
    assert first.children[1].bounds.width > first.children[0].bounds.width
    semantics = build_accessibility_tree(table)
    assert semantics.role == "table"


def test_data_table_uses_single_weight_outer_border_and_row_separators():
    from yuktara_ui.native import DataTable, NativeTheme

    theme = NativeTheme()
    table = DataTable(
        columns=("Name", "Role"),
        rows=(("Ada", "Engineer"), ("Linus", "Developer")),
        theme=theme,
    ).build()
    LayoutEngine().layout(table, Rect(0, 0, 400, 160))
    renderer = RecordingRenderer()

    LayoutTreePainter(renderer).paint(table)

    assert table.border_width == 1
    assert table.padding == Insets.all(1)
    assert all(row.border_width == 0 for row in table.children)
    assert table.radius == theme.radius_small
    assert table.children[0].radius == theme.radius_small - 1
    assert table.children[1].radius == 0
    assert table.children[2].radius == theme.radius_small - 1
    separators = [
        call for call in renderer.calls
        if call[0] == "rect"
        and call[1][2:4] == (398.0, 1.0)
    ]
    assert len(separators) == 2
    assert len([call for call in renderer.calls if call[0] == "stroke"]) == 1


def test_table_validates_column_counts_and_weights():
    with pytest.raises(ValueError):
        Table(rows=(("A",), ("B", "C")))
    with pytest.raises(ValueError):
        Table(rows=(("A", "B"),), column_widths=(1, 0))


def test_navigation_drawer_selection_updates_semantics_and_callback():
    selected = []
    drawer = NavigationDrawer(
        [NavigationItem("Home", icon="⌂"), NavigationItem("Settings", icon="⚙")],
        selected="Home", on_select=selected.append,
    )
    root = drawer.build()
    root.children[1].on_click(None)
    assert drawer.selected == "Settings"
    assert root.children[1].accessibility_selected is True
    assert selected == [drawer.items[1]]
    assert build_accessibility_tree(root).role == "navigation"
    assert root.children[0].min_height >= drawer.theme.minimum_touch_target
    assert root.children[0].focus_ring_color == drawer.theme.focus


def test_navigation_drawer_rejects_unknown_selection_and_duplicate_keys():
    with pytest.raises(ValueError):
        NavigationDrawer([NavigationItem("Home")], selected="Missing")
    with pytest.raises(ValueError):
        NavigationDrawer([NavigationItem("A", key="same"), NavigationItem("B", key="same")])


def test_calendar_month_navigation_and_selection():
    changes = []
    calendar = Calendar(value=date(2026, 11, 10), on_change=changes.append,
                        width=280).build()
    assert calendar.accessibility_label == "Calendar"
    previous = calendar.children[0].children[0]
    assert previous.paint_callback is not None
    previous.on_click(None)
    assert "October 2026" in calendar.children[0].children[1].text
    day_grid = calendar.children[2]
    selected_cell = next(node for node in day_grid.children
                         if node.accessibility_value == "2026-10-14")
    selected_cell.children[0].on_click(None)
    assert changes == [date(2026, 10, 14)]


def test_calendar_enforces_minimum_and_maximum_dates():
    calendar = Calendar(value=date(2026, 11, 10), min_date=date(2026, 11, 5),
                        max_date=date(2026, 11, 20)).build()
    day_grid = calendar.children[2]
    too_early = next(node for node in day_grid.children
                     if node.accessibility_value == "2026-11-04")
    assert too_early.children[0].on_click is None
    with pytest.raises(ValueError):
        Calendar(min_date=date(2026, 12, 1), max_date=date(2026, 11, 1))


def test_disabled_calendar_days_and_date_picker_trigger_have_no_focus_ring():
    calendar = Calendar(
        value=date(2026, 11, 10),
        min_date=date(2026, 11, 10),
        today=date(2026, 11, 10),
    ).build()
    theme = Calendar(value=date(2026, 11, 10)).theme
    day_cells = calendar.children[2].children
    disabled_cell = next(
        cell.children[0] for cell in day_cells
        if cell.children[0].accessibility_disabled
    )
    enabled_cell = next(
        cell.children[0] for cell in day_cells
        if not cell.children[0].accessibility_disabled
    )
    assert disabled_cell.focus_ring_color is None
    assert disabled_cell.focus_ring_width == 0
    assert enabled_cell.focus_ring_color == theme.focus
    assert enabled_cell.focus_ring_width == 2

    picker = DatePicker(value="2026-11-10", disabled=True)
    picker.build()
    assert picker._trigger.focus_ring_color is None
    assert picker._trigger.focus_ring_width == 0


def test_date_picker_expands_and_commits_selection():
    changes = []
    picker = DatePicker(value="2026-11-10", on_change=changes.append)
    root = picker.build()
    root.children[0].on_click(None)
    assert picker.expanded is True
    assert len(root.children) == 2
    day_grid = root.children[1].children[2]
    target = next(node for node in day_grid.children
                  if node.accessibility_value == "2026-11-12")
    target.children[0].on_click(None)
    assert picker.value == date(2026, 11, 12)
    assert picker.expanded is False
    assert changes == [date(2026, 11, 12)]


def test_calendar_marks_today_and_exposes_full_date_day_names():
    today = date(2026, 12, 3)
    calendar = Calendar(value=date(2026, 12, 5), today=today).build()
    grid = calendar.children[2]
    today_cell = next(node.children[0] for node in grid.children
                      if node.accessibility_label == "Thursday, December 03, 2026")
    assert today_cell.border_width == 1
    assert today_cell.accessibility_focused is False
    assert today_cell.text == "3"


def test_calendar_keyboard_navigation_moves_focus_by_day_and_month():
    from types import SimpleNamespace
    from yuktara_ui.native.widgets._keycodes import _KEY_RIGHT, _KEY_PAGE_DOWN

    calendar_widget = Calendar(value=date(2026, 12, 3), today=date(2026, 12, 3))
    calendar = calendar_widget.build()
    current = next(node.children[0] for node in calendar.children[2].children
                   if node.accessibility_label == "Thursday, December 03, 2026")
    assert current.on_key_down(SimpleNamespace(key=SimpleNamespace(keycode=_KEY_RIGHT, mod=0))) is True
    assert calendar_widget.focused_date == date(2026, 12, 4)
    focused = next(node for node in calendar.children[2].children
                   if node.accessibility_focused)
    assert focused.accessibility_label == "Friday, December 04, 2026"
    focused.children[0].on_key_down(SimpleNamespace(key=SimpleNamespace(keycode=_KEY_PAGE_DOWN, mod=0)))
    assert calendar_widget.month == date(2027, 1, 1)


def test_date_picker_supports_labels_typed_dates_and_validation():
    changes = []
    picker = DatePicker(
        value="2026-03-14",
        date_format="%d/%m/%Y",
        label="Start date",
        helper_text="Use DD/MM/YYYY",
        on_change=changes.append,
    )
    root = picker.build()
    assert root.children[0].text == "Start date"
    field = root.children[1].children[0]
    assert field.text == "14/03/2026"
    picker._typed_changed("15/03/2026")
    assert picker.value == date(2026, 3, 15)
    assert changes == [date(2026, 3, 15)]
    picker._typed_changed("31/02/2026")
    assert picker.value == date(2026, 3, 15)
    assert picker._validation_error == "Enter a valid date in the shown format."
    assert picker._message_node.text_color == picker.theme.danger


def test_date_picker_popover_and_today_clear_actions():
    from yuktara_ui.native import OverlayManager

    manager = OverlayManager()
    picker = DatePicker(value="2026-03-14").attach_overlay_manager(manager)
    root = picker.build()
    root.children[0].on_click(None)
    assert picker.is_open is True
    assert len(manager.entries) == 1
    calendar = manager.top.node.children[0]
    assert len(calendar.children) == 4
    picker._clear()
    assert picker.value is None
    picker._set_open(False)
    assert manager.entries == ()


def test_tree_view_expands_and_selects_items():
    selected = []
    tree = TreeView([
        TreeItem("Documents", children=(TreeItem("Report", key="report"),), key="docs"),
        TreeItem("Pictures", key="pics"),
    ], on_select=selected.append)
    root = tree.build()
    assert root.radius == tree.theme.radius_small
    assert root.children[0].children[0].paint_callback is not None
    root.children[0].on_click(None)
    assert len(root.children) == 3
    assert root.children[0].accessibility_expanded is True
    root.children[1].on_click(None)
    assert tree.selected == "report"
    assert selected[-1].label == "Report"
    assert build_accessibility_tree(root).role == "tree"


def test_tree_view_uses_shared_row_focus_and_pointer_hierarchy():
    tree = TreeView([
        TreeItem("Folder", children=(TreeItem("Child"),), key="folder"),
        TreeItem("Locked", disabled=True, key="locked"),
    ])
    root = tree.build()
    theme = tree.theme
    folder, locked = root.children

    assert root.background == theme.surface_container_low
    assert folder.focus_ring_color == theme.focus
    assert folder.focus_ring_width == 2.0
    assert folder.accessibility_actions == ("activate",)
    folder.on_pointer_enter(None)
    assert folder.background == theme.surface_container_low
    folder.on_pointer_down(None)
    assert folder.background == theme.surface_container_high
    folder.on_pointer_up(None)
    assert folder.background == theme.surface_container_low
    folder.on_pointer_leave(None)
    assert folder.background is None

    assert locked.focus_ring_color is None
    assert locked.on_click is None


def test_accordion_uses_vector_chevron_for_disclosure_state():
    from yuktara_ui.native import Accordion, AccordionItem

    root = Accordion([AccordionItem("Details", Label("Content"))]).build()
    header = root.children[0].children[0]
    assert header.children[1].paint_callback is not None
    header.on_click(None)
    assert root.children[0].children[0].children[1].paint_callback is not None


def test_tree_view_supports_collapsed_items_and_disabled_nodes():
    tree = TreeView([
        TreeItem("Root", children=(TreeItem("Child"),), key="root"),
        TreeItem("Locked", disabled=True, key="locked"),
    ])
    root = tree.build()
    assert len(root.children) == 2
    root.children[1].on_click if root.children[1].on_click else None
    assert tree.selected is None


def test_scroll_view_validates_axis():
    with pytest.raises(ValueError):
        ScrollView(Label("bad"), axis="diagonal").build()


def test_file_picker_routes_open_result_to_button_and_callback():
    class FakeDialogService:
        def show_open_file_dialog(self, callback, **kwargs):
            self.kwargs = kwargs
            callback(("/tmp/notes.pdf",), 0)

    changes = []
    service = FakeDialogService()
    picker = __import__("yuktara_ui.native", fromlist=["FilePicker"]).FilePicker(
        service, filters=(("PDF files", "pdf"),), on_change=changes.append,
    )
    button = picker.build()
    button.on_click(None)
    assert picker.value == ("/tmp/notes.pdf",)
    assert button.text == "/tmp/notes.pdf"
    assert changes == [("/tmp/notes.pdf",)]
    assert service.kwargs["filters"] == (("PDF files", "pdf"),)


def test_file_picker_supports_save_and_folder_modes():
    class FakeDialogService:
        def show_save_file_dialog(self, callback, **kwargs):
            self.mode = "save"
            callback(("/tmp/report.docx",), 0)

        def show_open_folder_dialog(self, callback, **kwargs):
            self.mode = "folder"
            callback(("/tmp/documents",), -1)

    service = FakeDialogService()
    save = __import__("yuktara_ui.native", fromlist=["FilePicker"]).FilePicker(service, mode="save").build()
    save.on_click(None)
    folder = __import__("yuktara_ui.native", fromlist=["FilePicker"]).FilePicker(service, mode="folder").build()
    folder.on_click(None)
    assert service.mode == "folder"


def test_file_picker_validation_and_error_callback():
    from yuktara_ui.native import FilePicker

    class Service:
        def show_open_file_dialog(self, callback, **kwargs):
            callback(None, -1)

    errors = []
    picker = FilePicker(Service(), on_error=lambda: errors.append("error"))
    button = picker.build()
    button.on_click(None)
    assert errors == ["error"]
    with pytest.raises(ValueError):
        FilePicker(Service(), mode="image")


def test_sdl3_file_dialog_results_are_marshaled_to_window_thread():
    import ctypes
    import threading
    from yuktara_ui.native.platform.sdl3 import SDL3Window

    class FakeFunction:
        def __init__(self):
            self.args = None
            self.restype = None
            self.argtypes = None

        def __call__(self, *args):
            self.args = args

    class FakeLibrary:
        def __init__(self):
            self.SDL_ShowOpenFileDialog = FakeFunction()

    window = SDL3Window()
    window._lib = FakeLibrary()
    window._opened = True
    window._window = ctypes.c_void_p(123)
    window._thread_id = threading.get_ident()
    delivered = []
    window.show_open_file_dialog(
        lambda paths, selected_filter: delivered.append((paths, selected_filter)),
        filters=(("Text", "txt;md"),), allow_many=True,
    )
    c_callback = window._lib.SDL_ShowOpenFileDialog.args[0]
    file_list = (ctypes.c_char_p * 2)(b"/tmp/readme.md", None)
    c_callback(None, file_list, 0)
    assert delivered == []
    assert window.process_file_dialog_results() == 1
    assert delivered == [(("/tmp/readme.md",), 0)]
    assert window._lib.SDL_ShowOpenFileDialog.args[-1] is True


def test_sdl3_file_dialog_can_report_cancel_and_error():
    import ctypes
    import threading
    from yuktara_ui.native.platform.sdl3 import SDL3Window

    class FakeFunction:
        def __call__(self, *args):
            self.args = args

    class FakeLibrary:
        SDL_ShowSaveFileDialog = FakeFunction()

    window = SDL3Window()
    window._lib = FakeLibrary()
    window._opened = True
    window._window = ctypes.c_void_p(123)
    window._thread_id = threading.get_ident()
    results = []
    window.show_save_file_dialog(lambda paths, index: results.append((paths, index)))
    cancel_callback = window._lib.SDL_ShowSaveFileDialog.args[0]
    empty = (ctypes.c_char_p * 1)(None)
    cancel_callback(None, empty, -1)
    assert window.process_file_dialog_results() == 1

    window.show_save_file_dialog(lambda paths, index: results.append((paths, index)))
    error_callback = window._lib.SDL_ShowSaveFileDialog.args[0]
    error_callback(None, None, -1)
    assert window.process_file_dialog_results() == 1
    assert results == [((), -1), (None, -1)]


def test_file_picker_is_exposed_by_public_native_all():
    import yuktara_ui.native as native

    assert "FilePicker" in native.__all__
    assert native.FilePicker.__name__ == "FilePicker"



def test_file_picker_normalizes_single_string_result_to_one_path():
    from yuktara_ui.native import FilePicker

    class Service:
        def show_open_file_dialog(self, callback, **kwargs):
            callback("/tmp/single.txt", 0)

    changes = []
    picker = FilePicker(Service(), on_change=changes.append)
    button = picker.build()
    button.on_click(None)

    assert picker.value == ("/tmp/single.txt",)
    assert button.text == "/tmp/single.txt"
    assert changes == [("/tmp/single.txt",)]


def test_file_picker_rejects_invalid_result_paths_and_default_location():
    from yuktara_ui.native import FilePicker

    class Service:
        def show_open_file_dialog(self, callback, **kwargs):
            pass

    picker = FilePicker(Service())
    with pytest.raises(ValueError, match="path strings"):
        picker._completed(("/tmp/valid.txt", None))
    with pytest.raises(ValueError, match="default_location"):
        FilePicker(Service(), default_location="")



def test_scaffold_wraps_content_and_fab_without_mutating_caller_nodes():
    from yuktara_ui.native import Scaffold

    content = LayoutNode.box(width=120, height=80)
    fab = LayoutNode.box(width=56, height=56)
    original_content_state = (content.weight, content.position, content.width, content.height)
    original_fab_state = (fab.weight, fab.position, fab.width, fab.height)
    root = Scaffold(content, floating_action_button=fab).build()

    assert (content.weight, content.position, content.width, content.height) == original_content_state
    assert (fab.weight, fab.position, fab.width, fab.height) == original_fab_state
    assert root.kind == "column"
    stack = root.children[0]
    assert stack.kind == "stack"
    assert stack.children[1].position == "absolute"


def test_scaffold_rejects_invalid_theme_at_construction():
    from yuktara_ui.native import Scaffold

    with pytest.raises(TypeError, match="NativeTheme"):
        Scaffold(Label("Content"), theme=object())


def test_data_table_wraps_cells_and_validates_selection_contract():
    from yuktara_ui.native import DataTable, NativeTheme

    cell = LayoutNode.box(width=80, height=24)
    original_weight = cell.weight
    original_width = cell.width
    table = DataTable(
        columns=("Name",),
        rows=((cell,),),
        selected_row=0,
        on_row_select=lambda _index: None,
        theme=NativeTheme(),
    ).build()

    assert cell.weight == original_weight
    assert cell.width == original_width == 80
    assert table.children[1].children[0].weight == 1.0
    assert table.children[1].children[0].children[0] is cell

    with pytest.raises(ValueError, match="selected_row"):
        DataTable(columns=("Name",), rows=(("Ada",),), selected_row=1)
    with pytest.raises(TypeError, match="on_row_select"):
        DataTable(columns=("Name",), rows=(("Ada",),), on_row_select="not callable")


def test_data_table_rejects_invalid_theme_and_column_widths():
    from yuktara_ui.native import DataTable

    with pytest.raises(TypeError, match="NativeTheme"):
        DataTable(columns=("Name",), rows=(), theme=object())
    with pytest.raises(ValueError, match="column width"):
        DataTable(columns=("Name",), rows=(), column_widths=(float("inf"),))


def test_composite_widgets_validate_their_theme_inputs():
    from yuktara_ui.native import Accordion, AccordionItem, Badge, DisclosureGroup, GroupBox, Section

    with pytest.raises(TypeError, match="NativeTheme"):
        Badge("Ready", theme=object())
    with pytest.raises(TypeError, match="NativeTheme"):
        Accordion((AccordionItem("Details", Label("Body")),), theme=object())
    with pytest.raises(TypeError, match="NativeTheme"):
        DisclosureGroup("Details", Label("Body"), theme=object())
    with pytest.raises(TypeError, match="NativeTheme"):
        Section(Label("Body"), theme=object())
    with pytest.raises(TypeError, match="NativeTheme"):
        GroupBox(Label("Body"), theme=object())


def test_flow_containers_and_adaptive_layout_validate_their_theme():
    from yuktara_ui.native import AdaptiveLayout, AdaptiveVariant, FlowColumn, FlowRow

    with pytest.raises(TypeError, match="NativeTheme"):
        FlowRow([Label("A")], theme=object())
    with pytest.raises(TypeError, match="NativeTheme"):
        FlowColumn([Label("A")], theme=object())
    with pytest.raises(TypeError, match="NativeTheme"):
        AdaptiveLayout((AdaptiveVariant(0, 0, Label("Compact")),), theme=object())
