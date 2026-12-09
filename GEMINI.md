# Gemini / Antigravity workspace guidance

This repository's canonical agent instructions are in the root `AGENTS.md`. Read that file first and follow it for all architecture, implementation, testing and repository-safety decisions.

For current Rust status and technical decisions, also consult:
- `docs/rust-migration-plan.md`
- `docs/rust-runtime.md`
- `docs/adr/0002-platform-and-renderer-selection.md`
- `docs/adr/0003-text-stack.md` when working on text

The architecture diagram in `AGENTS.md` distinguishes existing crates from planned crates. Do not create placeholders or claim unimplemented functionality. Keep shared runtime/components in Rust; platform-language bridges are limited to native OS integration. Never merge into `main`, rewrite history, or perform destructive/external actions without explicit approval.
