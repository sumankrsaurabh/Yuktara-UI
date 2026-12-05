"""Compare Python and Rust batch-clamping including Python/Rust conversion cost.

Run after building the extension:
    maturin develop --release
    python benchmark.py --sizes 64,1024,16384 --iterations 100 --warmup 10

This is a boundary/kernel microbenchmark, not a UI frame-time benchmark.
"""
from __future__ import annotations

import argparse
import json
import math
import platform
import statistics
import sys
import time

from yuktara_runtime_poc import (
    clamp_dimensions_native,
    clamp_dimensions_python,
    rust_clamp_dimensions,
)


def percentile(samples: list[int], fraction: float) -> int:
    ordered = sorted(samples)
    index = max(0, min(len(ordered) - 1, math.ceil(fraction * len(ordered)) - 1))
    return ordered[index]


def measure(function, widths, minimum, maximum, iterations, warmup):
    for _ in range(warmup):
        function(widths, minimum, maximum)
    samples = []
    for _ in range(iterations):
        started = time.perf_counter_ns()
        function(widths, minimum, maximum)
        samples.append(time.perf_counter_ns() - started)
    return {
        "min": min(samples),
        "median": int(statistics.median(samples)),
        "p95": percentile(samples, 0.95),
        "max": max(samples),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", default="64,1024,16384")
    parser.add_argument("--iterations", type=int, default=100)
    parser.add_argument("--warmup", type=int, default=10)
    args = parser.parse_args()
    sizes = [int(part.strip()) for part in args.sizes.split(",")]
    if not sizes or any(size <= 0 for size in sizes):
        parser.error("--sizes must contain positive integers")
    if args.iterations < 1 or args.warmup < 0:
        parser.error("--iterations must be positive and --warmup non-negative")
    if rust_clamp_dimensions is None:
        parser.error("Rust extension missing; run 'maturin develop --release' first")

    cases = []
    for size in sizes:
        widths = [float((index * 37) % 500) for index in range(size)]
        python_result = clamp_dimensions_python(widths, 8.0, 240.0)
        rust_result = clamp_dimensions_native(widths, 8.0, 240.0)
        if python_result != rust_result:
            raise AssertionError(f"Python/Rust parity failed for batch size {size}")
        cases.append({
            "items": size,
            "python_ns": measure(
                clamp_dimensions_python, widths, 8.0, 240.0,
                args.iterations, args.warmup,
            ),
            "rust_ffi_ns": measure(
                clamp_dimensions_native, widths, 8.0, 240.0,
                args.iterations, args.warmup,
            ),
        })

    print(json.dumps({
        "benchmark": "yuktara-rust-ffi-clamp-poc",
        "schema_version": 1,
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "rust_extension_version": __import__(
                "yuktara_runtime_poc._native", fromlist=["__version__"]
            ).__version__,
        },
        "cases": cases,
        "notes": [
            "Rust timing includes Python list extraction and result conversion.",
            "This numeric kernel is only an FFI/overhead experiment, not a layout-engine proxy.",
            "Run at least three independent trials on the same machine and build mode.",
            "Do not use these results to claim whole-application speedup.",
        ],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
