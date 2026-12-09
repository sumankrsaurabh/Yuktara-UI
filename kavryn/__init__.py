"""Kavryn: a concise declarative Python API for the Yuktara native UI engine.

This is the first public API layer. The existing yuktara/yuktara_ui packages
remain available for compatibility while the Rust runtime is integrated.
"""
from __future__ import annotations

from typing import Callable, TypeVar

from yuktara import (
    Button,
    Card,
    Column,
    Row,
    Stack,
    Text,
    screen as _screen,
)
from yuktara_ui.native.application import run_app
from yuktara_ui.native.core.theme import NativeTheme
from yuktara_ui.native.modifier import Modifier
from yuktara_ui.native.reactivity.state import (
    State,
    mutable_state_of,
    remember as _remember,
)
from yuktara_ui.native.widgets.text_input import TextField as _TextField

try:
    from ._native import engine_name as _engine_name
    from ._native import layout_column as _layout_column
    from ._native import snap_to_pixel as _snap_to_pixel
except ImportError:
    _engine_name = None
    _layout_column = None
    _snap_to_pixel = None

T = TypeVar("T")

# Friendly names for the first release of the API.
KavrynTheme = NativeTheme


def Composable(function=None, *, key: str | None = None):
    """Mark a normal Python function as a reactive UI screen."""
    if function is None:
        return lambda fn: _screen(fn, key=key)
    return _screen(function, key=key)


def remember(factory: Callable[[], T], *keys: object) -> T:
    """Keep a value between recompositions of the current Composable."""
    return _remember(factory, *keys)


def remember_state(initial: T) -> State[T]:
    """Create observable state that survives recomposition."""
    return _remember(lambda: mutable_state_of(initial))


def native_engine_available() -> bool:
    """Return True when the optional PyO3 extension is installed."""
    return _engine_name is not None


def native_engine_name() -> str:
    """Describe the native engine or report that the optional bridge is absent."""
    return _engine_name() if _engine_name is not None else "Rust extension not installed"


def snap_to_pixel(value: float, scale: float) -> float:
    """Snap a logical coordinate using the Rust bridge when it is installed."""
    if _snap_to_pixel is None:
        raise RuntimeError(
            "The optional Rust extension is not installed. Build it with "
            "maturin from crates/kavryn-python."
        )
    return _snap_to_pixel(value, scale)


def TextField(
    value: str = "",
    *,
    placeholder: str = "",
    on_change: Callable[[str], None] | None = None,
    **kwargs,
):
    """Create a native single-line text input."""
    return _TextField(
        value=value,
        placeholder=placeholder,
        on_change=on_change,
        **kwargs,
    ).build()


def TextArea(
    value: str = "",
    *,
    placeholder: str = "",
    on_change: Callable[[str], None] | None = None,
    **kwargs,
):
    """Create a native multiline text input."""
    return _TextField(
        value=value,
        placeholder=placeholder,
        on_change=on_change,
        multiline=True,
        **kwargs,
    ).build()


__all__ = [
    "Button", "Card", "Column", "Composable", "KavrynTheme", "Modifier",
    "NativeTheme", "Row", "Stack", "State", "Text", "TextArea", "TextField",
    "mutable_state_of", "native_engine_available", "native_engine_name", "native_layout_column",
    "remember", "remember_state", "run_app", "snap_to_pixel",
]
