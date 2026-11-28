"""Yuktara UI native framework.

The ``yuktara_ui`` import name is retained as a compatibility namespace during the
Yuktara UI product rebrand.

The top-level namespace re-exports the complete public API of
``yuktara_ui.native`` so the two import paths cannot drift apart. Import from
``yuktara_ui.native`` in new code; ``yuktara_ui`` remains for compatibility.
"""
__version__ = "3.3.0.dev0"

from . import native as _native
from .native import *  # noqa: F401,F403  (public API re-export; see __all__)

__all__ = [*_native.__all__, "__version__"]
