# Yuktara UI Rust/Python proof of concept

**Status:** Experimental only. Not part of the Yuktara UI package, install, runtime or public API.

This directory isolates a tiny PyO3 extension so the team can validate the Rust toolchain, Python binding, wheel build and data-conversion costs before considering production integration.

## What it tests

A batch dimension-clamping kernel accepts a Python list of logical widths and two bounds, validates the input, computes the clamped values in Rust and returns an owned Python list.

The Python reference implementation has the same input contract. The benchmark checks exact output parity before timing either implementation.

The measured Rust path includes:
- Python list extraction into owned Rust values;
- validation and numeric work;
- conversion of the result back into Python objects.

This is intentionally a small FFI experiment. It does not model the complete Yuktara layout engine and does not prove that Rust will make the UI faster.

## Build

Requirements: a stable Rust toolchain, Python 3.10+, and a C/C++ build toolchain appropriate to the operating system.

From this directory:

```bash
python -m venv .venv
# Activate the environment using your platform's normal command.
python -m pip install --upgrade pip
python -m pip install maturin==1.16.0 pytest
maturin develop --release
```

## Test

```bash
cargo test
python -m pytest -q
```

## Benchmark

```bash
python benchmark.py --sizes 64,1024,16384 --iterations 100 --warmup 10
```

Run at least three complete trials. Record machine, OS, Python, Rust compiler, release flags and power profile. Compare medians and p95 values. Include the FFI conversion cost; do not report only the Rust inner-loop time.

## Safety boundaries demonstrated

- The Rust kernel receives owned primitive values, not Python object references.
- It does not call Python, create worker threads or access UI/GPU resources.
- Inputs are checked for non-finite and negative values and invalid bounds.
- Errors return as Python `ValueError`.
- No unsafe Rust is written in this experiment.

## Explicit non-goals

- No production package integration.
- No public API changes.
- No changes to SDL3, Skia, composition, state, layout or event dispatch.
- No fallback that silently hides a missing native module.
- No claim of performance improvement until measurements are collected.

## Decision after the experiment

Proceed only if the extension builds reliably for the supported Windows, Linux and macOS targets, behaves identically to the Python reference, and the measured end-to-end workload justifies native complexity. Otherwise retain the Python implementation and document the result.
