# Python package ecosystem: 30 optional additions

Yuktara UI remains a Python-only public framework. This catalog records 30
additional Python packages exposed through optional dependency groups in
`pyproject.toml`. None is a mandatory runtime dependency. Installing an extra
only makes a package available; it does not silently replace a renderer,
layout engine, event loop, text engine, or public API.

## Package catalog

| # | Package | Extra | Intended use | Adoption rule |
|---:|---|---|---|---|
| 1 | moderngl | `gpu-moderngl` | Python OpenGL resource and shader management | Prototype only; retain current Skia/SDL3 path |
| 2 | glcontext | `gpu-moderngl` | OpenGL context creation for ModernGL | Validate platform/context ownership before use |
| 3 | imageio | `imaging-advanced` | Additional image formats and I/O | Use behind image adapter |
| 4 | aggdraw | `imaging-advanced` | High-quality vector paths on Pillow images | Compare output with Skia |
| 5 | shapely | `vector` | Robust geometry operations and clipping | Use only where geometry operations justify dependency |
| 6 | svgpathtools | `vector` | SVG path parsing and geometry | Keep resvg/Skia as renderer candidates; test path parity |
| 7 | svgwrite | `vector` | Programmatic SVG generation | Use for export/tooling, not frame rendering |
| 8 | python-bidi | `typography-advanced` | Bidirectional text algorithm support | Validate mixed-script shaping and cursor movement |
| 9 | regex | `typography-advanced` | Unicode-aware grapheme and text matching | Prefer for tested Unicode boundaries |
| 10 | arabic-reshaper | `typography-advanced` | Legacy Arabic presentation-form reshaping | Do not use when shaping engine already handles shaping |
| 11 | Pygments | `typography-advanced` | Syntax highlighting for code widgets | Keep highlighting separate from text layout |
| 12 | markdown-it-py | `content-markdown` | Structured Markdown parsing | Convert to Yuktara document nodes; sanitize output |
| 13 | bleach | `content-markdown` | HTML sanitization for imported content | Never treat untrusted markup as trusted UI |
| 14 | coloraide | `color-science` | Color-space conversion and perceptual color operations | Compare against Yuktara OKLCH reference tests |
| 15 | colorspacious | `color-science` | Color-vision and perceptual-space analysis | Primarily design validation/tooling |
| 16 | easing-functions | `motion` | Reusable easing curves | Keep animation clock and frame scheduling framework-owned |
| 17 | platformdirs | `system` | Cross-platform cache/config/data paths | Prefer over hand-written OS path rules |
| 18 | psutil | `system` | Process, memory and system diagnostics | Optional diagnostics; never required for app startup |
| 19 | pyperclip | `system` | Clipboard fallback/helper | Prefer native SDL/platform clipboard adapter when available |
| 20 | rich | `system` | Readable CLI diagnostics and tables | Keep CLI optional; no runtime UI dependency |
| 21 | pydantic | `validation` | Typed configuration and schema validation | Use at configuration boundaries, not every frame |
| 22 | jsonschema | `validation` | JSON theme/token/config schema validation | Use in tooling and CI |
| 23 | pytest-cov | `test-extras` | Test coverage reporting | CI/development only |
| 24 | pytest-xdist | `test-extras` | Parallel test execution | Enable only for tests proven isolation-safe |
| 25 | pytest-timeout | `test-extras` | Detect hung tests | CI/development only |
| 26 | pytest-randomly | `test-extras` | Detect order-dependent tests | CI/development only |
| 27 | Sphinx | `docs` | API/reference documentation | Documentation build only |
| 28 | MkDocs | `docs` | Documentation site generation | Documentation build only |
| 29 | mkdocs-material | `docs` | Documentation site theme | Documentation build only |
| 30 | pre-commit | `quality` | Repeatable local quality hooks | Developer tooling only |

## Installation

Install only the capability group you need:

```bash
python -m pip install "yuktara-ui[gpu-moderngl]"
python -m pip install "yuktara-ui[vector]"
python -m pip install "yuktara-ui[typography-advanced]"
python -m pip install "yuktara-ui[content-markdown]"
python -m pip install "yuktara-ui[test-extras,docs,quality]"
```

Do not install every extra in production. The existing `app` and `full`
extras remain unchanged.

## Engineering constraints

1. The mandatory `dependencies` list remains empty.
2. Every package is imported lazily by an adapter; absence must produce a
   clear capability diagnostic rather than breaking core imports.
3. No package replaces the current SDL3 window/event host, Skia renderer,
   Python layout engine, state runtime, or public component API by installation
   alone.
4. Before an adapter is promoted, record its upstream license, maintenance
   status, supported Python/platform wheels, transitive dependencies, security
   posture, and package size.
5. Add contract tests, visual/pixel regression tests, and platform tests for
   each integration. Benchmark the end-to-end user-visible path.
6. Keep a pure-Python or current-backend fallback wherever practical.
7. Arabic shaping, bidi ordering, grapheme segmentation, and cursor/editing
   semantics must be tested as one integrated text pipeline; do not combine
   overlapping transformations blindly.
8. GPU context ownership remains with the existing platform layer. ModernGL
   must not create a second competing context.
9. This catalog is an integration toolbox, not a claim that all 30 packages
   have already been integrated into Yuktara UI features.

## Promotion checklist

- [ ] Confirm package license and redistribution obligations.
- [ ] Confirm Python 3.10+ and Windows/Linux/macOS compatibility.
- [ ] Check wheel availability and install size on all target platforms.
- [ ] Implement a narrow adapter with lazy optional import.
- [ ] Add missing-package and unsupported-platform tests.
- [ ] Add correctness and visual parity tests.
- [ ] Benchmark against the current implementation.
- [ ] Document user-facing API and fallback behavior.
