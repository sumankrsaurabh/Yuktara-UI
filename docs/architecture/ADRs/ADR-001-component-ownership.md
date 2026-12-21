# ADR-001: Separate Widget Components from Runtime Instances

**Status:** Accepted and implemented before publication.  
**Date:** 2026-12-16

## Decision

`component.WidgetComponent` owns widget configuration and `build()`.
`reactivity.ComponentInstance` owns mounting, reconciliation, subscriptions,
rebuild scheduling, and unmount cleanup. These roles have different public
names. The removed `Component` aliases are not part of the API.

## Reasoning

Keeping widget configuration separate from runtime lifecycle prevents widget
constructors from inheriting scheduler, mount state, and subscription
behavior. Each concept has one canonical public owner.

## Outcome

The widget hierarchy and runtime exports use the explicit names. Public API
tests verify the names and ensure the ambiguous aliases stay absent. Because
the library has not been published, no compatibility period is required.
