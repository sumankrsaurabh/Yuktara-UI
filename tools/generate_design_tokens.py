"""Generate typed Python design-token constants from the DTCG token source."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "yuktara_ui" / "native" / "design_tokens.json"
OUTPUT = ROOT / "yuktara_ui" / "_generated_design_tokens.py"
TARGET = OUTPUT


class TokenError(ValueError):
    """Raised when the DTCG token source is invalid."""


def _python_value(token_type: str, value: object) -> tuple[str, str]:
    if token_type == "color":
        if not isinstance(value, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?", value):
            raise TokenError(f"color must be #RRGGBB or #RRGGBBAA, got {value!r}")
        raw = value[1:]
        argb = int(raw, 16) | 0xFF000000 if len(raw) == 6 else (
            int(raw[6:] + raw[:6], 16)
        )
        return "int", f"0x{argb:08X}"
    if token_type in {"dimension", "duration"}:
        if not isinstance(value, str):
            raise ValueError(f"Expected a dimension string, got {value!r}")
        match = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)(px|ms)", value)
        if match is None:
            raise ValueError(f"Unsupported dimension token value: {value!r}")
        return "float", match.group(1)
    if token_type == "number" and isinstance(value, (int, float)):
        return ("int" if isinstance(value, int) else "float"), repr(value)
    if token_type == "string" and isinstance(value, str):
        return "str", repr(value)
    raise ValueError(f"Unsupported token type/value: {token_type!r} {value!r}")


def collect(source: Path | None = None) -> list[tuple[str, str, str]]:
    """Collect validated token constants from a DTCG JSON source."""
    path = SOURCE if source is None else Path(source)
    document = json.loads(path.read_text(encoding="utf-8"))
    tokens: list[tuple[str, str, str]] = []
    names: dict[str, tuple[str, ...]] = {}

    def walk(group: dict, path_parts: tuple[str, ...] = ()) -> None:
        if not isinstance(group, dict):
            raise TokenError(f"token group {'/'.join(path_parts)} must be an object")
        if "$value" in group:
            token_type = group.get("$type")
            if not isinstance(token_type, str):
                raise TokenError(
                    f"Token {'.'.join(path_parts)} is missing $type"
                )
            try:
                python_type, python_value = _python_value(token_type, group["$value"])
            except TokenError:
                raise
            except ValueError as exc:
                raise TokenError(str(exc)) from exc
            name = "TOKEN_" + "_".join(
                re.sub(r"[^A-Za-z0-9]+", "_", part).strip("_").upper()
                for part in path_parts
            )
            previous = names.get(name)
            if previous is not None and previous != path_parts:
                raise TokenError(
                    f"token name collides: {'.'.join(previous)} and {'.'.join(path_parts)}"
                )
            names[name] = path_parts
            tokens.append((name, python_type, python_value))
            return
        for key, value in group.items():
            if key.startswith("$"):
                continue
            if not isinstance(value, dict):
                raise TokenError(f"token group {'/'.join((*path_parts, key))} must be an object")
            walk(value, (*path_parts, key))

    walk(document)
    return tokens


def render(tokens: list[tuple[str, str, str]]) -> str:
    """Render validated token constants as Python source."""
    lines = [
        '"""Generated from design_tokens.json; do not edit by hand."""',
        "from typing import Final",
        "",
    ]
    for name, python_type, value in tokens:
        lines.append(f"{name}: Final[{python_type}] = {value}")
    lines.extend(["", "# Backward-compatible alias; sharp corners are not supported.", "TOKEN_SHAPE_NONE: Final[float] = TOKEN_SHAPE_XS", "", "__all__ = ["])
    lines.extend(f'    "{name}",' for name, _, _ in tokens)
    lines.append('    "TOKEN_SHAPE_NONE",')
    lines.extend(["]", ""])
    return "\n".join(lines)


def generate() -> None:
    OUTPUT.write_text(render(collect()), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    generate()
