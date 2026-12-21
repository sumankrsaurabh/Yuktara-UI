"""Package the shared Python runtime and SDL's native Android activity."""
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import shutil
import subprocess
from urllib.request import urlopen
from zipfile import ZipFile

from .targets import bundle, package_root

SDL_VERSION = "3.4.22"
SDL_DIGEST = "803fe14168ce74c638b16a1188d845e893cc52f934795af4cd934861907c3907"


def install_sdl(project, archive):
    if not archive.exists():
        url = (f"https://github.com/libsdl-org/SDL/releases/download/release-{SDL_VERSION}/"
               f"SDL3-devel-{SDL_VERSION}-android.zip")
        with urlopen(url, timeout=90) as response:
            data = response.read()
        if sha256(data).hexdigest() != SDL_DIGEST:
            raise SystemExit("Unexpected SDL Android SDK checksum")
        archive.parent.mkdir(parents=True, exist_ok=True)
        archive.write_bytes(data)
    data = archive.read_bytes()
    if sha256(data).hexdigest() != SDL_DIGEST:
        raise SystemExit(f"SDL Android SDK checksum failed for {archive}")
    with ZipFile(BytesIO(data)) as sdk:
        aar = sdk.read(f"SDL3-{SDL_VERSION}.aar")
        (project / "src/main/assets").mkdir(parents=True, exist_ok=True)
        (project / "src/main/assets/SDL-LICENSE.txt").write_bytes(sdk.read("LICENSE.txt"))
    with ZipFile(BytesIO(aar)) as native:
        (project / "libs").mkdir(exist_ok=True)
        (project / "libs/sdl.jar").write_bytes(native.read("classes.jar"))
        for abi in ("arm64-v8a", "x86_64"):
            target = project / "src/main/jniLibs" / abi
            target.mkdir(parents=True, exist_ok=True)
            library = f"prefab/modules/SDL3-shared/libs/android.{abi}/libSDL3.so"
            (target / "libSDL3.so").write_bytes(native.read(library))


def gradle_executable():
    executable = "gradle.bat" if os.name == "nt" else "gradle"
    installed = shutil.which(executable)
    if installed:
        return installed
    home = Path(os.environ.get("GRADLE_USER_HOME", Path.home() / ".gradle"))
    cached = sorted((home / "wrapper/dists").glob(f"gradle-9.7.1-*/*/gradle-*/bin/{executable}"))
    if not cached:
        raise SystemExit("Install Gradle 9.7.1 on PATH or use its cached Gradle wrapper distribution.")
    return str(cached[0])


def build_android(entry, output):
    project = output / "android-sdl"
    project.mkdir(parents=True, exist_ok=True)
    template = package_root("integrations") / "sdl_android"
    main = project / "src/main"
    (main / "java").mkdir(parents=True, exist_ok=True)
    for config in ("settings.gradle", "build.gradle"):
        shutil.copyfile(template / config, project / config)
    shutil.copyfile(template / "AndroidManifest.xml", main / "AndroidManifest.xml")
    for source in template.glob("*.java"):
        shutil.copyfile(source, main / "java" / source.name)
    install_sdl(project, output / f"SDL3-{SDL_VERSION}-android.zip")
    svg = output / "androidsvg.aar"
    if not svg.exists():
        url = "https://repo.maven.apache.org/maven2/com/caverock/androidsvg-aar/1.4/androidsvg-aar-1.4.aar"
        with urlopen(url, timeout=90) as response:
            svg.write_bytes(response.read())
    if sha256(svg.read_bytes()).hexdigest() != "02a5b08a2b35d2d58eb2eaca9d84ac00fb341da725fdbd653ea3ed130437e95a":
        raise SystemExit(f"AndroidSVG checksum failed for {svg}")
    shutil.copyfile(svg, project / "libs/androidsvg.aar")
    buffer = BytesIO()
    bundle(entry, buffer)
    # Keep the Python sources inside a single asset to avoid stale files on rebuild.
    (main / "assets/yuktara.zip").write_bytes(buffer.getvalue())
    (main / "python").mkdir(exist_ok=True)
    shutil.copyfile(template / "yuktara_entry.py", main / "python/yuktara_entry.py")
    env = os.environ.copy()
    if os.name == "nt" and not env.get("ANDROID_HOME"):
        env["ANDROID_HOME"] = str(Path(env["LOCALAPPDATA"]) / "Android/Sdk")
    subprocess.run([gradle_executable(), "--max-workers=2", "--console=plain", "assembleDebug"],
                   cwd=project, env=env, check=True)
    apk, = (project / "build/outputs/apk/debug").glob("*.apk")
    return apk
