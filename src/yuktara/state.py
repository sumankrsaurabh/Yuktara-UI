"""Canonical reactive state, effects, and composition-local APIs."""
from __future__ import annotations

from importlib import import_module
from typing import Any

_LAZY_IMPORTS: dict[str, tuple[str, str]] = {
    "CompositionLocal": ("compose.composition_local", "CompositionLocal"),
    "CompositionLocalProvider": ("compose.composition_local", "CompositionLocalProvider"),
    "DerivedState": ("compose.state", "DerivedState"),
    "LocalRules": ("compose.composition_local", "LocalRules"),
    "LocalTheme": ("compose.composition_local", "LocalTheme"),
    "LocalWindow": ("compose.composition_local", "LocalWindow"),
    "ReadOnlyState": ("yuktara.architecture", "ReadOnlyState"),
    "State": ("compose.state", "State"),
    "composable": ("compose.state", "composable"),
    "derived_state_of": ("compose.state", "derived_state_of"),
    "disposable_effect": ("compose.state", "disposable_effect"),
    "flush_recompositions": ("compose.state", "flush_recompositions"),
    "launched_effect": ("compose.state", "launched_effect"),
    "mutable_state_of": ("compose.state", "mutable_state_of"),
    "remember": ("compose.state", "remember"),
    "remember_state": ("yuktara.ui.lifecycle", "remember_state"),
    "remember_updated_state": ("compose.state", "remember_updated_state"),
    "side_effect": ("compose.state", "side_effect"),
    "snapshot_transaction": ("compose.state", "snapshot_transaction"),
}

__all__ = sorted(_LAZY_IMPORTS)


def __getattr__(name: str) -> Any:
    target = _LAZY_IMPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attr_name = target
    value = getattr(import_module(module_name), attr_name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return list(__all__)
