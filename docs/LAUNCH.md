# Yuktara UI launch checklist

Status: integration candidate only. The continuous-corner path is connected to the Skia renderer on the integration branch. The focused geometry suite has passed locally; the full repository CI, native Skia raster tests, and platform smoke tests still need to run.

## Release gates

1. Confirm the distribution license and add a matching LICENSE file. The current project metadata says the source distribution is proprietary; do not publish until the license and README communicate the same terms.
2. Keep version `3.3.0.dev0` until release approval. A beta version such as `3.3.0b1` requires an explicit release decision and synchronized version updates.
3. Confirm the `yuktara-ui` package name and repository URLs before publishing.
4. Run CI, native integration, and Skia visual regression on Windows, macOS, and Linux. Review generated catalogue screenshots and compare all visual goldens.
5. Test installation in a clean environment with `pip install "yuktara-ui[app]"`, then run `python -m yuktara_ui doctor` and the component gallery.
6. Configure PyPI and TestPyPI trusted publishing environments only after repository owners approve the release workflow.
7. Manually dispatching this workflow is TestPyPI-only. Production PyPI publishing is triggered only by a published GitHub Release.

## Known limits to disclose

- Desktop targets only: Windows, macOS, and Linux.
- Python 3.10+; SDL3 and Skia are supplied by the `app` extra.
- GPU rendering remains opt-in and experimental.
- This is a 3.3 development build; public API stability is not guaranteed.
