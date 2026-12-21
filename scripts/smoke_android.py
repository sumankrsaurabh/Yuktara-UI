"""Exercise the installed native portable example on one explicitly selected device."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
import xml.etree.ElementTree as ET


PACKAGE = "com.yuktara.nativepreview"


def check(serial):
    sdk = os.getenv("ANDROID_HOME") or os.getenv("ANDROID_SDK_ROOT")
    adb = shutil.which("adb") or str(Path(sdk or "") / "platform-tools" / "adb")

    def shell(*args):
        return subprocess.check_output([adb, "-s", serial, "shell", *args],
                                       timeout=20, encoding="utf-8", errors="replace")

    def focused():
        focus = [line for line in shell("dumpsys", "window").splitlines() if "mCurrentFocus=" in line]
        if not any(PACKAGE + "/" in line for line in focus):
            raise RuntimeError("Unlock the selected device and open Yuktara Native before testing")

    def controls():
        focused()
        xml = subprocess.check_output(
            [adb, "-s", serial, "exec-out", "uiautomator", "dump", "/dev/tty"],
            timeout=30, encoding="utf-8", errors="replace",
        )
        if "<hierarchy" not in xml or "</hierarchy>" not in xml:
            raise RuntimeError("Android could not capture a stable view hierarchy")
        start = xml.index("<hierarchy")
        end = xml.index("</hierarchy>") + len("</hierarchy>")
        tree = ET.fromstring(xml[start:end])
        return [node.attrib for node in tree.iter("node") if node.get("package") == PACKAGE]

    def tap(node):
        left, top, right, bottom = map(int, re.findall(r"\d+", node["bounds"]))
        focused()
        shell("input", "tap", str((left + right) // 2), str((top + bottom) // 2))
        time.sleep(.3)

    def control(nodes, kind, text=None):
        for node in nodes:
            if node["class"] == "android.widget." + kind and (text is None or node["text"] == text):
                return node
        raise AssertionError(f"Expected visible native {kind} in the portable example")

    nodes = controls()
    if any("WebView" in node["class"] for node in nodes):
        raise AssertionError("Unexpected WebView")
    button = control(nodes, "Button", "Add one")
    counter = next(node for node in nodes if node["class"] == "android.widget.TextView" and node["text"].isdigit())
    tap(button)
    nodes = controls()
    control(nodes, "TextView", str(int(counter["text"]) + 1))
    print("Native button and counter passed", flush=True)
    for kind in ("Switch", "CheckBox"):
        toggle = control(nodes, kind)
        tap(toggle)
        nodes = controls()
        if control(nodes, kind)["checked"] == toggle["checked"]:
            raise AssertionError(f"{kind} did not change")
        print(f"Native {kind} passed", flush=True)
    field = control(nodes, "EditText")
    if field["text"] not in ("", "Type here"):
        raise RuntimeError("Test field contains text. Start a fresh example to exercise text entry.")
    tap(field)
    focused()
    shell("input", "text", "Ada")
    nodes = controls()
    control(nodes, "EditText", "Ada")
    control(nodes, "TextView", "Hello Ada")
    print("Native editor and bound text passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serial", required=True)
    check(parser.parse_args().serial)
