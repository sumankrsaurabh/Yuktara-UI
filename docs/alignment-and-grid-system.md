# Alignment, sizing and layout grids

Yuktara UI provides layout primitives so component geometry is deliberate rather than tuned with arbitrary offsets.

## Independent axis alignment

Use `Align` when horizontal and vertical placement need different rules:

```python
from yuktara_ui import Align, Alignment, Container, Text

Align(
    Text("Save changes"),
    horizontal=Alignment.END,
    vertical=Alignment.CENTER,
    width="100%",
    height=56,
)
```

Each axis accepts `START`, `CENTER`, `END`, or `STRETCH`. Baseline alignment belongs on a text-oriented horizontal row (`row(cross_align=Alignment.BASELINE)`), not on a single-child `Align`. Explicit child dimensions and min/max constraints remain authoritative when stretching.

## Predictable component dimensions

Use `SizedBox` for exact dimensions or minimum touch/control heights without adding visual styling:

```python
from yuktara_ui import Button, SizedBox

SizedBox(Button("Continue", on_click=submit), width=220, min_height=44)
```

Use `Container` when padding, margin, borders, backgrounds or corner radii are also required. Use `Spacer` for flexible space in a row or column. When no theme is passed, `row` and `column` inherit the active composition-local theme so spacing follows the current design system. Prefer the shared control-height tokens in `yuktara_ui.native.design_math` for standard interactive controls instead of inventing a new height per screen.

## Responsive column grid

The existing `Grid` / `GridItem` components provide equal-width tracks, gutters, automatic placement, explicit row/column placement, and row/column spans. Set `min_column_width` to let the number of columns respond to available width:

```python
from yuktara_ui import Grid, GridItem, Card

Grid(
    [Card("One"), Card("Two"), Card("Three"), Card("Four")],
    columns=4,
    min_column_width=220,
    column_gap=16,
    row_gap=16,
)
```

## Visual grid guides during development

Place `GridOverlay` above a screen inside `stack` to inspect columns, margins, gutters and baseline rhythm. It is a visual-only layer and should normally be removed or disabled in production:

```python
from yuktara_ui import GridOverlay, stack

stack(
    app_content,
    GridOverlay(columns=12, margin=24, gutter=16, baseline_step=8),
)
```

The overlay uses the same logical coordinate space as layout. Column guides align to both edges of every track; margins and gutters are clamped to the viewport so debug lines remain visible on narrow windows. The overlay is excluded from pointer hit testing and the accessibility tree, so it cannot block the content beneath it. Choose the column count and margin/gutter values for the screen class; do not force a desktop 12-column grid onto a narrow phone layout.

## Alignment rules

- Align repeated edges to shared parent padding or grid tracks.
- Use baseline alignment for text and icon-plus-label rows.
- Use equal track grids for repeated cards; avoid manually setting each card's x/y.
- Set a minimum control height for touch targets; allow content-driven height for text and multi-line controls.
- Prefer intrinsic sizing and constraints over hard-coded heights for content containers.
- Use responsive variants when the layout structure changes; do not shrink desktop columns until they become unusable.
- Keep debug grid guides out of release screens.



## Reusable grid and positioned content

Wrap items in `GridItem` to assign a row/column and optional spans. Placement metadata is stored on a wrapper rather than mutating the source widget, so the same widget can be reused elsewhere.

Use `Positioned` for edge-anchored overlays. Dimensions and offsets are validated when the layout node is built.

`Divider(margin=12)` insets a horizontal divider from the left and right edges, or a vertical divider from the top and bottom edges. Divider thickness remains independent from the inset.
