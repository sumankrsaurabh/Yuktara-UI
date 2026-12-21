# Yuktara design tokens

`tokens/brand.tokens.json` is the first cross-platform token contract. It records the active Yuktara indigo palette and the shared semantic surface, status, spacing, shape, control, typography, and accessibility roles.

## Format rules

- `format` identifies the Yuktara token format. `version` is an integer and changes only when the serialized contract becomes incompatible.
- Token groups use semantic names. Product code must not depend on a raw color value or on a platform-specific generated constant name.
- Color `$value` objects contain explicit `light` and `dark` values. Dimensions use CSS pixel strings as the logical reference values; adapters convert them to the platform's logical unit.
- A token can be added compatibly. Renaming or removing a token requires a migration note and an adapter compatibility window.
- Platform adapters are generated from this contract. Do not hand-edit generated adapters.
- The token file is currently a migration baseline. Before treating it as release-ready, reconcile the remaining generated defaults, add deterministic adapter generation, and validate the token data in CI.

## Current migration seam

Yuktara UI's existing Python API remains the runtime interface for Python applications. This file does not change that API. It establishes the contract that later Python, Compose, and CSS adapters will implement. The active palette values come from the in-progress `themes.colors` palette; older generated defaults still carry a different blue accent and must be reconciled before release.
