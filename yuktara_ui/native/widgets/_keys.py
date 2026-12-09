"""SDL keycode and modifier constants shared by the keyboard-driven controls."""
from __future__ import annotations


# SDL keycodes used by the controls below. SDL3 uses ASCII keycodes for
# printable keys and (1 << 30) | scancode for non-printable navigation keys.
_SDLK_SCANCODE_MASK = 1 << 30

_KEY_BACKSPACE = 8
_KEY_TAB = 9
_KEY_RETURN = 13
_KEY_ESCAPE = 27
_KEY_SPACE = 32
_KEY_DELETE = 127

_KEY_KP_ENTER = _SDLK_SCANCODE_MASK | 88
_KEY_LEFT = _SDLK_SCANCODE_MASK | 80
_KEY_RIGHT = _SDLK_SCANCODE_MASK | 79
_KEY_HOME = _SDLK_SCANCODE_MASK | 74
_KEY_END = _SDLK_SCANCODE_MASK | 77
_KEY_UP = _SDLK_SCANCODE_MASK | 82
_KEY_DOWN = _SDLK_SCANCODE_MASK | 81
_KEY_PAGE_UP = _SDLK_SCANCODE_MASK | 75
_KEY_PAGE_DOWN = _SDLK_SCANCODE_MASK | 78

# Common lowercase ASCII shortcut keycodes (SDL3 normalizes letter keycodes to lowercase).
_KEY_A = ord("a")
_KEY_C = ord("c")
_KEY_V = ord("v")
_KEY_X = ord("x")
_KEY_Y = ord("y")
_KEY_Z = ord("z")

_RETURN_KEYS = frozenset({_KEY_RETURN, _KEY_KP_ENTER})
_ACTIVATE_KEYS = frozenset({_KEY_RETURN, _KEY_KP_ENTER, _KEY_SPACE})

# SDL3 key modifier masks (left | right pairs), ignoring lock keys (Num/Caps/Scroll).
_MOD_SHIFT = 0x0003
_MOD_CTRL = 0x00C0
_MOD_ALT = 0x0300
_MOD_GUI = 0x0C00
_MOD_SIGNIFICANT = _MOD_SHIFT | _MOD_CTRL | _MOD_ALT | _MOD_GUI


def _has_shift(mod: int) -> bool:
    return bool(mod & _MOD_SHIFT)


def _has_ctrl(mod: int) -> bool:
    return bool(mod & _MOD_CTRL)


def _has_alt(mod: int) -> bool:
    return bool(mod & _MOD_ALT)


def _has_gui(mod: int) -> bool:
    return bool(mod & _MOD_GUI)


def _has_primary_shortcut(mod: int) -> bool:
    """Return True when Ctrl (Windows/Linux) or Command/GUI (macOS) is held."""
    return bool(mod & (_MOD_CTRL | _MOD_GUI))


def _unmodified(mod: int) -> bool:
    """Return True when no Shift/Ctrl/Alt/GUI modifier is held (ignoring Caps/NumLock)."""
    return (mod & _MOD_SIGNIFICANT) == 0