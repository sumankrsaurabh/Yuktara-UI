"""Smoke tests for the standalone native runtime benchmark CLI."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
BENCHMARK_SCRIPT = REPOSITORY_ROOT / "scripts" / "benchmark_native_runtime.py"


def test_native_runtime_benchmark_cli_emits_valid_json():
    completed = subprocess.run(
        [
            sys.executable,
            str(BENCHMARK_SCRIPT),
            "--sizes", "2",
            "--iterations", "1",
            "--warmup", "0",
        ],
        cwd=REPOSITORY_ROOT,
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )

    result = json.loads(completed.stdout)
    assert result["benchmark"] == "yuktara-ui-native-runtime"
    assert result["schema_version"] == 1
    assert len(result["cases"]) == 1

    case = result["cases"][0]
    assert case["rows"] == 2
    assert case["node_count"] == 8
    assert case["iterations_per_scenario"] == 1
    assert set(case["scenarios_wall_ns"]) == {
        "static_render_wall_ns",
        "state_recompose_wall_ns",
        "resize_wall_ns",
    }
    assert case["scenarios_wall_ns"]["static_render_wall_ns"]["min"] > 0
    assert case["last_pass_diagnostics"]["layout_ns"]["min"] >= 0
    assert case["last_pass_diagnostics"]["paint_ns"]["min"] >= 0
    assert case["total_frames"] >= 4
