"""Record the environment used by a CI validation run."""

from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    status = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    if status.strip():
        print("CI checkout is not clean:", file=sys.stderr)
        print(status, file=sys.stderr)
        return 1

    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    dependencies = subprocess.run(
        [sys.executable, "-m", "pip", "freeze", "--all"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()

    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "dependencies.txt").write_text(
        "\n".join(dependencies) + "\n", encoding="utf-8"
    )
    metadata = {
        "commit": commit,
        "ref": os.environ.get("GITHUB_REF"),
        "python": sys.version,
        "platform": platform.platform(),
        "dependencies_file": "dependencies.txt",
    }
    (args.output / "metadata.json").write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
