"""Command-line utilities for Yuktara UI."""
from __future__ import annotations

import argparse
from collections.abc import Mapping, Sequence
from importlib.metadata import PackageNotFoundError, version as pkg_version
import os
import sys


def _package_version() -> str:
    try:
        return pkg_version("yuktara-ui")
    except PackageNotFoundError:
        return "0.0.0+local"


def _cmd_setup(include_dev: bool) -> int:
    from .native.dependencies import DependencyError, setup_all

    try:
        result = setup_all(include_dev=include_dev)
    except KeyboardInterrupt:
        print("\nYuktara UI setup interrupted.", file=sys.stderr)
        return 130
    except (DependencyError, OSError) as exc:
        print(f"Yuktara UI setup failed: {exc}", file=sys.stderr)
        return 1

    print("Yuktara UI dependencies are ready:")
    if isinstance(result, Mapping):
        for name, value in result.items():
            print(f"  {name}: {value}")
    elif result is not None:
        print(f"  {result}")
    return 0


def _cmd_doctor() -> int:
    import importlib.util
    from .native.dependencies import available_sdl3_runtime

    print(f"Yuktara UI {_package_version()} (Python {sys.version.split()[0]})")
    checks = (
        ("Skia Python", "skia"),
        ("PyOpenGL helper (not required by native GPU backend)", "OpenGL"),
        ("HarfBuzz shaping", "uharfbuzz"),
        ("FreeType integration", "freetype"),
        ("Pillow image tools", "PIL"),
        ("resvg SVG integration", "resvg"),
        ("PySDL3 binding (optional)", "sdl3"),
    )
    for label, module_name in checks:
        available = importlib.util.find_spec(module_name) is not None
        status = "installed" if available else "not installed (optional)"
        print(f"  {label}: {status}")
    try:
        sdl_library = available_sdl3_runtime()
    except (OSError, RuntimeError) as exc:
        print(f"  SDL3 C runtime: check failed ({exc})")
    else:
        print(f"  SDL3 C runtime: {sdl_library or 'not found; run `python -m yuktara_ui setup`'}")
    print("  Default renderer: Skia CPU raster")
    print(
        "  OpenGL + Skia GPU renderer: experimental backend implemented; "
        "run the native GPU smoke test to probe hardware compatibility"
    )
    for env_var in ("YUKTARA_UI_NO_AUTO_INSTALL", "YUKTARA_UI_FONT_DIR"):
        value = os.environ.get(env_var)
        if value:
            print(f"  {env_var}={value}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="yuktara-ui",
        description="Command-line utilities for the Yuktara UI native framework.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {_package_version()}",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    setup = commands.add_parser(
        "setup", help="download and verify the native runtime dependencies"
    )
    setup.add_argument(
        "--include-dev",
        action="store_true",
        help="also install the pinned development test runner",
    )

    commands.add_parser(
        "doctor", help="inspect installed native backends and environment configuration"
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.command == "setup":
        return _cmd_setup(include_dev=bool(args.include_dev))
    if args.command == "doctor":
        return _cmd_doctor()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())