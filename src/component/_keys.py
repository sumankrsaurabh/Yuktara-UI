"""SDL-compatible key constants used by native component handlers."""
_KEY_RETURN = 13
_KEY_ESCAPE = 27
_KEY_BACKSPACE = 8
_KEY_TAB = 9
_KEY_SPACE = 32
_KEY_DELETE = 127
_KEY_RIGHT = 1073741903
_KEY_LEFT = 1073741904
_KEY_DOWN = 1073741905
_KEY_UP = 1073741906
_KEY_HOME = 1073741898
_KEY_END = 1073741901
_KEY_PAGE_UP = 1073741899
_KEY_PAGE_DOWN = 1073741902
_MOD_SHIFT = 0x0003
_MOD_CTRL = 0x00C0
_ACTIVATE_KEYS = frozenset({_KEY_RETURN, _KEY_SPACE})


def _unmodified(modifiers: int) -> bool:
    return modifiers == 0


__all__ = [name for name in globals() if name.startswith("_KEY_") or name.startswith("_MOD_") or name in {"_ACTIVATE_KEYS", "_unmodified"}]
