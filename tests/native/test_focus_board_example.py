from examples.focus_board import FocusBoard


def _walk(node):
    yield node
    for child in node.children:
        yield from _walk(child)


def _find(root, text):
    return next(node for node in _walk(root) if node.text == text)


def test_focus_board_supports_task_actions_and_project_navigation():
    app = FocusBoard()
    root = app.build()

    _find(root, "Add task").on_click()
    root = app.build()
    assert _find(root, "New focus task 4")

    _find(root, "Done").on_click()
    root = app.build()
    assert _find(root, "Completed")

    _find(root, "Projects").on_click()
    root = app.build()
    assert _find(root, "Yuktara UI")

    _find(root, "Today").on_click()
    root = app.build()
    assert _find(root, "New focus task 4")
