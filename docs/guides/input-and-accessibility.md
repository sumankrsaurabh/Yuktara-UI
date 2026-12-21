# Input and accessibility boundary

`InputDispatcher` currently owns pointer targeting, pointer-down capture through
pointer-up/cancel, touch scrolling, keyboard traversal, and focus state. Pointer
hits resolve to the nearest ancestor with an interaction callback. This is a
targeting rule; the dispatcher does not expose general capture and bubble event
phases or propagation cancellation yet.

Tab traverses enabled focusable nodes in tree order. Focused controls receive
keyboard and committed text events. Modal overlay roots constrain focus, and
the dispatcher restores the prior focus when the modal closes if that node is
still mounted. Platform adapters normalize SDL events into `InputEvent` before
dispatch.

`core.accessibility.build_accessibility_tree()` produces an immutable semantic
snapshot from the retained layout tree, including roles, labels, values,
states, bounds, actions, and overlay semantics. This is the framework boundary
for platform providers. The repository does not currently include UIA,
NSAccessibility, or AT-SPI provider implementations, so semantic snapshots do
not certify assistive-technology integration on any desktop platform.

Current interaction and semantics are covered by backend-neutral unit tests.
Native keyboard, pointer, IME, focus restoration, and screen-reader behavior
still require per-platform smoke tests before a platform can be declared
certified.
