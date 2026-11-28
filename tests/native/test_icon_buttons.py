from yuktara_ui.native.layout import Rect
from yuktara_ui.native.widgets.core import FloatingActionButton, IconButton
from yuktara_ui.native.theme import NativeTheme


def test_icon_button_uses_vector_paint_instead_of_font_glyph():
    node = IconButton("menu", "Open navigation").build()
    assert node.text is None
    assert callable(node.paint_callback)
    assert node.accessibility_label == "Open navigation"
    assert node.accessibility_role == "button"


def test_icon_button_legacy_back_arrow_paints_back_path():
    from unittest.mock import MagicMock

    node = IconButton("←", "Back").build()
    renderer = MagicMock()

    node.paint_callback(renderer, node)

    renderer.canvas.drawPath.assert_called_once()
    renderer.canvas.drawCircle.assert_not_called()


def test_filled_icon_button_paints_with_on_primary_foreground():
    from unittest.mock import MagicMock

    theme = NativeTheme()
    node = IconButton("add", "Create", variant="filled", theme=theme).build()
    renderer = MagicMock()

    node.paint_callback(renderer, node)

    assert node.background == theme.primary
    assert renderer._module.return_value.Paint.call_args.kwargs["Color"] == theme.on_primary


def test_extended_fab_paints_vector_icon_and_keeps_label_centered():
    from unittest.mock import MagicMock

    node = FloatingActionButton("Create", icon="add", extended=True).build()
    assert node.text == "Create"
    assert node.text_align == "start"
    assert node.padding.left > node.padding.right
    assert node.padding.top == node.padding.bottom > 0

    node.bounds = Rect(10, 20, 180, 56)
    renderer = MagicMock()
    node.paint_callback(renderer, node)

    assert renderer.canvas.drawLine.call_count == 2


def test_icon_button_preserves_disabled_accessibility_state():
    node = IconButton("search", "Search", disabled=True).build()
    assert node.text is None
    assert node.accessibility_disabled is True
    assert node.on_click is None


def test_icon_button_uses_theme_metrics_for_square_touch_target():
    theme = NativeTheme()
    node = IconButton("add", "Create", theme=theme).build()
    assert node.width == theme.control_height_medium
    assert node.min_width == theme.control_height_medium

from yuktara_ui.native.widgets.core import Button


def test_button_labels_are_centered_with_symmetric_vertical_insets():
    node = Button("Primary").build()
    assert node.text_align == "center"
    assert node.padding.top == node.padding.bottom
    assert node.padding.top > 0
