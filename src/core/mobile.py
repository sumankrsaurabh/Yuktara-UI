"""Scoped capture for the ahead-of-time mobile screen compiler."""
from contextvars import ContextVar


mobile_build = ContextVar("yuktara_mobile_build", default=None)
