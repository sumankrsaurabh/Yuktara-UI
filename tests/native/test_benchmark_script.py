"""Smoke tests for the standalone native layout benchmark CLI."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
BENCHMARK_SCRIPT = REPOSITORY_ROOT / "scripts" / "benchmark_native.py"


def test_layout_benchmark_cli_emits_valid_json():
    completed = subprocess.run(
        [
            sys.executable,
            str(BENCHMARK_SCRIPT),
            "--sizes",
            "2",
            "--iterations",
            "1",
            "--warmup",
            "0",
        ],
        cwd=REPOSITORY_ROOT,
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )

    result = json.loads(completed.stdout)
    assert result["benchmark"] == "yuktara-ui-layout"
    assert result["schema_version"] == 1
    assert len(result["cases"]) == 1

    case = result["cases"][0]
    assert case["rows"] == 2
    assert case["node_count"] >= 5
    assert case["iterations"] == 1
    assert case["layout_ns"]["min"] > 0
    assert case["tree_memory_bytes"]["peak_during_build"] >= 0
