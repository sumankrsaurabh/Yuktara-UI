# ADR-004: Composition Identity Is Call-Site and Key Based

**Status:** Accepted; implementation is in progress.  
**Date:** 2026-12-13

## Context

`RecomposeScope` tracks state reads, remembered slots, and invalidation.
`@composable` creates a new scope every time its wrapper is invoked.
`compose.dsl.Composable` stores a scope on its object. Neither path currently
defines stable nested call-site identity, keyed reordering, or removed-scope
disposal.

## Decision

For the eventual function-style API, identify a child composition by its
parent scope, stable source call site, and optional explicit key. Preserve its
scope/state while that identity remains in the composition; dispose it when
removed. `key(...)` changes identity only within the containing scope.

Keep the function composition API canonical. The former object-oriented
`Composable` DSL has been removed. Do not claim stable nested identity until
reorder/removal behavior is tested.

## Alternatives considered

- Allocate a new scope per call (current decorator behavior): retained only as
  current behavior, not the identity contract.
- Identify children only by list position: rejected because insertion and
  reordering transfer state to the wrong child.
- Require every user to supply a manual key: rejected as the only mechanism
  because simple static call sites should not require boilerplate.

## Reasoning and consequences

Call-site plus key identity supports familiar declarative composition while
remaining debuggable in Python. It requires a composition context and ordered
slot bookkeeping; no implementation is authorized by this ADR alone.

## Migration impact

Nested-scope identity is being implemented in the function composition API.
Tests cover retention, reorder, key changes, conditional removal, and cleanup.
