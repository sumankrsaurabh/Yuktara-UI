# ADR-003: Keep run_app as the High-Level Entry Point

**Status:** Proposed for Framework 2.0; Phase 2 implementation requires approval.  
**Date:** 2026-12-13

## Context

`run_app(screen, ...)` validates a root builder and delegates to `DesktopApp`.
`DesktopApp` creates the SDL3 window and concrete Skia renderer.
`NativeRuntime` owns layout, paint orchestration, input, and runtime lifecycle.
`compose.dsl.Composable.build` and the function-style `@composable` wrapper
both produce nodes callable by the current root-builder path.

## Decision

Keep `run_app` as the single high-level application entry. Keep `DesktopApp` as
the configurable native host and `NativeRuntime` as the lower-level engine.
Do not introduce a mandatory `application()` builder in Phase 1.

## Alternatives considered

- Make `NativeRuntime` the application entry: rejected because callers would
  need to provision window and renderer lifecycle themselves.
- Make `DesktopApp` the only entry: rejected because `run_app` is a useful,
  existing convenience and compatibility surface.
- Add `application(...).run()` as a second required style: rejected for now
  because it duplicates `DesktopApp` configuration without resolving a current
  architectural gap.

## Reasoning and consequences

The layered API is usable today and keeps platform creation out of application
builders. It does not imply that the current composition engine has stable
nested identity. Root builders must return `LayoutNode`; `run_app` remains a
convenience wrapper, not the owner of composition semantics.

## Migration impact

Preserve `run_app` positional and keyword behavior. Add no new required wrapper.
Any future application object must delegate to `DesktopApp` and have
compatibility tests before it is promoted.
