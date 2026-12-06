"""User-scoped, on-demand installer for Google Material Symbols fonts.

Fonts are downloaded only when a Material Symbols family is first requested.
Files are validated and atomically placed in the per-user Yuktara cache; the
operating-system font directories are never modified.
"""
from __future__ import annotations

import os
from pathlib import Path
import tempfile
from urllib.error import URLError
from urllib.request import Request, urlopen

_FONT_FILES = {
    "Material Symbols Outlined": (
        "MaterialSymbolsOutlined[FILL,GRAD,opsz,wght].ttf",
        "https://raw.githubusercontent.com/google/material-design-icons/master/variablefont/MaterialSymbolsOutlined%5BFILL%2CGRAD%2Copsz%2Cwght%5D.ttf",
    ),
    "Material Symbols Rounded": (
        "MaterialSymbolsRounded[FILL,GRAD,opsz,wght].ttf",
        "https://raw.githubusercontent.com/google/material-design-icons/master/variablefont/MaterialSymbolsRounded%5BFILL%2CGRAD%2Copsz%2Cwght%5D.ttf",
    ),
    "Material Symbols Sharp": (
        "MaterialSymbolsSharp[FILL,GRAD,opsz,wght].ttf",
        "https://raw.githubusercontent.com/google/material-design-icons/master/variablefont/MaterialSymbolsSharp%5BFILL%2CGRAD%2Copsz%2Cwght%5D.ttf",
    ),
}
_MAX_FONT_BYTES = 16 * 1024 * 1024
_SFNT_SIGNATURES = (b"\x00\x01\x00\x00", b"OTTO", b"true", b"typ1")


def font_cache_dir() -> Path:
    """Return a writable per-user cache directory on Windows, macOS and Linux."""
    override = os.environ.get("YUKTARA_UI_FONT_CACHE")
    if override:
        return Path(override).expanduser()
    if os.name == "nt":
        root = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
        return root / "Yuktara" / "Yuktara-UI" / "fonts"
    if os.sys.platform == "darwin":
        return Path.home() / "Library" / "Caches" / "Yuktara" / "fonts"
    root = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
    return root / "yuktara-ui" / "fonts"


def _valid_sfnt(data: bytes) -> bool:
    return len(data) >= 12 and data[:4] in _SFNT_SIGNATURES


def ensure_material_symbol_font(family: str, *, timeout: float = 20.0) -> str | None:
    """Return a cached Material Symbols TTF path, installing it on first use.

    Returns None for unknown families. Network, HTTP and filesystem failures
    raise RuntimeError with an actionable message; corrupt or oversized files
    are never installed.
    """
    entry = _FONT_FILES.get(family)
    if entry is None:
        return None
    filename, url = entry
    destination = font_cache_dir() / filename
    if destination.is_file():
        try:
            with destination.open("rb") as cached_file:
                if _valid_sfnt(cached_file.read(16)):
                    return str(destination)
            destination.unlink()
        except OSError:
            pass

    request = Request(url, headers={"User-Agent": "Yuktara-UI font installer"})
    temporary_path = None
    try:
        with urlopen(request, timeout=timeout) as response:
            if response.status != 200:
                raise RuntimeError(f"font server returned HTTP {response.status}")
            declared = response.headers.get("Content-Length")
            if declared and int(declared) > _MAX_FONT_BYTES:
                raise RuntimeError("font file exceeds the 16 MiB safety limit")
            data = response.read(_MAX_FONT_BYTES + 1)
        if len(data) > _MAX_FONT_BYTES:
            raise RuntimeError("font file exceeds the 16 MiB safety limit")
        if not _valid_sfnt(data):
            raise RuntimeError("download did not contain a valid TrueType/OpenType font")
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            mode="wb", dir=destination.parent, prefix=".font-", suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary.write(data)
            temporary.flush()
            os.fsync(temporary.fileno())
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, destination)
        return str(destination)
    except (OSError, URLError, ValueError, RuntimeError) as exc:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        raise RuntimeError(
            f"Could not install {family}. Check the internet connection or "
            "set YUKTARA_UI_FONT_CACHE to a writable directory."
        ) from exc


def install_material_symbol_fonts(styles: tuple[str, ...] | None = None) -> dict[str, str]:
    """Install all three Material Symbols styles, or the requested style names.

    Valid style names are outlined, rounded and sharp.
    """
    selected = styles or ("outlined", "rounded", "sharp")
    families = {
        "outlined": "Material Symbols Outlined",
        "rounded": "Material Symbols Rounded",
        "sharp": "Material Symbols Sharp",
    }
    unknown = set(selected) - set(families)
    if unknown:
        raise ValueError(f"Unknown Material Symbols styles: {', '.join(sorted(unknown))}")
    return {
        style: ensure_material_symbol_font(families[style])
        for style in selected
    }


__all__ = ["ensure_material_symbol_font", "install_material_symbol_fonts", "font_cache_dir"]
