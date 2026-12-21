# Validation baseline

The supported development bootstrap is:

```bash
python -m venv .venv
python -m pip install -e ".[dev]"
python -m pytest -q tests/unit
python -m compileall -q src tests
python -m ruff check src tests
python -m mypy
```

The CI matrix currently covers Windows, macOS, and Ubuntu with Python 3.10
through 3.15. It builds a wheel from the checked out source and uploads the
commit, interpreter, platform, and resolved dependency list for every matrix
job. CI rejects a dirty checkout before running validation.

Ruff gates undefined names and core syntax/style errors (`E4`, `E7`, `E9`)
across `src`, `tests`, and `examples`. Example import-order exceptions are
scoped to files that add the checkout root to `sys.path` before importing the
package. Mypy currently
checks the backend-neutral accessibility, layout, event, rendering-contract,
and reconciliation modules listed in `pyproject.toml`. These are staged gates:
the full source tree still reports existing style and typing debt. Expand both
checks as that debt is removed; do not treat the staged scope as full static
analysis coverage.

The pure-Python unit suite is separate from native, visual, and performance
validation. Those lanes do not yet have executable fixtures in this checkout,
so a green CI run is not evidence of SDL3/Skia, accessibility-provider, visual,
or performance certification. CI dependency artifacts record the exact
resolved environment used by each run; they do not replace a cross-platform
lock file.

CI also runs `examples/custom_layout.py` as an executable check of the public
custom-layout extension contract.
