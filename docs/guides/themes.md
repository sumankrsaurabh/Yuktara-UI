# Themes and composition locals

`core.theme.NativeTheme` is the native theme contract. Pass it explicitly to
`run_app()` or a component, or use `LocalTheme` within a composition provider.
Nested providers shadow a value for their subtree and restore the parent when
the provider exits.

`ColorTheme.to_json()` exports the semantic color roles in the versioned
`yuktara-color-tokens` format. `ColorTheme.from_json()` validates and restores
that format, including a custom value for every declared role. This transfers
semantic colors; typography, spacing, and platform metrics remain properties
of `NativeTheme` and are not included in this file format.

Use semantic theme fields and `LayoutRules` rather than hard-coded colors or
spacing when implementing themed controls. `NativeTheme` and `LocalTheme` are
the only public theme provider APIs.

The cross-platform token migration baseline is documented in
[`design-system/README.md`](../../design-system/README.md), with its initial
contract at [`design-system/tokens/brand.tokens.json`](../../design-system/tokens/brand.tokens.json).
The JSON contract is not yet wired to runtime code generation; the current
Python theme API remains authoritative at runtime until that migration is
implemented and reconciled with the generated defaults.

Run `python examples/yuktara_brand_showcase.py` from the Yuktara UI project
root to inspect the current token-backed controls and their interaction
feedback in the desktop runtime.
