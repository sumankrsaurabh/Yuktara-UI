# Yuktara UI offscreen performance baseline

29 December 2026, Windows x64, CPython 3.15, Intel family 6 model 94.
Each scenario ran three warmups and 20 measured iterations. Times are in
milliseconds, shown as median / 95th percentile. This sample is for comparing
paths on this machine. It is too small to set release thresholds.

## State update through frame completion

Only the revision label changes. Keyed row scopes retain unchanged rows.
The null renderer includes runtime, layout and paint traversal. The CPU
renderer also rasterizes with Rust Skia. Neither mode measures presentation,
GPU work, real input latency or a virtualized list.

| Rows | Null, ordinary | Null, keyed | CPU, ordinary | CPU, keyed |
| ---: | ---: | ---: | ---: | ---: |
| 25 | 5.93 / 7.62 | 1.59 / 2.41 | 11.03 / 11.86 | 8.19 / 10.12 |
| 100 | 24.92 / 25.74 | 5.64 / 6.90 | 33.29 / 35.14 | 21.82 / 28.07 |
| 500 | 133.62 / 162.98 | 29.75 / 31.53 | 168.77 / 214.71 | 84.35 / 93.36 |

## Layout and drawing

Layout is measured separately on the rows fixture at 1280 x 900. The other
columns use keyed runtime rows. Resize alternates the viewport by one pixel.
These are independent timings and should not be added together.

| Rows | Layout only | Static null frame | Static CPU frame | CPU resize |
| ---: | ---: | ---: | ---: | ---: |
| 25 | 0.034 / 0.038 | 0.12 / 0.25 | 6.17 / 9.24 | 8.33 / 17.14 |
| 100 | 0.138 / 0.754 | 0.29 / 0.38 | 18.44 / 24.83 | 21.76 / 28.94 |
| 500 | 0.653 / 1.190 | 1.51 / 1.89 | 72.76 / 80.05 | 79.38 / 92.16 |

At 500 rows, keyed scopes reduced the median CPU update time by about half.
Static CPU frames still took 72.76 ms. Profile offscreen row painting and
text drawing next. Compare against a virtualized list before changing layout
algorithms. The scope comparison is within this build, with no before-and-after
claim about the new API.

## Reproduce

Run in the framework virtual environment with the native extension installed.
The scripts print JSON timings in nanoseconds.

```powershell
python scripts/benchmark_native.py --workload rows --sizes 25,100,500 --warmup 3 --iterations 20
python scripts/benchmark_native_runtime.py --renderer null --sizes 25,100,500 --warmup 3 --iterations 20
python scripts/benchmark_native_runtime.py --renderer rust-skia-cpu --sizes 25,100,500 --warmup 3 --iterations 20
```
