"""Optional artwork helpers installed by the active rendering backend."""
from __future__ import annotations


def _no_alpha_mask(*_args, **_kwargs):
    return None


alpha_mask = _no_alpha_mask

__all__ = ["alpha_mask"]