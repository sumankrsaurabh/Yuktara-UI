"""Compatibility export for the integrated native runtime."""

from .compose.runtime import DesktopApp, NativeRuntime

__all__ = ["NativeRuntime", "DesktopApp"]