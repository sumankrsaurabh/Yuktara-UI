"""Forward the public module to its backend implementation."""
from importlib import import_module
import sys

sys.modules[__name__] = import_module("backends." + __name__.split(".")[-1])
