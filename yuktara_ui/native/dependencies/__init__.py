"""Automatic native dependency setup for Yuktara UI."""
from .manager import (
    available_sdl3_runtime,
    DependencyError,
    PYTEST_VERSION,
    SDL3_VERSION,
    SKIA_PYTHON_VERSION,
    cache_root,
    ensure_sdl3_runtime,
    ensure_skia_python,
    setup_all,
    system_sdl3_library,
)

__all__ = [
    "DependencyError", "PYTEST_VERSION", "SDL3_VERSION", "SKIA_PYTHON_VERSION",
    "available_sdl3_runtime", "cache_root", "ensure_sdl3_runtime",
    "ensure_skia_python", "setup_all", "system_sdl3_library",
]
