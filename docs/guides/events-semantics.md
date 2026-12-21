# Events and semantics

Input integrations normalize platform events into framework event objects
before dispatch. Components attach handlers and semantic properties to
`LayoutNode`; the dispatcher performs hit testing, keyboard routing, focus,
and activation according to the active tree.

Pointer events expose the platform click count for double-click handlers.
Long press uses a configurable dispatcher threshold and fires after the
threshold on pointer motion, or when the pointer is released if it stayed
within the movement slop.

## Drag capture and cancellation

Pointer movement beyond six logical pixels on either axis lets the nearest
eligible gesture component capture the drag. Direction is decided on that
first movement. A vertical touch drag inside a horizontal swipe row can
therefore scroll its enclosing list. A tap still activates the child.
When a parent takes over, the child receives a cancellation and the dispatcher
suppresses its click. Use `Modifier.pointer_input(on_cancel=...)` to undo
temporary pressed state. The callback can receive `None` during dispatcher
reset. Controls without a cancellation callback fall back to their release
handler to clear pressed styling.

`Draggable(child, axis="horizontal", on_drop=save_position)` supplies
the accumulated x and y offsets in logical pixels to `save_position(x, y)`.
Use `on_drag` for previews. Cancellation restores the last committed offset.
The other supported axes are `"vertical"` and `"both"`.

`Hoverable(child, on_change)` and `Focusable(child, on_change)` observe the
child root and report a boolean. `TouchTarget(child, on_click, label)`
provides a centered activation area of at least 44 logical pixels by default.

Use component event callbacks for supported interactions. `Modifier.clickable`
adds an activation callback and role; `Modifier.semantics()` sets role, label,
hint, or test tag. Disabled controls should expose their disabled state and
avoid activation handlers.

The semantic tree is backend-neutral metadata. It does not itself expose
native screen-reader APIs. Operating-system accessibility providers and
platform keyboard behavior require native integration coverage and are not
claimed uniformly for the component catalog.
