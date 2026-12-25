"""Curated application-facing Material 3 component API."""
from importlib import import_module as _import_module
from pkgutil import iter_modules as _iter_modules
import sys as _sys

import components as _components
from components.material3 import *  # noqa: F403
from components.material3 import __all__ as __all__

for info in _iter_modules(_components.__path__):
    _sys.modules[f"component.{info.name}"] = _import_module(f"components.{info.name}")
