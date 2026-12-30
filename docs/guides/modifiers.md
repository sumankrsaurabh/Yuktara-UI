# Modifiers

`Modifier` is an immutable ordered chain. Each method returns a new chain;
operations apply in declaration order to the component's outer layout node.

```python
from yuktara.theme import dp
from yuktara.ui import Modifier
from yuktara.ui.compose import Button, Spacer

button = Button(
    lambda: print("Continue"), "Continue",
    modifier=Modifier().weight(1).min_width(96 * dp).max_width(320 * dp),
)
fixed_gap = Spacer(modifier=Modifier().width(12 * dp))
flexible_gap = Spacer()
```

Use modifiers for outer size and placement. Keep the label, action, loading
state and internal content padding on the button. Use `weight(1)` to share
remaining space along the parent layout's main axis. Use `fillMaxWidth()`
for 100% width. Use `content_padding` for Surface and Card insets, and
`Modifier().padding(...)` for space around a component.

A bare Spacer shares remaining space with weight 1. A width, height or size
modifier turns off that implicit weight. An explicit weight still applies.

Current operations cover sizing, weight, cross-axis alignment, padding and
margin wrappers, backgrounds, borders, clipping, opacity, shadows, blur/glass,
click and pointer handling, and semantic labels. `padding()` creates a layout wrapper;
modifier order therefore affects the resulting tree. `align()` sets the
parent-supported cross-axis alignment.

`Modifier().scrollable("vertical").height(240 * dp)` wraps the content and limits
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

Each public widget applies its modifier once after internal construction.
Rotation and scale modifiers are not implemented.
