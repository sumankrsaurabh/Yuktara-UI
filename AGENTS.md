# Yuktara UI agent guide

This repository contains the Python and Rust UI framework. Work from its root. Keep application-specific behavior in consuming projects. Check the current diff first and preserve unrelated work, including changes in the same file.

## Start here

- Read [ARCHITECTURE.md](ARCHITECTURE.md) for the package map and [the counter example](examples/clean_compose_app.py) for a complete state-to-screen flow.
- Use [pyproject.toml](pyproject.toml) for supported Python versions, packaging, lint rules and the mypy file list. Check [CI](.github/workflows/ci.yml) for platform coverage and release checks. Report measured results instead of copying historical pass counts.
- Reproduce a defect in a focused test before changing behavior. For API changes, exercise a real import and build a screen. Import success alone misses errors in widget construction.
- Use the repository virtual environment. In Windows PowerShell, set `$py = (Resolve-Path .\.venv\Scripts\python.exe).Path` for the commands below. On Unix use `.venv/bin/python`. For a fresh development environment, CI installs `python -m pip install -e ".[dev]"` and runs `python -m pip check`.

## Public API and compatibility

Use the canonical namespaces in new examples and application-facing documentation.

| Namespace | Responsibility |
| --- | --- |
| `yuktara.app` | Activity, AppWindow, DesktopApp, window content and launch |
| `yuktara.ui` | Composables, Modifier, icons and layout containers |
| `yuktara.state` | Observable state, derived values, composition locals, effects and transactions |
| `yuktara.architecture` | UiState, UiViewModel and ReadOnlyState |
| `yuktara.lifecycle` | Lifecycle owners, ViewModel stores, SavedStateHandle and model lookup |
| `yuktara.navigation` | NavHost, controllers, destinations and back-stack entries |
| `yuktara.theme` | NativeTheme, system appearance, typography, layout rules and units |

- Keep `import yuktara` lightweight. Preserve PEP 562 lazy resolution, caching, `__all__`, `__dir__` and normal AttributeError behavior in modules that use them. Test cold imports in a fresh process.
- Preserve existing import paths and signatures across `yuktara.ui.*`, `compose.*`, `component` and `components`. Shared aliases should resolve to the same object. When an intentional incompatibility is requested, document migration steps and update contract tests.
- Public composables return layout nodes or container scopes. Retained widgets in `src/components/` expose `.build()`. Keep the distinction clear. For example, `component.lazy` supplies retained lazy containers, while `yuktara.ui.LazyColumn` is a composable.
- Standardize public sizing with `modifier=Modifier().width(420)`, `.size(...)` or `.fill_max_width()`. Keep intrinsic defaults in the retained widget. Apply modifiers once. Test constrained parents, percentage sizing and padding. Pass Row and Column children positionally, via `content=` or using a scope.
- When adding a widget, check its retained implementation, public adapter in `src/yuktara/ui/_widgets.py` or the owning component module, exports and `WIDGETS` in `src/yuktara/ui/compose.py`, and the preview recipe in `src/components/_studio.py`. Exercise the gallery, controlled callbacks, focus, keyboard behavior and accessibility labels.

## State and lifecycle

1. Define screen snapshots as frozen UiState dataclasses. Freezing is shallow, so avoid mutating nested values in place. Use `.copy(...)` for replacements.
2. Keep intents in UiViewModel. Expose `ui_state.value` and subscriptions to consumers. Use `set_state` for replacement and `update_state` for atomic read-modify-write. Keep reducers short, pure and synchronous. Preserve delegation to `State.update` to avoid lost updates.
3. Pass snapshots and callbacks to stateless composables. Resolve retained models with `view_model` or `saved_state_view_model` under an Activity or navigation entry. An explicit owner must supply the correct store and saved-state handle.
4. Bind small, serializable values once during construction using `bind_saved_state`, a unique key and explicit save and restore functions. The host persists snapshots. Test recreation, isolation between owners and subscription cleanup.
5. Register cleanup with `add_closeable` or a disposable effect. Dispose manually created composition scopes before clearing their owners in tests. Check that later recompositions cannot reach cleared stores.
6. Keep subscriber callbacks and user transforms outside `DerivedState._derived_lock`. Use stable scheduler keys such as `(self, state)` so repeated work coalesces. Repeating animation callbacks need cancellation or a weak node reference and a stop condition.

## Implementation boundaries

| Area | Owning code and invariants |
| --- | --- |
| Runtime and composition | `src/compose/` owns hosting, dispatch, modifiers, animations and navigation. `src/reactivity/` owns observable values, effects, scheduling and reconciliation. Preserve owner-thread recomposition. |
| Layout | `src/layout/` owns geometry, measurement, arrangement and the native bridge. Keep LayoutNode slotted, its LayoutGeometry, LayoutRuntimeState and LayoutPaintCache sidecars, and lazy `_extras`. Register new runtime-owned fields in `_RUNTIME_STATE_FIELDS` in `src/reactivity/reconcile.py`. |
| Design and text | `src/core/` owns shared units, theme, accessibility semantics and document primitives. `src/text/` owns measurement, line breaks, shaping and font caches. Test glyph fallback, mixed scripts and scaled layouts when relevant. |
| Painting and events | `src/rendering/` owns the painter and renderer contracts. `src/integrations/` owns event dispatch and bridges. Keep platform implementation details in `src/backends/`. |
| Rust | `rust/layout_core/` owns layout algorithms. `rust/layout_accel/` exposes PyO3 bindings, native rendering, font operations and window resources. Keep the Python bridge and native signatures synchronized. |

### Platform and native safeguards

- Keep `src/yuktara/ui/window.py` backend-neutral. The [platform boundary test](tests/unit/test_backend_contract.py) scans Python source under `src/` outside `backends/`, including comments and strings, for SDL3, Skia, Pyodide and JS imports.
- Preserve `DesktopApp.renderer_backend="auto"`, desktop OpenGL selection, CPU fallback and explicit backend overrides. Check `resolve_renderer_backend` in `src/backends/sdl3_skia.py` before changing defaults.
- Forward dirty rectangles from `SDL3Window.present` and `RustSkiaRenderer.present_to_sdl` through `present_damage`. Test partial and full redraws, scaling and resize.
- In `LayoutTree::patch_nodes` and `NativeLayoutTree::patch`, validate the entire candidate tree before changing nodes or sidecar flags. Test rejected patches and compare incremental results with a fresh layout.
- Prefer borrowed PyO3 byte buffers and strings in font coverage, shaping, measurement, text and glyph drawing. Use `FontResolver.supports_cluster_file` and `draw_glyph_run_with_font_data` for file-backed fonts. Preserve operation without the optional skia-python fallback.
- Check native pointers with `is_null()` or `require_open()`. Implement Drop for owned resources. Release the GIL with `py.detach(...)` around blocking calls such as SDL_WaitEventTimeout and SDL_DelayPrecise.

## Verification

Run the following from the repository root before finishing. Use the module entry point for mypy if its executable shim fails. Add newly typed modules to the explicit `[tool.mypy].files` list.

```powershell
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $py -m pytest -q tests/unit
.\.venv\Scripts\ruff.exe check src tests examples
& $py -m mypy
```

| Change | Additional checks |
| --- | --- |
| Imports or public widgets | `test_public_api_namespaces.py`, `test_public_api_conformance.py`, `test_compose_api.py`, `test_studio.py` under `tests/unit/` |
| State or lifecycle | `test_clean_architecture.py`, `test_state.py`, `test_saved_state.py`. Include concurrent updates, failure paths and disposal. |
| Renderer, controls or layout | `test_backend_contract.py`, `test_visual_goldens.py` and an appropriate offscreen example. Inspect visual differences before updating expected images. |
| Native code | Run the Rust checks below, rebuild the release extension, verify its loaded path, then rerun the Python suite against that build. |
| Packaging | Check the wheel contents and imports from outside the source tree. Use the CI wheel job as the reference. |

### Rust on Windows

Use an x64 Developer PowerShell with the MSVC environment initialized, or start a developer prompt through `vcvars64.bat` before opening PowerShell. Use the same interpreter for PyO3 and tests. Stop on a failed step so a stale binary cannot be copied.

```powershell
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
$env:PYO3_PYTHON = $py
cargo fmt --manifest-path rust/layout_core/Cargo.toml --check
if ($LASTEXITCODE) { throw "Rust formatting failed" }
cargo test --manifest-path rust/layout_core/Cargo.toml
if ($LASTEXITCODE) { throw "Rust tests failed" }
cargo clippy --manifest-path rust/layout_core/Cargo.toml --all-targets
if ($LASTEXITCODE) { throw "Clippy failed" }
cargo build --release --manifest-path rust/layout_accel/Cargo.toml
if ($LASTEXITCODE) { throw "Native build failed" }
$suffix = & $py -c "import sysconfig; print(sysconfig.get_config_var('EXT_SUFFIX'))"
if ($LASTEXITCODE -or $suffix -notlike '*.pyd') { throw "Check the Python ABI" }
Copy-Item -LiteralPath rust/layout_accel/target/release/_layout_accel.dll -Destination "src/layout/_layout_accel$suffix" -Force
& $py -c "import layout._layout_accel as ext; print(ext.__file__)"
```

The copy command assumes Cargo's default target directory. If the target directory is customized, use the actual build output. Keep other Python ABI builds intact.

### Performance

Use [the runtime baseline](docs/runtime-baseline.md) for scope and methodology. Compare the same machine, interpreter, native build, workload and warmup. Report median and p95 with units. Separate layout, recomposition and rasterization from GPU or display presentation.

```powershell
& $py scripts/benchmark_native.py --workload rows --sizes 25,100,500 --warmup 3 --iterations 20
& $py scripts/benchmark_native_runtime.py --renderer null --sizes 25,100,500 --warmup 3 --iterations 20
& $py scripts/benchmark_native_runtime.py --renderer rust-skia-cpu --sizes 25,100,500 --warmup 3 --iterations 20
```

The null renderer measures orchestration and paint traversal. The Rust CPU renderer includes offscreen rasterization. Neither measures window presentation. Use `scripts/benchmark_sdl3_events.py` for event-path work.

## Handoff

Review the diff for unintended API, generated file and dependency changes. Report what changed, checks actually run, remaining limitations and any migration steps. If sandbox permissions block access to the framework environment or Git index, identify the blocked operation and request only the access needed.
