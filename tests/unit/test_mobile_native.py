import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import pytest

from components.button import Button
from components.text_input import SecureField
from component import Text
from compose.mobile import BindText, Increment
from core.mobile import mobile_build
from dependencies.mobile_screen import MobileBuildError, ScreenCompiler, compile_screen
from dependencies.targets import launch
from layout import LayoutNode


ENTRY = Path(__file__).resolve().parents[2] / "examples/portable.py"


def test_native_tree_and_portable_actions():
    first = compile_screen(ENTRY)
    assert first == compile_screen(ENTRY)
    assert mobile_build.get() is None
    children = first["root"]["children"]
    by_id = {node["id"]: node for node in children}
    assert len(by_id) == len(children)
    button = next(node for node in children if node["kind"] == "button")
    assert button["amount"] == 1
    assert by_id[button["target"]]["value"] == "0"
    field = next(node for node in children if node.get("label") == "Your name")
    assert by_id[field["target"]]["value"] == "Hello"
    assert {"switch", "checkbox"} <= {node["kind"] for node in children}
    assert any(node.get("numeric") and node["signed"] for node in children)
    result = Text("2").build()
    Increment(result, 3)()
    assert result.text == "5"
    BindText(result, "Hello ")("Ada")
    assert result.text == "Hello Ada"


def test_native_build_rejects_invalid_callbacks_targets_and_secrets():
    for create, message in (
        (lambda: Button("No", on_click=lambda _: None), "arbitrary Python"),
        (lambda: Button("No", on_click=Increment(Text("1").build())), "same screen"),
        (lambda: SecureField(value="placeholder"), "passwords"),
    ):
        compiler = ScreenCompiler()
        token = mobile_build.set(compiler)
        try:
            with pytest.raises(MobileBuildError, match=message):
                compiler.screen("Test", LayoutNode.column(create().build()))
        finally:
            mobile_build.reset(token)


def test_ios_project_is_independent_of_web_tools():
    with TemporaryDirectory(dir=".") as directory:
        output = Path(directory)
        args = SimpleNamespace(target="ios", command="build", entry=ENTRY, output=output,
                               tools=output / "missing")
        assert launch(args) == 0
        ios = output / "ios"
        assert not (output / "web").exists()
        project = (ios / "Yuktara.xcodeproj/project.pbxproj").read_text(encoding="utf-8")
        assert "YuktaraApp.swift" in project and "screen.json" in project
        swift = (ios / "YuktaraApp.swift").read_text(encoding="utf-8")
        assert "import SwiftUI" in swift and "WebKit" not in swift
        assert json.loads((ios / "screen.json").read_text(encoding="utf-8")) == compile_screen(ENTRY)
