"""Dependency-free Unicode-aware line-break opportunities.

This module implements a conservative subset of UAX #14 suitable for the
base runtime: spaces, tabs, explicit zero-width break characters, hyphens,
slashes, CJK ideographs, and opening/closing punctuation. It deliberately
keeps non-breaking spaces, word joiners and combining grapheme clusters intact.
For complete locale-specific line breaking, applications may inject a richer
line-break provider into :class:`TextMeasurer`.
"""
from __future__ import annotations

import unicodedata
from collections.abc import Callable


_NON_BREAKING = frozenset({"\u00a0", "\u202f", "\u2011", "\u2060", "\ufeff"})
_GLUED = _NON_BREAKING | frozenset({"\u200d"})
_OPENING = frozenset(
    "([{<\u2018\u201c\u3008\u300a\u300c\u300e\u3010\u3014\u3016\u3018\u301a\u301d\uff08\uff3b\uff5b"
)
_CLOSING = frozenset(
    ")]}>,.!?:;\u2019\u201d\u3001\u3002\u3009\u300b\u300d\u300f\u3011\u3015\u3017\u3019\u301b\uff09\uff3d\uff5d\uff0c\uff0e\uff01\uff1f\uff1b\uff1a\uff05"
)
_HYPHENS = frozenset({"-", "\u2010", "\u2012", "\u2013", "\u2014", "/", "\\"})


def _base(cluster: str) -> str:
    for char in cluster:
        category = unicodedata.category(char)
        if not category.startswith("M") and char not in {"\u200c", "\u200d"}:
            return char
    return cluster[:1]


def _is_ideographic(cluster: str) -> bool:
    char = _base(cluster)
    if not char:
        return False
    code = ord(char)
    return (
        unicodedata.east_asian_width(char) in {"W", "F"}
        and unicodedata.category(char) in {"Lo", "Nl"}
    ) or (
        0x1F000 <= code <= 0x1FAFF
        or 0x20000 <= code <= 0x3FFFF
    )


def _is_alphanumeric(cluster: str) -> bool:
    return any(unicodedata.category(ch)[0] in {"L", "N"} for ch in cluster)


def _is_numeric(cluster: str) -> bool:
    base = _base(cluster)
    return bool(base) and unicodedata.category(base)[0] == "N"


def is_nonbreaking_boundary(left: str, right: str) -> bool:
    """Whether emergency wrapping must preserve a glued Unicode pair."""
    if not isinstance(left, str) or not isinstance(right, str):
        raise TypeError("left and right must be strings")
    return any(char in _GLUED for char in left) or any(char in _GLUED for char in right)


def can_break_between(left: str, right: str) -> bool:
    """Return whether a line may break between two grapheme clusters."""
    if not isinstance(left, str) or not isinstance(right, str):
        raise TypeError("left and right must be strings")
    if not left or not right:
        return False
    if is_nonbreaking_boundary(left, right):
        return False
    if _base(right) in _OPENING:
        return False
    if left.endswith(("\u200b", "\u00ad")):
        return True
    if left.isspace():
        # Keep consecutive horizontal spaces together so lines do not wrap
        # onto a leading space, while still breaking before newlines.
        return right in {"\n", "\r"} or not right.isspace()

    left_base = _base(left)
    right_base = _base(right)
    # Never break immediately after opening punctuation or before closing punctuation.
    if left_base in _OPENING or right_base in _CLOSING:
        return False
    if left_base in _HYPHENS:
        return True
    if _is_ideographic(left) or _is_ideographic(right):
        # Keep punctuation attached to its conventional side while allowing
        # CJK runs and CJK/Latin boundaries to wrap naturally.
        return True
    # Avoid splitting alphabetic and numeric sequences at arbitrary points.
    if _is_alphanumeric(left) and _is_alphanumeric(right):
        return False
    # Keep decimals (3.14), IPs (127.0.0.1), and formatted numbers (1,000) intact.
    if left_base in {".", ",", ":", "/"} and _is_numeric(right):
        return False
    # Break after closing/sentence punctuation when followed by non-closing text.
    if left_base in _CLOSING:
        return True
    return False


def line_break_offsets(
    text: str,
    grapheme_spans: Callable[[str], tuple[tuple[int, int], ...]],
) -> tuple[int, ...]:
    """Return logical code-point offsets where a line break is permitted."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if not callable(grapheme_spans):
        raise TypeError("grapheme_spans must be callable")
    if not text:
        return ()

    text_len = len(text)
    spans = grapheme_spans(text)
    if not spans:
        return (text_len,)

    clusters: list[str] = []
    prev_end = 0
    for span in spans:
        if not isinstance(span, tuple) or len(span) != 2:
            raise TypeError("each grapheme span must be a (start, end) tuple")
        start, end = span
        if (
            isinstance(start, bool)
            or isinstance(end, bool)
            or not isinstance(start, int)
            or not isinstance(end, int)
        ):
            raise TypeError("grapheme span offsets must be ints")
        if start < prev_end or end < start or end > text_len:
            raise ValueError(
                f"invalid grapheme span ({start}, {end}) for text length {text_len}"
            )
        clusters.append(text[start:end])
        prev_end = end

    offsets = [
        spans[index][1]
        for index in range(len(clusters) - 1)
        if can_break_between(clusters[index], clusters[index + 1])
    ]
    offsets.append(text_len)
    return tuple(offsets)


__all__ = ["can_break_between", "is_nonbreaking_boundary", "line_break_offsets"]