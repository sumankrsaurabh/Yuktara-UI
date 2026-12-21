# ADR-002: NativeTheme Owns Component Styling

**Status:** Accepted for pre-publication API cleanup.  
**Date:** 2026-12-16

## Decision

`core.theme.NativeTheme` is the only theme value accepted by native
components, `DesktopApp`, and `run_app`. `compose.composition_local.LocalTheme`
provides scoped theme inheritance. The old process-global theme implementation
and import aliases were removed before publication.

Brand palettes and color-scheme resolution remain in `themes.colors` and
`core.colors`; these modules provide data and factories for `NativeTheme`, not
an alternate theme provider.

## Consequences

- New component code receives a `NativeTheme` explicitly or through
  `LocalTheme`.
- There is no process-global theme state or implicit conversion path.
- Theme changes are scoped to an application or composition subtree.
- Public API tests reject removed theme aliases and modules.
