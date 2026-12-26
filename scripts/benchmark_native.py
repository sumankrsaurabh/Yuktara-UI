"""Reproducible, dependency-free layout benchmark for Yuktara UI.

Run from the repository root:
    python scripts/benchmark_native.py
    python scripts/benchmark_native.py --sizes 50,250,1000 --iterations 40
    python scripts/benchmark_native.py --workload grid --sizes 250,1000
    python scripts/benchmark_native.py --output benchmark-results/layout.json
"""
from __future__ import annotations

import argparse
import json
import math
import os
import platform
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

from layout import LayoutEngine, LayoutNode, Rect, Size
from layout import _rust_accel


def build_tree(rows: int) -> LayoutNode:
    """Build a deterministic, text-and-control-heavy retained tree."""
    children = []
    for index in range(rows):
        label = f"Settings item {index:04d} — responsive native UI"
        children.append(
            LayoutNode.row(
                LayoutNode("text", text=label, font_size=14),
                LayoutNode.box(width=18, height=18, radius=4, background=0xFF64748B),
                spacing=12,
                height=32,
                cross_align="center",
            )
        )
    return LayoutNode.column(*children, spacing=4, padding=16)


def build_grid(items: int) -> LayoutNode:
    children = [
        LayoutNode.box(intrinsic_size=Size(20 + index % 8, 12 + index % 5))
        for index in range(items)
    ]
    return LayoutNode(
        "grid",
        children,
        grid_columns=4,
        grid_column_gap=6,
        grid_row_gap=4,
    )


def count_nodes(root: LayoutNode) -> int:
    total = 0
    pending = [root]
    while pending:
        node = pending.pop()
        total += 1
        pending.extend(node.children)
    return total


def percentile(values: list[int], fraction: float) -> int:
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, math.ceil(fraction * len(ordered)) - 1))
    return ordered[index]


def benchmark_case(size: int, iterations: int, warmup: int, workload: str) -> dict:
    tracemalloc.start()
    root = build_tree(size) if workload == "rows" else build_grid(size)
    current_bytes, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    node_count = count_nodes(root)
    engine = LayoutEngine()
    bounds = Rect(0, 0, 1280, 900)

    for _ in range(warmup):
        engine.layout(root, bounds)

    samples_ns = []
    for _ in range(iterations):
        started = time.perf_counter_ns()
        engine.layout(root, bounds)
        samples_ns.append(time.perf_counter_ns() - started)

    size_label = "rows" if workload == "rows" else "items"
    return {
        "workload": workload,
        size_label: size,
        "node_count": node_count,
        "iterations": iterations,
        "warmup_iterations": warmup,
        "layout_ns": {
            "min": min(samples_ns),
            "median": int(statistics.median(samples_ns)),
            "mean": int(statistics.fmean(samples_ns)),
            "p95": percentile(samples_ns, 0.95),
            "max": max(samples_ns),
        },
        "tree_memory_bytes": {
            "current_after_build": current_bytes,
            "peak_during_build": peak_bytes,
        },
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", default="25,100,500,1000",
                        help="comma-separated workload sizes (default: 25,100,500,1000)")
    parser.add_argument("--workload", choices=("rows", "grid"), default="rows",
                        help="scene to benchmark (default: rows)")
    parser.add_argument("--iterations", type=int, default=30,
                        help="measured iterations per case (default: 30)")
    parser.add_argument("--warmup", type=int, default=5,
                        help="warmup iterations per case (default: 5)")
    parser.add_argument("--output", type=Path,
                        help="optional path to write the JSON result")
    parser.add_argument("--python-only", action="store_true",
                        help="disable the optional Rust layout path for a Python baseline")
    args = parser.parse_args()
    try:
        args.sizes = [int(value.strip()) for value in args.sizes.split(",")]
    except ValueError as exc:
        parser.error(f"--sizes must be comma-separated positive integers: {exc}")
    if not args.sizes or any(value <= 0 for value in args.sizes):
        parser.error("--sizes must contain positive integers")
    if args.iterations < 1 or args.warmup < 0:
        parser.error("--iterations must be positive and --warmup cannot be negative")
    return args


def main() -> int:
    args = parse_args()
    if args.python_only:
        _rust_accel._native_layout_tree = None
    result = {
        "benchmark": "yuktara-ui-layout",
        "schema_version": 1,
        "environment": {
            "python": sys.version,
            "implementation": platform.python_implementation(),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "cpu_count": os.cpu_count(),
            "native_layout_accelerator": _rust_accel._native_layout_tree is not None,
        },
        "cases": [
            benchmark_case(size, args.iterations, args.warmup, args.workload)
            for size in args.sizes
        ],
        "notes": [
            "Measures LayoutEngine measure+arrange only; it does not measure GPU presentation.",
            "The optional Rust path handles simple box/text/row/column/stack/grid, responsive/adaptive variants, offset/zoom transforms, and non-lazy scroll trees, including explicit grid placement and spans, percentages, absolute children, flex-wrap, weighted children, baseline alignment, and fitted background bounds.",
            "Compare results on the same machine, Python build, power mode and dependency set.",
            "Do not compare absolute timings across different operating systems or hardware.",
        ],
    }
    payload = json.dumps(result, indent=2)
    print(payload)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload + "\n", encoding="utf-8")
        print(f"\nWrote benchmark results to {args.output}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
