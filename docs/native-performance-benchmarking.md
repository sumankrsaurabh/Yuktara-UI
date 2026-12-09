# Yuktara UI performance benchmarking

## Purpose

Establish repeatable measurements before changing the runtime, layout engine,
renderer, or introducing native-language acceleration. Performance claims must
be based on measurements from identified hardware and software environments.

## First benchmark: retained layout

Run from the repository root:

```bash
python scripts/benchmark_native.py
python scripts/benchmark_native.py --sizes 50,250,1000 --iterations 40
python scripts/benchmark_native.py --output benchmark-results/layout.json
```

The dependency-free harness builds deterministic text-and-control trees and
measures `LayoutEngine.layout()` (measure + arrange). It reports node counts,
minimum, median, mean, p95 and maximum duration, plus Python-traced tree
construction memory. It does not include Skia drawing, GPU submission, SDL
presentation, or OS compositor latency.

Use the same machine, Python build, power profile, and dependency versions when
comparing before/after results. Run at least three complete trials and compare
the median and p95; do not use a single run as a release gate.

## Runtime benchmark: retained runtime

Run from the repository root:

```bash
python scripts/benchmark_native_runtime.py
python scripts/benchmark_native_runtime.py --sizes 25,100,500 --iterations 30 --warmup 5
python scripts/benchmark_native_runtime.py --output benchmark-results/runtime.json
```

This harness exercises the real `NativeRuntime`, component reconciliation,
layout engine and retained-tree painter with a no-op renderer. It reports
separate wall-time distributions for static render passes, state-driven
recomposition, and viewport resize, alongside the runtime's layout, paint,
frame and measure/arrange diagnostics. It deliberately excludes Skia raster
cost, SDL presentation, GPU execution, and OS compositor latency. Use it to
compare runtime orchestration and tree traversal without conflating those
costs with a graphics driver.

## Runtime diagnostics

A running `NativeRuntime` exposes an immutable diagnostics snapshot through
`runtime.diagnostics`. It records frame count and the most recent, total and
maximum frame, layout, overlay-layout and paint durations in nanoseconds. It
also reports `last_measure_calls` and `last_arrange_calls` for the most recent
render pass, plus cumulative `total_measure_calls` and `total_arrange_calls`.
These counters include root and overlay layout work and quantify how much of
the retained tree the engine visits per frame. Capture these values while
exercising a representative UI on physical hardware. The current render path still performs full-root layout and
painting for each invalidated frame, so these phase timings are the baseline
for deciding whether dirty-subtree layout, display-list caching, or damage
regions are worthwhile.

## Benchmark matrix to add incrementally

| Benchmark | Current status | Measurement |
|---|---|---|
| Retained layout, multiple tree sizes | Available | layout median/p95/max |
| Static render, state recomposition, viewport resize | Available (no-op renderer) | wall time plus layout/paint/frame diagnostics |
| CPU Skia raster | Next | paint duration and pixels rendered |
| OpenGL + Skia GPU | Next | submit/present time, missed frame budget |
| SDL3 event-to-frame latency | Next | input timestamp to presented frame |
| Image decode/cache | Next | decode latency, hit rate, retained bytes |
| Memory under interaction | Next | RSS and traced allocations over time |
| Idle resource use | Next | idle CPU, wakeups and memory |

## Frame-time budgets

Use these as scheduling budgets, not claims about current performance:

| Refresh rate | Total frame budget |
|---:|---:|
| 60 Hz | 16.67 ms |
| 90 Hz | 11.11 ms |
| 120 Hz | 8.33 ms |
| 144 Hz | 6.94 ms |
| 165 Hz | 6.06 ms |
| 240 Hz | 4.17 ms |

The application-side budget must be lower than the total display budget to
leave room for the OS compositor and presentation. Track p50, p95 and p99;
average FPS alone hides stutter.

## Optimization policy

1. Record a reproducible baseline before each optimization.
2. Profile to identify the dominant phase; do not infer bottlenecks from code
   appearance alone.
3. Change one subsystem at a time and retain correctness/golden tests.
4. Compare CPU raster and GPU paths separately; GPU acceleration is not a
   guarantee of lower latency for every workload.
5. Keep caches bounded and report both cache hit rate and retained memory.
6. Do not add Rust solely on the assumption that it will be faster. Require a
   measured hotspot, a stable Python/native boundary, and a benchmark showing a
   material end-to-end improvement.
7. Run correctness tests on all supported Python versions and operating
   systems; run graphics certification on physical Windows, Linux and macOS
   devices before changing the default renderer.

## Current release status

This harness establishes the first layout baseline. It does not yet establish
a complete performance release gate. GPU frame pacing, physical-device
coverage, memory soak tests, and recomposition/render benchmarks remain open.
