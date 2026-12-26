"""Context shared while compiling a screen for a native mobile host."""
from contextvars import ContextVar
from typing import Any


mobile_build: ContextVar[Any | None] = ContextVar("mobile_build", default=None)
