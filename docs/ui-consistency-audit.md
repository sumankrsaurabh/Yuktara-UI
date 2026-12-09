# Yuktara UI consistency audit — integration branch

## Verified in this integration branch
- The continuous-corner path is exposed through `_continuous_corner_path`.
- Seven rounded-rendering call sites in `renderer.py` now route through that shared helper.
- The legacy sampled `_superellipse_path` remains defined for compatibility, but is not called by those production draw paths.
- The shared shape math defines a minimum radius and a Material 3-inspired shape scale; the generated token module keeps `TOKEN_SHAPE_NONE` as a compatibility alias to the smallest radius.
- The focused geometry tests pass in the extracted patch environment.

## Remaining work before claiming complete design-system unification
1. Audit every component's radius source. Several layout and component APIs still accept literal radii; migrate them to the canonical shape resolver without breaking public APIs.
2. Decide whether a zero radius should remain an explicit low-level escape hatch for separators, clipping, and compatibility. Do not globally force a radius onto line-like or intentionally square geometry.
3. Make `design_tokens.json` the single source of truth for generated shape constants and verify the generator is deterministic.
4. Verify all fill, stroke, image clip, focus-ring, shadow, and layer-mask paths use the same continuous geometry where rounded surfaces are intended.
5. Run the full test suite and Skia pixel regression. Review and intentionally update goldens only after visual approval.
6. Validate high-DPI and non-square bounds, including 1x, 1.25x, 1.5x, 2x, and 3x scale factors.

## Release risks
- The project metadata is proprietary; confirm the license and repository policy before any public package release.
- Keep the package version at its current development value until release approval.
- The release workflow allows TestPyPI for manual runs and reserves PyPI publishing for a published GitHub Release.
- Full CI and native rendering were not executed in this patch-only environment.
