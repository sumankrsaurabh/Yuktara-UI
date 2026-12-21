# Components and catalog status

Import widgets from `component` or their owning `component.*` modules. Widgets
hold configuration and build retained `LayoutNode` trees. The widget base
provides keyword-only `theme`, `key`, and `modifier` options. All subclass
`build()` methods apply a configured modifier to their returned outer node;
existing explicit applications are not repeated.

For singular content use the component's `child` or `content` option where it
exists; plural content uses `children`. Constructor conventions are not yet
uniform across every component family. Eager widget construction remains the
portable content form. Generated `component_type()` names are catalog shells
or role adapters, not proof that a specialized feature exists.

Specialized controls include `Button`, `TextField`, `Checkbox`, `Tabs`,
`Calendar`, `Dialog`, `Grid`, and `ProgressBar`. Collection APIs now include
`LazyVerticalGrid` and `LazyHorizontalGrid` (virtualized with an item builder), `Gallery`, `ImageGallery`,
`ImageCarousel`, and a selectable `SelectableListItem`; `TableRow`,
`TableCell`, `TableHeader`, and `TableFooter` expose table semantics. Some
catalog families still render generic nodes or role adapters. The original
generated-name inventory and remaining shell families are in the
[Phase 1 audit](../architecture/PHASE_1_AUDIT.md#specialized-components-and-generated-catalog-shells).

`TextField` uses one Yuktara style that combines a soft Material 3 surface,
Apple-like rounded geometry and spacing, and a violet Yuktara focus ring.
Labels sit in a notch on the top border and placeholder text sits inside it. Validation,
helper text, icons, and disabled states share the same visual treatment.

`RichTextEditor` composes a multiline input with selection-aware Bold, Italic,
and Underline controls. Its `value` and `spans` are controlled by application
state; `on_change` reports text edits and `on_spans_change` reports style-range
edits. Span offsets use Python string indices and are adjusted when text is
inserted or removed. Pass the returned spans back into the next composition to
keep formatting stable. `apply_text_style(field, value)` applies a character
style to the current selection; supported fields are `font_family`,
`font_size`, `font_weight`, `color`, `underline`, `background`, and `italic`.

```python
from component import RichTextEditor
from text import TextStyleSpan

editor = RichTextEditor(
    value="A Yuktara document",
    spans=(TextStyleSpan(2, 9, font_weight="bold"),),
    on_change=save_text_state,
    on_spans_change=save_style_state,
    label="Document",
    rows=20,
)
```

Use `Dropdown(options=("Apple", "Apricot", "Berry"), searchable=True)` in
an overlay-enabled app. Typing filters by case-insensitive substring. Enter
chooses the first match from the search field. Up and Down navigate the
full list, including rows outside the viewport. Escape closes the menu
without changing the selection and returns focus to the trigger.

`DataGrid(headers=("Name", "Count"), rows=[("Ada", 12), ("Sam", 4)])`
has a fixed header and a virtualized body. Activate a header to sort, then
activate it again to reverse the order. Numeric values sort numerically and
other values sort by case-insensitive text. The `on_select` callback receives
the original zero-based row index even after sorting. Set `body_height` to
limit the viewport and `row_height` to set the fixed row extent.

## Gestures and lists

Use a scroll view as the direct child of `PullToRefresh` so it can check
the current scroll offset. Pull down at the top and release after 64 logical
pixels, or focus the refresh control and press Enter or Space. Set
`refreshing=True` while the application loads data to prevent repeated requests.

```python
from component import LazyColumn, PullToRefresh, Text

def inbox(messages, reload_messages, loading):
    return PullToRefresh(
        LazyColumn(
            item_count=len(messages),
            item_builder=lambda index: Text(messages[index]),
            height=320,
            item_extent=48,
        ),
        on_refresh=reload_messages,
        refreshing=loading,
    )
```

- `SwipeToReveal(child, action)` and `SwipeableListItem(title, action)` expose
  a trailing action on a left swipe. Left and Right also open and close it.
- `SwipeToDismiss(child, on_dismiss)` accepts either horizontal direction
  or the Delete key. `Dismissible` supplies a close button. The callback
  removes the item from application state.
- `Reorderable(items, on_move)` builds fixed-height rows. Drag a handle or
  focus it and use Up and Down. Save the change in `on_move(source, destination)`
  using the current zero-based positions. `ReorderableList` adds a scroll
  viewport. Drag outside the handles to scroll. Both build all rows eagerly.
- `HorizontalPager` and `VerticalPager` accept a sequence of pages, an initial
  `index`, and `on_change(index)`. Each swipe or arrow key moves one page.
  `SwipeablePager` accepts the same options and a configurable `axis`.
- `Zoomable(child)` resizes the layout bounds of responsive content. Double
  click to toggle zoom, use + or - to adjust, and press 0 to reset. Drag
  while zoomed to pan. Fixed-size fonts retain their size. Pinch gestures
  and animated page snapping remain unimplemented.

See [events and semantics](events-semantics.md) for drag cancellation.

Chart entries now include data-driven `RadarChart`, `ScatterChart`, and
`BubbleChart` painters plus concrete `ChartLegend`, `ChartTooltip`, `Axis`,
`GridLines`, and `Crosshair` nodes. Scatter data accepts `(x, y)` pairs;
bubble data accepts `(x, y, radius)` triples; radar data accepts numeric
series. These are lightweight primitives: hover-driven tooltip placement and
formatted axis scales are not included.

Generated catalog classes use their declaring component module as
`__module__`, so normal module-qualified lookup resolves to the class exported
there. A class created manually by calling `component_type()` is only
pickleable after its module binds that class under the generated name.
