"""Compile a Python screen into native view descriptions. No Python runs on the device."""
from __future__ import annotations

from pathlib import Path
import runpy
import sys

import component as ui
from components.text_input import EmailField, NumberField, SecureField, TextArea
from compose.mobile import BindText, Increment
from core.mobile import mobile_build


class MobileBuildError(ValueError):
    pass


class ScreenCompiler:
    def __init__(self):
        self.widgets = {}
        self.document = None

    def record(self, node, widget):
        self.widgets[id(node)] = (node, widget)

    def screen(self, title, root):
        if self.document is not None:
            raise MobileBuildError("Only one root screen is supported per mobile entry")
        ids = {}
        actions = []

        def visit(node):
            if id(node) in ids:
                raise MobileBuildError("Create a separate node for each position in the screen")
            index = len(ids) + 1
            ids[id(node)] = index
            item = {"id": index}
            widget = self.widgets.get(id(node), (None, None))[1]
            if type(widget) in (ui.Row, ui.Column):
                widget = None
            if widget is None:
                if node.kind not in ("row", "column") or node.on_click or node.paint_callback:
                    raise MobileBuildError(f"Unsupported custom mobile layout: {node.kind}")
                p = node.padding
                item.update(kind=node.kind, spacing=node.spacing, padding=[p.left, p.top, p.right, p.bottom],
                            children=[visit(child) for child in node.children])
                return item
            name = type(widget).__name__
            if widget.modifier is not None:
                raise MobileBuildError(f"{name}: mobile modifiers are not supported yet")
            item["disabled"] = bool(getattr(widget, "disabled", False))
            if type(widget) is ui.Text:
                item.update(kind="text", value=widget.text, role=widget.role)
            elif type(widget) is ui.Button:
                if widget.on_selected_change or widget.loading:
                    raise MobileBuildError("Mobile buttons require a simple click action")
                item.update(kind="button", label=widget.label,
                            disabled=widget.disabled or widget.enabled is False or widget.on_click is None)
                if widget.on_click is not None:
                    actions.append((item, widget.on_click, Increment))
            elif type(widget) is ui.ScrollField:
                if widget.mode != "input":
                    raise MobileBuildError("Mobile ScrollField requires input mode")
                numeric = isinstance(widget.value, (int, float)) and not isinstance(widget.value, bool)
                item.update(
                    kind="input",
                    label=widget.label or "",
                    value=str(widget.value),
                    placeholder="",
                    secure=False,
                    multiline=False,
                    readonly=False,
                    limit=None,
                    email=False,
                    numeric=numeric,
                    decimal=isinstance(widget.value, float),
                    signed=widget.minimum is None or widget.minimum < 0,
                )
            elif type(widget) in (
                ui.TextField, ui.OutlinedTextField, TextArea, NumberField, SecureField, EmailField
            ):
                if widget.on_submit:
                    raise MobileBuildError(f"{name}: on_submit requires a runtime callback")
                if widget.password and (widget.value or widget.on_change):
                    raise MobileBuildError("Mobile passwords cannot be prefilled or mirrored")
                item.update(kind="input", label=widget.label or "", value=widget.value,
                            placeholder=widget.placeholder, secure=widget.password,
                            multiline=widget.multiline, readonly=widget.read_only,
                            limit=widget.max_length, email=isinstance(widget, EmailField),
                            numeric=isinstance(widget, NumberField),
                            decimal=getattr(widget, "decimal", False),
                            signed=getattr(widget, "allow_negative", False))
                if widget.on_change is not None:
                    actions.append((item, widget.on_change, BindText))
            elif type(widget) in (ui.Switch, ui.Checkbox):
                if widget.checked is None or getattr(widget, "indeterminate", False):
                    raise MobileBuildError("Mobile toggles require a boolean checked value")
                item.update(kind="switch" if type(widget) is ui.Switch else "checkbox",
                            label=widget.label, checked=widget.checked)
                if widget.on_change is not None:
                    actions.append((item, widget.on_change, BindText))
            else:
                raise MobileBuildError(f"{name} has no native mobile implementation yet")
            return item

        tree = visit(root)
        for item, action, expected in actions:
            if not isinstance(action, expected):
                raise MobileBuildError(
                    f"{item['kind']} cannot run arbitrary Python on mobile. Use compose.mobile.{expected.__name__}."
                )
            target = id(action.target)
            if target not in ids or type(self.widgets.get(target, (None, None))[1]) is not ui.Text:
                raise MobileBuildError("Action target must be a Text node on the same screen")
            item["target"] = ids[target]
            if isinstance(action, Increment):
                item["amount"] = action.amount
            else:
                item["prefix"] = action.prefix
        self.document = {"title": title, "root": tree}


def compile_screen(entry: Path):
    compiler = ScreenCompiler()
    token = mobile_build.set(compiler)
    old_path, old_args = sys.path, sys.argv
    try:
        sys.path = [str(entry.parent), *old_path]
        sys.argv = [str(entry)]
        runpy.run_path(str(entry), run_name="__main__")
    finally:
        sys.path, sys.argv = old_path, old_args
        mobile_build.reset(token)
    if compiler.document is None:
        raise MobileBuildError("Mobile entry must launch a Yuktara screen using run_app or DesktopApp.run")
    return compiler.document
