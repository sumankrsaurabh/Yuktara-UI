# Performance baseline collection protocol

The main repository already contains two dependency-light benchmark harnesses. Use them as the Python baseline before comparing any native implementation.

## Existing Python baseline commands

Run from the repository root, on the same machine and environment used for later comparisons:

```bash
python scripts/benchmark_native.py --sizes 50,250,1000 --iterations 40 --warmup 10 --output benchmark-results/layout-python.json
python scripts/benchmark_native_runtime.py --sizes 25,100,500 --iterations 40 --warmup 10 --output benchmark-results/runtime-python.json
```

Repeat each command at least three times. Preserve each run as a separate JSON file; do not overwrite the previous run. Record the commit SHA alongside the result.

These harnesses measure:
- Python layout measure + arrange over deterministic retained trees;
- real `NativeRuntime` orchestration, recomposition, resize, layout and no-op painter traversal.

They do not measure Skia rasterization, GPU submission/presentation, SDL event-to-frame latency or OS compositor timing.

## Rust boundary experiment

Build this isolated experiment first:

```bash
cd experiments/rust-runtime-poc
maturin develop --release
python benchmark.py --sizes 64,1024,16384 --iterations 100 --warmup 10
```

The experiment's Rust timing includes Python-to-Rust list extraction and Rust-to-Python result conversion. Its batch-clamping kernel is only a binding/overhead probe. It is not a replacement for either existing UI benchmark.

## Required run metadata

For every trial record:
- repository commit SHA and dirty/clean state;
- OS version, CPU model, architecture and available memory;
- power profile and whether the machine was idle;
- Python version/build and Rust compiler version;
- release/debug mode and dependency versions;
- benchmark command, warmup count, iteration count and raw JSON output.

## Comparison rules

1. Use the same machine and power profile for all candidates.
2. Run at least three independent trials and compare trial medians plus p95.
3. Compare equivalent output sizes and verify exact result parity first.
4. Include conversion and allocation costs in the native measurement.
5. Report layout/runtime, native-kernel and graphics measurements separately.
6. Do not infer GPU or whole-application improvements from a CPU microbenchmark.
7. If the native path does not improve a representative end-to-end workload, retain Python.

## Current status

No benchmark numbers are recorded by this document. The GitHub repository connector can inspect and edit source files but does not execute this project's Python/Rust toolchain on a representative Windows, Linux or macOS machine. The CI workflow validates build and correctness; timing decisions still require controlled runs on the target hardware.
