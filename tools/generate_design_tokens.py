"""Generate typed Python design-token constants from the DTCG token source."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "yuktara_ui" / "native" / "design_tokens.json"
OUTPUT = ROOT / "yuktara_ui" / "_generated_design_tokens.py"


def _python_value(token_type: str, value: object) -> tuple[str, str]:
    if token_type == "color":
        if not isinstance(value, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?", value):
            raise ValueError(f"Unsupported color token value: {value!r}")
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


def generate() -> None:
    document = json.loads(SOURCE.read_text(encoding="utf-8"))
    tokens: list[tuple[str, str, str]] = []

    def walk(group: dict, path: tuple[str, ...] = ()) -> None:
        if "$value" in group:
            token_type = group.get("$type")
            if not isinstance(token_type, str):
                raise ValueError(f"Token {'.'.join(path)} has no $type")
            python_type, python_value = _python_value(token_type, group["$value"])
            name = "TOKEN_" + "_".join(
                re.sub(r"[^A-Za-z0-9]+", "_", part).strip("_").upper()
                for part in path
            )
            tokens.append((name, python_type, python_value))
            return
        for key, value in group.items():
            if key.startswith("$"):
                continue
            if isinstance(value, dict):
                walk(value, (*path, key))

    walk(document)
    lines = [
        '"""Generated from design_tokens.json; do not edit by hand."""',
        "from typing import Final",
        "",
    ]
    for name, python_type, value in tokens:
        lines.append(f"{name}: Final[{python_type}] = {value}")
    lines.extend(["", "__all__ = ["])
    lines.extend(f'    "{name}",' for name, _, _ in tokens)
    lines.extend(["]", ""])
    OUTPUT.write_text("\n".join(lines), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    generate()
