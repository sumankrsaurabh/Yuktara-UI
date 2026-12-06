"""Profile Yuktara's Python layout engine by phase using cProfile.

Run from the repository root:
    python scripts/profile_native_layout.py --rows 500 --iterations 20
    python scripts/profile_native_layout.py --rows 1000 --iterations 30 --top 30 --output benchmark-results/layout-profile.json

This is a call-attribution tool, not a timing benchmark. cProfile adds overhead;
use benchmark_native.py for comparable wall-clock timings.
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
from yuktara_ui.native.layout import Constraints, LayoutEngine, Rect


def profile_phase(function, iterations: int, top: int) -> dict:
    """Profile repeated calls and return the most expensive functions."""
    profiler = cProfile.Profile()
    profiler.enable()
    for _ in range(iterations):
        function()
    profiler.disable()

    stats = pstats.Stats(profiler)
    entries = []
    for (filename, line, name), values in stats.stats.items():
        primitive_calls, total_calls, self_time, cumulative_time, _callers = values
        entries.append({
            "function": name,
            "file": filename,
            "line": line,
            "primitive_calls": primitive_calls,
            "total_calls": total_calls,
            "self_time_seconds": self_time,
            "cumulative_time_seconds": cumulative_time,
        })
    entries.sort(
        key=lambda item: (
            -item["cumulative_time_seconds"],
            item["file"],
            item["line"],
            item["function"],
        )
    )
    return {
        "profiled_iterations": iterations,
        "total_calls": stats.total_calls,
        "total_profiled_seconds": stats.total_tt,
        "top_cumulative": entries[:top],
    }


def main() -> int:
    """Run warm-cache measure, arrange and combined layout profiles."""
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
    constraints = Constraints(bounds.width, bounds.width, bounds.height, bounds.height)

    # Establish a stable warm-cache baseline before collecting call attribution.
    engine.measure(root, constraints)
    engine.arrange(root, bounds)

    phases = {
        "measure_warm_cache": profile_phase(
            lambda: engine.measure(root, constraints), args.iterations, args.top
        ),
        "arrange_warm_cache": profile_phase(
            lambda: engine.arrange(root, bounds), args.iterations, args.top
        ),
        "measure_plus_arrange_warm_cache": profile_phase(
            lambda: engine.layout(root, bounds), args.iterations, args.top
        ),
    }
    result = {
        "profile": "yuktara-ui-layout-cprofile",
        "schema_version": 1,
        "environment": {
            "python": sys.version,
            "implementation": platform.python_implementation(),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
        },
        "workload": {
            "rows": args.rows,
            "iterations_per_phase": args.iterations,
            "node_count": 1 + args.rows * 3,
            "viewport": {"width": bounds.width, "height": bounds.height},
            "cache_state": "warm",
        },
        "phases": phases,
        "notes": [
            "cProfile overhead distorts absolute wall-clock timings.",
            "Warm-cache call attribution does not represent cold layout or invalidation costs.",
            "Use scripts/benchmark_native.py for unprofiled wall-clock timing.",
            "Do not select Rust migration targets from profiler rank alone; verify end-to-end impact and semantic complexity.",
        ],
    }
    payload = json.dumps(result, indent=2)
    print(payload)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload + "\\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
