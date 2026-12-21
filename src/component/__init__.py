"""Keep existing application imports bound to canonical widget classes."""
from importlib import import_module
from pkgutil import iter_modules
import sys
import components
from components import *  # noqa: F403
from components import __all__ as __all__

for info in iter_modules(components.__path__):
    sys.modules[f"component.{info.name}"] = import_module(f"components.{info.name}")
