# Copilot instructions — Yuktara UI

Before proposing or editing code, read the repository-root `AGENTS.md`. It is the canonical engineering guide for Copilot, Antigravity and other coding agents.

Also read the relevant current architecture documents:
- `docs/rust-migration-plan.md`
- `docs/rust-runtime.md`
- `docs/adr/0002-platform-and-renderer-selection.md`
- `docs/adr/0003-text-stack.md` when working on text

Follow the crate boundaries, platform-independence rules, Rust/MSRV constraints, migration safety rules and verification commands in `AGENTS.md`. Do not assume target-architecture crates exist just because they appear in its diagram. Verify the current source and tests. Keep the Python implementation on `main` untouched, and do not merge the Rust migration branch without explicit owner approval.
