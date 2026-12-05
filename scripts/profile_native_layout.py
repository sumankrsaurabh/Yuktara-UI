"""Profile Yuktara's Python layout engine by phase using cProfile.

Run from the repository root:
    python scripts/profile_native_layout.py --rows 500 --iterations 20
    python scripts/profile_native_layout.py --rows 1000 --iterations 30 --top 30 --output benchmark-results/layout-profile.json

This is a call-attribution tool, not a timing benchmark. cProfile adds overhead;
use benchmark_native.py for comparable wall-clock measurements.
"""
from __future__ import annotations

import argparse
import cProfile
import json
import platform
import pstats
import sys
from pathlib import Path

from scripts.benchmark_native import build_tree
from yuktara_ui.native.layout import LayoutEngine, Rect


def profile_phase(function, iterations: int, top: int) -> dict:
    profiler = cProfile.Profile()
    profiler.enable()
    for _ in range(iterations):
        function()
    profiler.disable()

    stats = pstats.Stats(profiler)
    entries = []
    for (filename, line, name), (primitive_calls, total_calls, self_time, cumulative_time, _callers) in stats.stats.items():
        entries.append({
            "function": name,
            "file": filename,
            "line": line,
            "primitive_calls": primitive_calls,
            "total_calls": total_calls,
            "self_time_seconds": self_time,
            "cumulative_time_seconds": cumulative_time,
        })
    entries.sort(key=lambda item: item["cumulative_time_seconds"], reverse=True)
    return {
        "profiled_iterations": iterations,
        "total_calls": stats.total_calls,
        "total_profiled_seconds": stats.total_tt,
        "top_cumulative": entries[:top],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=500)
    parser.add_argument("--iterations", type=int, default=20)
    parser.add_argument("--top", type=int, default=25)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.rows < 1 or args.iterations < 1 or args.top < 1:
        parser.error("--rows, --iterations and --top must be positive")

    root = build_tree(args.rows)
    bounds = Rect(0, 0, 1280, 900)
    engine = LayoutEngine()

    # Warm caches and establish measured sizes before profiling arrange.
    engine.measure(root, bounds_constraints := __import__(
        "yuktara_ui.native.layout", fromlist=["Constraints"]
    ).Constraints(bounds.width, bounds.width, bounds.height, bounds.height))
    engine.arrange(root, bounds)

    profiles = {
        "measure": profile_phase(
            lambda: engine.measure(root, bounds_constraints), args.iterations, args.top
        ),
        "arrange": profile_phase(
            lambda: engine.arrange(root, bounds), args.iterations, args.top
        ),
        "measure_plus_arrange": profile_phase(
            lambda: engine.layout(root, bounds), args.iterations, args.top
        ),
    }
    result = {
        "profile": "yuktara-ui-layout-cprofile",
        "schema_version": 1,
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
        },
        "workload": {
            "rows": args.rows,
            "iterations_per_phase": args.iterations,
            "node_count": 1 + args.rows * 3,
            "viewport": {"width": bounds.width, "height": bounds.height},
        },
        "phases": profiles,
        "notes": [
            "cProfile overhead distorts absolute wall-clock timings.",
            "Use this output to identify call-count and cumulative-time hotspots only.",
            "Use scripts/benchmark_native.py for unprofiled layout timing.",
            "Do not port a function to Rust solely because it appears near the top; verify end-to-end impact and semantic complexity.",
        ],
    }
    payload = json.dumps(result, indent=2)
    print(payload)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
