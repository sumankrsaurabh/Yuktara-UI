# Layout and geometry

The `layout` package owns backend-neutral `LayoutNode`, geometry, constraints,
measurement, arrangement, and hit testing. Nodes retain their children and
style data; the runtime measures and arranges the tree before painting it.

`LayoutNode.layout` owns measured and arranged geometry, `LayoutNode.runtime`
owns transient scroll, focus, editor, and animation state, and
`LayoutNode.paint_cache` owns derived text-layout data. Existing field access
such as `node.bounds`, `node.scroll_x`, and `node.text_layout` remains available
as a compatibility view. Reconciliation refreshes configuration and paint
data while retaining runtime state and current geometry until the next layout
pass.

Use `row()`, `column()`, and `stack()` from `component.containers` for common
trees, or construct `LayoutNode` values directly for custom arrangements.
Sizes may be logical pixel values or percentage strings where supported by a
node's layout properties. `Modifier.padding()` adds a wrapper and therefore
participates in measurement; it is not a paint-only inset.

For an application-owned arrangement, attach a public `CustomLayout` policy to
a `LayoutNode("custom", children, custom_layout=policy)`. Its measure callback
receives the child nodes, constraints, and a `measure_child` function. Its
placement callback returns one absolute `Rect` per child in matching order;
the engine validates the callback results and runs normal child arrangement.

`LazyColumn`, `LazyRow`, `LazyVerticalGrid`, and `LazyHorizontalGrid` accept
`item_count`, `item_builder`, and a fixed `item_extent` to build only visible
entries plus overscan. Grid builders also require `columns` or `rows`. The
viewport must have a finite size on the scroll axis. On an unconstrained
cross axis the largest currently built child sets the extent, so it can
change while scrolling. Deferred builders retain the component theme and
explicit composition-local providers. Their `items` sequence form is convenient
for small, already-built collections and remains eager.

Scrolling and responsive behavior otherwise depend on the specific
node/component implementation. Generated catalog names do not guarantee
specialized layout behavior; consult the
[catalog inventory](../architecture/PHASE_1_AUDIT.md).
