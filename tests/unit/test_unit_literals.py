from pathlib import Path
import sys

import pytest

from dependencies.entry import bundle_source, run_entry, translate_units
from yuktara.app import Activity


def test_unit_tokens_are_literal_and_preserve_source_lines():
    source = """# 24dp is a size
label = "24dp and 14sp"
items = (24dp, 14sp, 1.5dp, -3dp, 0dp)
"""
    result = translate_units(source)
    assert source.splitlines()[:2] == result.splitlines()[:2]
    assert result.count("\n") == source.count("\n")
    assert translate_units("a24dp = 0xFF") == "a24dp = 0xFF"
    assert translate_units("24dpi") == "24dpi"
    assert translate_units("24 dp") == "24 dp"


def test_cli_source_and_bundle_match(tmp_path):
    entry = tmp_path / "sample.py"
    entry.write_text("""
\"""Demo\"""
from __future__ import annotations
from yuktara.ui import Modifier, Text
assert __doc__ == "Demo"
assert Modifier().size(24dp, 40.5dp).content_size() == (24, 40.5)
assert Text("24dp", size=14sp).font_size == 14
assert Modifier().offset(-3dp, 0dp)
""", encoding="utf-8")
    original = sys.modules["__main__"]
    run_entry(entry)
    assert sys.modules["__main__"] is original
    exec(compile(bundle_source(entry), "main.py", "exec"), {})


def test_unit_errors_keep_original_entry_and_restore_main(tmp_path):
    entry = tmp_path / "error.py"
    entry.write_text("from yuktara.ui import Modifier\nModifier().width(24sp)\n", encoding="utf-8")
    original = sys.modules["__main__"]
    with pytest.raises(TypeError, match="dp") as error:
        run_entry(entry)
    assert any(str(frame.path) == str(entry) and frame.lineno == 1 for frame in error.traceback)
    assert sys.modules["__main__"] is original


def test_literal_counter_example(monkeypatch):
    roots = []

    def check_screen(self):
        namespace = vars(sys.modules["__main__"])
        noop = lambda: None  # noqa: E731
        root = namespace["CounterContent"](namespace["CounterState"](), noop, noop, noop)
        roots.append(root)

    monkeypatch.setattr(Activity, "run", check_screen)
    run_entry(Path(__file__).parents[2] / "examples" / "clean_compose_app.py")
    assert roots[0].padding.left == 24
    column = roots[0].children[0]
    assert column.spacing == 12
    assert column.children[0].font_size == 24
    assert column.children[2].spacing == 8

def test_importable_python_uses_units_only_in_size_parameters():
    from yuktara.ui import BorderStroke, Button, Modifier, PaddingValues, RoundedCornerShape, Text

    label = Text("24dp", size="14sp", line_height="20sp")
    assert label.text == "24dp"
    assert (label.font_size, label.text_line_height) == (14, 20)
    button = Button(
        lambda: None, "OK", shape=RoundedCornerShape("12dp"),
        modifier=Modifier().size("96dp", "48dp"),
        content_padding=PaddingValues.symmetric(horizontal="8dp"),
    )
    assert (button.width, button.height, button.radius, button.padding.left) == (96, 48, 12, 8)
    assert Modifier().border("1.5dp", 0xFFFFFFFF).apply(button).border_width == 1.5
    with pytest.raises(TypeError):
        BorderStroke("1sp", 0xFFFFFFFF)
    with pytest.raises(TypeError):
        Text("wrong", size="24dp")
    for invalid in ("24", "24px", "24sp", "3dp extra"):
        with pytest.raises(TypeError):
            Modifier().padding(invalid)


def test_plain_python_bundle_is_unchanged(tmp_path):
    entry = tmp_path / "plain.py"
    source = b'from yuktara.ui import Text\nText("24dp", size="16sp")\n'
    entry.write_bytes(source)
    assert bundle_source(entry) == source
