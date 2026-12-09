"""Compatibility export for the integrated native runtime."""

from .compose.runtime import DesktopApp, NativeRuntime, RuntimeDiagnostics

__all__ = ["NativeRuntime", "DesktopApp", "RuntimeDiagnostics"]
