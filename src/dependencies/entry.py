"""Load Python app entries with optional dp and sp literals."""
from __future__ import annotations

import ast
import io
from pathlib import Path
import runpy
import sys
import tokenize
from types import ModuleType


def translate_units(source: str) -> str:
    """Replace adjacent decimal number and unit tokens without changing line numbers."""
    lines = source.splitlines(keepends=True)
    changes: list[tuple[int, int, int, str]] = []
    previous = None
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if (
            token.type == tokenize.NAME and token.string in ("dp", "sp")
            and previous is not None and previous.type == tokenize.NUMBER
            and previous.end == token.start
            and not previous.string.lower().startswith(("0x", "0o", "0b"))
            and not previous.string.lower().endswith("j")
        ):
            row, start = previous.start
            replacement = f"_yuktara_units.{token.string}({previous.string})"
            changes.append((row - 1, start, token.end[1], replacement))
        previous = token
    for index, start, end, replacement in reversed(changes):
        line = lines[index]
        lines[index] = line[:start] + replacement + line[end:]
    return "".join(lines)


def _translated_entry(entry: Path, raw: bytes) -> str | None:
    """Leave standard Python intact, including its encoding and import behavior."""
    if entry.suffix not in (".py", ".yui") or (b"dp" not in raw and b"sp" not in raw):
        return None
    try:
        compile(raw, str(entry), "exec", flags=ast.PyCF_ONLY_AST, dont_inherit=True)
    except SyntaxError:
        with tokenize.open(entry) as stream:
            source = stream.read()
        translated = translate_units(source)
        if source == translated:
            raise
        return translated
    return None


def bundle_source(entry: Path) -> bytes:
    """Return ordinary Python for targets that ship a standalone main.py."""
    raw = entry.read_bytes()
    source = _translated_entry(entry, raw)
    if source is None:
        return raw
    tree = ast.parse(source, filename=str(entry))
    # Module docstrings and future imports must stay first.
    index = 0
    for statement in tree.body:
        if (isinstance(statement, ast.ImportFrom) and statement.module == "__future__") or (
            index == 0 and ast.get_docstring(tree) is not None
        ):
            index = statement.end_lineno or statement.lineno
        else:
            break
    lines = source.splitlines(keepends=True)
    lines.insert(index, "\nfrom core import units as _yuktara_units\n")
    return "".join(lines).encode("utf-8")


def run_entry(entry: Path) -> None:
    """Execute the selected app as __main__, including dataclasses and tracebacks."""
    source = _translated_entry(entry, entry.read_bytes())
    if source is None:
        runpy.run_path(str(entry), run_name="__main__")
        return

    from core import units

    code = compile(source, str(entry), "exec", dont_inherit=True)
    main = ModuleType("__main__")
    main.__file__ = str(entry)
    main.__dict__["_yuktara_units"] = units
    previous = sys.modules["__main__"]
    sys.modules["__main__"] = main
    try:
        exec(code, main.__dict__)
    finally:
        sys.modules["__main__"] = previous
