# Modifiers

`Modifier` is an immutable ordered chain. Each method returns a new chain;
operations apply in declaration order to the component's outer layout node.

```python
from yuktara.ui.material3 import Button
from compose.modifier import Modifier

button = Button(
    "Continue",
    modifier=Modifier().fill_max_width().padding(horizontal=16).align("center"),
)
```

Current operations cover sizing, weight, cross-axis alignment, padding and
margin wrappers, backgrounds, borders, clipping, opacity, shadows, blur/glass,
click and pointer handling, and semantic labels. `padding()` creates a layout wrapper;
modifier order therefore affects the resulting tree. `align()` sets the
parent-supported cross-axis alignment.

`Modifier().scrollable("vertical").height(240)` wraps the content and limits
the viewport to 240 logical pixels. Horizontal and two-axis scrolling use
`"horizontal"` and `"both"`. Place content sizing before `scrollable()` and
viewport sizing after it. `foreground(0xFF445566)` sets the text color on
currently built descendants. Explicit per-span colors keep priority.

`offset(x, y)` moves a child after its parent allocates space, preserving the
original layout slot and hit-test geometry. Offset overflow remains visible
unless an ancestor clips its children.

`pointer_input()` attaches down, up, move, hover, wheel, double-click, and
long-press handlers to a node using normalized pointer events.
`focusable()` adds keyboard traversal and accessibility role/name metadata to
custom nodes.

All `component.WidgetComponent` subclasses apply the configured modifier to the
outer node returned by `build()`. Existing explicit `apply_modifier()` calls
are recognized so they do not apply the same chain a second time. Modifiers
remain experimental until representative component conformance coverage is
complete. Rotation and scale modifiers are not implemented.
