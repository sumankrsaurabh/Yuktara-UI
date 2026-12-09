"""Friendly Python-first public API for Yuktara UI.

This facade provides concise, function-style declarative components while keeping
the lower-level yuktara_ui API fully available for existing applications.
"""
from __future__ import annotations

from functools import update_wrapper
from typing import Callable

from yuktara_ui import *  # noqa: F401,F403
from yuktara_ui import __all__ as _native_all
from yuktara_ui import composable as _composable
from yuktara_ui.native.layout import LayoutNode as _LayoutNode
from yuktara_ui.native.widgets.buttons import Button as _ButtonWidget
from yuktara_ui.native.widgets.containers import column as _column
from yuktara_ui.native.widgets.containers import row as _row
from yuktara_ui.native.widgets.containers import stack as _stack
from yuktara_ui.native.widgets.display import Text as _native_text
from yuktara_ui.native.widgets.surfaces import Card as _CardWidget

# Named typography roles can be used as the second positional Text argument.
display = "display"
headline = "headline"
title = "title"
h3 = "h3"
h4 = "h4"
body = "body"
label = "label"
caption = "caption"


def Text(text: str, style: str | None = None, **kwargs):
    """Create themed text; accepts Text("Heading", title) or role="title"."""
    if style is not None:
        if not isinstance(style, str):
            raise TypeError("Text style must be a typography role string")
        if "role" in kwargs and kwargs["role"] != style:
            raise TypeError("Pass either a positional style or role=, not conflicting values")
        kwargs["role"] = style
    return _native_text(text, **kwargs)


def Button(label: str, on_click: Callable | None = None, **kwargs):
    """Create a native button with an optional positional click callback."""
    if "on_click" in kwargs:
        if on_click is not None:
            raise TypeError("Pass on_click either positionally or by keyword")
    else:
        kwargs["on_click"] = on_click
    return _ButtonWidget(label, **kwargs).build()


def Card(*children: object, **kwargs):
    """Create a card from variadic child components."""
    if "children" in kwargs:
        raise TypeError("Pass Card children positionally, not with children=")
    return _CardWidget(children=children, **kwargs).build()


def Column(*children: object, **kwargs):
    """Arrange children vertically."""
    return _column(*children, **kwargs)


def Row(*children: object, **kwargs):
    """Arrange children horizontally."""
    return _row(*children, **kwargs)


def Stack(*children: object, **kwargs):
    """Overlay children in a shared layout area."""
    return _stack(*children, **kwargs)


def screen(function=None, *, key: str | None = None):
    """Mark a function as a reactive native screen.

    A screen is a normal Python function that returns a LayoutNode. The returned
    callable can be passed directly to run_app(), just like @composable.
    """
    def decorate(fn):
        def build_screen(*args, **kwargs):
            node = fn(*args, **kwargs)
            if not isinstance(node, _LayoutNode):
                raise TypeError(
                    f"Screen {fn.__name__} must return a LayoutNode; "
                    "write 'return Column(...)' in the screen function."
                )
            return node

        update_wrapper(build_screen, fn)
        wrapped = _composable(build_screen)
        update_wrapper(wrapped, fn)
        if key is not None:
            def keyed_screen(*args, **kwargs):
                return wrapped(*args, key=key, **kwargs)
            update_wrapper(keyed_screen, fn)
            return keyed_screen
        return wrapped

    if function is None:
        return decorate
    if not callable(function):
        raise TypeError("@screen must decorate a callable")
    return decorate(function)


__all__ = list(dict.fromkeys([
    *_native_all,
    "Text", "Button", "Card", "Column", "Row", "Stack", "screen",
    "display", "headline", "title", "h3", "h4", "body", "label", "caption",
]))
