"""Package native Android and iOS apps from a compiled Yuktara screen."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from zipfile import ZipFile

from .targets import package_root
from .mobile_screen import compile_screen, MobileBuildError


def newest(directory, marker):
    options = [p for p in directory.glob("*") if (p / marker).is_file()]
    if not options:
        raise SystemExit(f"No Android SDK {marker} found under {directory}. Set ANDROID_HOME.")
    return max(options, key=lambda p: tuple(map(int, re.findall(r"\d+", p.name))))


def android(document, output):
    home = os.getenv("ANDROID_HOME") or os.getenv("ANDROID_SDK_ROOT")
    sdk = Path(home) if home else Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "Android/Sdk"
    platform = newest(sdk / "platforms", "android.jar") / "android.jar"
    ext = ".exe" if os.name == "nt" else ""
    tools = newest(sdk / "build-tools", "aapt2" + ext)
    template = package_root("integrations") / "mobile"
    output.mkdir(parents=True, exist_ok=True)
    key = output / "debug.keystore"
    apk = output / "yuktara-debug.apk"
    with tempfile.TemporaryDirectory(dir=output) as temp:
        work = Path(temp)

        def run(*args):
            subprocess.run(list(map(str, args)), cwd=work, check=True)

        (work / "assets").mkdir()
        (work / "assets/screen.json").write_text(document, encoding="utf-8")
        (work / "classes").mkdir()
        run(tools / ("aapt2" + ext), "link", "-I", platform, "--manifest",
            template / "AndroidManifest.xml", "-A", "assets", "-o", "base.apk")
        run("javac", "-encoding", "UTF-8", "--release", 8, "-classpath", platform, "-d", "classes",
            template / "MainActivity.java")
        run("java", "-cp", tools / "lib/d8.jar", "com.android.tools.r8.D8",
            "--min-api", 26, "--lib", platform, *sorted((work / "classes").rglob("*.class")))
        with ZipFile(work / "base.apk", "a") as archive:
            archive.write(work / "classes.dex", "classes.dex")
        run(tools / ("zipalign" + ext), "-f", "4", "base.apk", "aligned.apk")
        if not key.exists():
            run("keytool", "-genkeypair", "-keystore", key, "-storepass", "android",
                "-keypass", "android", "-alias", "androiddebugkey", "-keyalg", "RSA",
                "-validity", 3650, "-dname", "CN=Yuktara Local Debug")
        signer = ("java", "-jar", tools / "lib/apksigner.jar")
        run(*signer, "sign", "--ks", key, "--ks-pass", "pass:android",
            "--ks-key-alias", "androiddebugkey", "--out", "signed.apk", "aligned.apk")
        run(*signer, "verify", "--verbose", "signed.apk")
        # TemporaryDirectory uses an owner-only ACL on Windows. Create the
        # distributable in the output directory so it inherits normal read access.
        with tempfile.NamedTemporaryFile(dir=output, delete=False, suffix=".apk") as staged:
            stage = Path(staged.name)
        try:
            shutil.copyfile(work / "signed.apk", stage)
            stage.replace(apk)
        finally:
            stage.unlink(missing_ok=True)
    return apk


def ios(document, output):
    template = package_root("integrations") / "mobile"
    project = output / "Yuktara.xcodeproj"
    project.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(template / "project.pbxproj", project / "project.pbxproj")
    shutil.copyfile(template / "YuktaraApp.swift", output / "YuktaraApp.swift")
    (output / "screen.json").write_text(document, encoding="utf-8")
    return project


def package_mobile(target, entry, output):
    if target not in ("android", "ios"):
        raise ValueError("Unsupported mobile target")
    try:
        document = json.dumps(compile_screen(entry), ensure_ascii=False, allow_nan=False)
    except MobileBuildError as exc:
        raise SystemExit(f"Native {target} build failed: {exc}") from exc
    builder = android if target == "android" else ios
    return builder(document, output.resolve() / target)
