"""Benchmark real NativeRuntime work without opening a platform window.

Run from the repository root:
    python scripts/benchmark_native_runtime.py
    python scripts/benchmark_native_runtime.py --sizes 25,100 --iterations 20 --warmup 3
    python scripts/benchmark_native_runtime.py --output benchmark-results/runtime.json

The default no-op renderer measures runtime, layout and paint traversal.
Pass --renderer rust-skia-cpu to include offscreen rasterization. Neither
mode opens a window or measures SDL presentation or GPU execution.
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
from pathlib import Path

from compose.runtime import NativeRuntime
from compose.state import composable, mutable_state_of
from layout import LayoutNode
from rendering import RendererCapabilities


class NullRenderer:
    """Keep renderer calls cheap while preserving the real layout painter path."""

    capabilities = RendererCapabilities(name="native-runtime-benchmark")

    def clear(self, *_args, **_kwargs):
        pass

    def draw_rect(self, *_args, **_kwargs):
        pass

    def draw_text(self, *_args, **_kwargs):
        pass

    def __getattr__(self, _name):
        return lambda *_args, **_kwargs: None


def build_screen(rows: int, revision, *, scope_rows: bool = False):
    children = [LayoutNode("text", text=f"Runtime benchmark revision {revision.value}")]
    for index in range(rows):
        if scope_rows:
            children.append(_benchmark_row(index, key=index))
        else:
            children.append(_build_row(index))
    return LayoutNode.column(*children, spacing=3, padding=12)


def _build_row(index: int):
    return LayoutNode.row(
        LayoutNode("text", text=f"Settings item {index:04d} — native runtime"),
        LayoutNode.box(width=16, height=16, background=0xFF64748B),
        spacing=10,
        height=30,
        cross_align="center",
    )


@composable
def _benchmark_row(index: int):
    return _build_row(index)


def percentile(values: list[int], fraction: float) -> int:
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, math.ceil(fraction * len(ordered)) - 1))
    return ordered[index]


def summarize(samples: list[int]) -> dict:
    return {
        "min": min(samples),
        "median": int(statistics.median(samples)),
        "mean": int(statistics.fmean(samples)),
        "p95": percentile(samples, 0.95),
        "max": max(samples),
    }


def benchmark_case(
    rows: int, iterations: int, warmup: int, *, scope_rows: bool, renderer: str = "null"
) -> dict:
    revision = mutable_state_of(0)

    @composable
    def screen():
        return build_screen(rows, revision, scope_rows=scope_rows)

    if renderer == "rust-skia-cpu":
        from backends.renderer import RenderSize
        from backends.rust_renderer import RustSkiaRenderer
        backend = RustSkiaRenderer(RenderSize(1280, 900))
    elif renderer == "null":
        backend = NullRenderer()
    else:
        raise ValueError(f"Unknown renderer: {renderer}")
    runtime = NativeRuntime(screen, backend, 1280, 900)
    runtime.start()
    samples = {"static_render_wall_ns": [], "state_recompose_wall_ns": [], "resize_wall_ns": []}
    diagnostics = {"layout_ns": [], "paint_ns": [], "frame_ns": [], "measure_calls": [], "arrange_calls": []}

    def record(operation):
        started = time.perf_counter_ns()
        operation()
        elapsed = time.perf_counter_ns() - started
        snapshot = runtime.diagnostics
        samples["static_render_wall_ns" if operation == render else
                "state_recompose_wall_ns" if operation == update_state else
                "resize_wall_ns"].append(elapsed)
        diagnostics["layout_ns"].append(snapshot.last_layout_ns)
        diagnostics["paint_ns"].append(snapshot.last_paint_ns)
        diagnostics["frame_ns"].append(snapshot.last_frame_ns)
        diagnostics["measure_calls"].append(snapshot.last_measure_calls)
        diagnostics["arrange_calls"].append(snapshot.last_arrange_calls)

    def render():
        runtime.render()

    def update_state():
        revision.value += 1

    resize_toggle = [False]

    def resize():
        resize_toggle[0] = not resize_toggle[0]
        runtime.resize(1279 if resize_toggle[0] else 1280, 900)

    try:
        for _ in range(warmup):
            render()
            update_state()
            resize()
        for _ in range(iterations):
            record(render)
            record(update_state)
            record(resize)
        return {
            "rows": rows,
            "node_count": rows * 3 + 2,
            "scoped_rows": scope_rows,
            "iterations_per_scenario": iterations,
            "scenarios_wall_ns": {name: summarize(values) for name, values in samples.items()},
            "last_pass_diagnostics": {
                name: summarize(values) for name, values in diagnostics.items()
            },
            "total_frames": runtime.frame_count,
            "total_recompositions": runtime.recomposition_count,
            "total_component_reconciliations": runtime.reconcile_count,
        }
    finally:
        runtime.stop()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--renderer", choices=("null", "rust-skia-cpu"), default="null")
    parser.add_argument("--sizes", default="25,100,500",
                        help="comma-separated row counts (default: 25,100,500)")
    parser.add_argument("--iterations", type=int, default=20,
                        help="measured iterations per scenario (default: 20)")
    parser.add_argument("--warmup", type=int, default=3,
                        help="warmup iterations per scenario (default: 3)")
    parser.add_argument("--output", type=Path, help="optional JSON output path")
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
    result = {
        "benchmark": "yuktara-ui-native-runtime",
        "schema_version": 1,
        "renderer": args.renderer,
        "environment": {
            "python": sys.version,
            "implementation": platform.python_implementation(),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "cpu_count": os.cpu_count(),
        },
        "cases": [
            benchmark_case(rows, args.iterations, args.warmup, scope_rows=scoped, renderer=args.renderer)
            for rows in args.sizes
            for scoped in (False, True)
        ],
        "notes": [
            "Uses the real NativeRuntime, component reconciliation, layout engine and tree painter.",
            "Rust Skia CPU includes rasterization." if args.renderer == "rust-skia-cpu"
            else "The no-op renderer excludes rasterization.",
            "SDL presentation and GPU execution are excluded.",
            "Resize alternates viewport width by one logical pixel to exercise resize/layout work.",
            (
                "Recomposition totals count RecomposeScope flushes; "
                "component reconciliations are reported separately."
            ),
            "Compare unscoped rows with keyed child scopes; scoped rows reuse unchanged trees.",
            "Compare runs only on the same machine, Python build and dependency set.",
        ],
    }
    payload = json.dumps(result, indent=2)
    print(payload)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload + "\n", encoding="utf-8")
        print(f"\\nWrote benchmark results to {args.output}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
