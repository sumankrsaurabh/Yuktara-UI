"""Build a self-contained browser distribution or launch a desktop entry."""
from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


from dependencies.entry import bundle_source, run_entry


PACKAGES = ("yuktara", "assets", "backends", "component", "components", "compose", "core", "dependencies", "integrations",
            "layout", "reactivity", "rendering", "text", "themes")
PYODIDE_FILES = ("pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm",
                 "python_stdlib.zip", "pyodide-lock.json")


def package_root(package):
    spec = importlib.util.find_spec(package)
    if not spec or not spec.origin:
        raise ImportError(f"Missing Yuktara package {package}")
    return Path(spec.origin).parent


def bundle(entry, destination):
    """Ship only the explicit application file and framework resources."""
    source = bundle_source(entry)
    compile(source, str(entry), "exec", dont_inherit=True)
    with ZipFile(destination, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("main.py", source)
        for package in PACKAGES:
            root = package_root(package)
            for path in sorted(root.rglob("*")):
                if not path.is_file() or path.is_symlink():
                    continue
                if path.suffix != ".py" and not (
                    package == "assets" and (path.suffix in {".ttf", ".svg", ".png"}
                                             or path.name in {"OFL.txt", "NOTICE", "LICENSE"})
                ):
                    continue
                archive.write(path, package + "/" + path.relative_to(root).as_posix())


def build_web(entry, output, tools):
    pyodide = tools / "node_modules" / "pyodide"
    if not (pyodide / "package.json").is_file() or json.loads(
            (pyodide / "package.json").read_text(encoding="utf-8"))["version"] != "0.29.3":
        raise SystemExit(f"Install browser tools with npm install --prefix {tools} pyodide@0.29.3 canvaskit-wasm@0.40.0")
    web = output / "web"
    web.mkdir(parents=True, exist_ok=True)
    for name in PYODIDE_FILES:
        shutil.copyfile(pyodide / name, web / name)
    kit = tools / "node_modules" / "canvaskit-wasm"
    if not (kit / "package.json").exists() or json.loads(
            (kit / "package.json").read_text(encoding="utf8"))["version"] != "0.40.0":
        raise SystemExit(f"Install canvaskit-wasm@0.40.0 and pyodide@0.29.3 under {tools}")
    for name in ("canvaskit.js", "canvaskit.wasm"):
        shutil.copyfile(kit / "bin" / name, web / name)
    shutil.copyfile(package_root("integrations") / "web/index.html", web / "index.html")
    shutil.copyfile(package_root("assets") / "logos/company-logo.svg", web / "company-logo.svg")
    bundle(entry, web / "app.zip")
    media = entry.parent / "assets"
    if media.is_dir():
        for path in media.rglob("*"):
            if path.is_file() and not path.is_symlink():
                target = web / "media" / path.relative_to(media)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
    return web


def launch(args):
    entry = Path(args.entry).resolve(strict=True)
    if args.target in ("windows", "macos", "linux"):
        if sys.platform != {"windows": "win32", "macos": "darwin", "linux": "linux"}[args.target]:
            raise SystemExit("A desktop target must run on its own operating system.")
        sys.path.insert(0, str(entry.parent))
        sys.argv = [str(entry)]
        run_entry(entry)
        return 0
    output, tools = Path(args.output).resolve(), Path(args.tools).resolve()
    if args.target in ("android", "ios"):
        renderer = getattr(args, "mobile_renderer", None)
        if args.target == "android" and renderer != "controls":
            from .android_sdl import build_android
            print(build_android(entry, output))
            return 0
        if args.target == "ios" and renderer == "sdl3":
            raise SystemExit("The iOS SDL3 backend requires an Apple toolchain and is not available yet.")
        from dependencies.mobile import package_mobile
        print(package_mobile(args.target, entry, output))
        return 0
    web = build_web(entry, output, tools)
    if args.command == "run":
        handler = partial(SimpleHTTPRequestHandler, directory=str(web))
        with ThreadingHTTPServer(("127.0.0.1", args.port), handler) as server:
            print(f"Serving http://127.0.0.1:{server.server_port}/", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
    else:
        print(web)
    return 0
