# Document and spreadsheet components

## Spreadsheet

Use a single model for the grid and the formula bar. Row and column indices
start at zero. The address field uses A1 notation.

```python
from components import SheetModel, Spreadsheet

model = SheetModel()
model.set(0, 0, "120")
model.set(1, 0, "35")
model.set(2, 0, "=SUM(A1:A2)")
sheet = Spreadsheet(model=model, rows=1_000_000, columns=1000, visible_columns=8)
root = sheet.build()
```

Click a cell to select it. Use arrows to move and Shift with arrows to select
a rectangle. Double-click a cell to open an input or edit the formula bar.
Press Enter to commit. To jump to a cell, enter its address and press Enter.

Use `model.set` for writes to invalidate cached formula results. Rebuild the
view after external changes. The interpreter accepts numeric literals, A1
references, parentheses, unary signs, addition, subtraction, multiplication,
division and rectangular SUM ranges. It uses floating point arithmetic and
limits formulas to 1,024 characters and 10,000 cell visits per calculation.
It does not read or write XLSX files.

For a custom data source, use `SpreadsheetGrid` with `item_count`, a
zero-based `item_builder` and headers. The builder must return a sequence
supporting length and indexing. A lazy sequence can avoid loading hidden
columns. Column widths are relative weights. The optional `on_edit` callback
receives row, column and text and must update the source before it returns.

## Documents

```python
from components import RichTextEditor
from text.measure import TextMeasurer

editor = RichTextEditor(value="Quarterly review\nHighlights")
editing_view = editor.build()
preview = editor.preview(TextMeasurer(), height=640)
```

The preview is a snapshot. Regenerate it after editing. Pass a renderer’s
text measurer for matching font metrics. `editor.paginate(measurer)` returns
a document layout with `page_count` and `paint_page`. Both methods accept
the paginator's page size, margins and template options. Keep the text and
spans in application state for persistence.

## Host services

Host actions accept a service object. Its method receives the supplied
`value` and an `on_result` callback. Actions without a service are disabled
unless the application provides an explicit click handler.

| Component | Host method or input |
| --- | --- |
| ClipboardAction | `copy_text` |
| PermissionDialog | `request_permission` |
| BiometricPrompt | `authenticate` |
| ShareSheet | `share` |
| CameraCapture | `capture` |
| CameraPreview | `view` or a frame image in `source` |
| LocationPicker | `pick_location` |
| SystemBars | `set_system_bars` |
| KeyboardController | `set_keyboard_visible` |
| HapticFeedback | `haptic_feedback` |
| MapView | `map_view(center, zoom, markers)` returning a view |
| WebViewContainer | `web_view(url)` returning a view |
| Lottie | `draw_frame(renderer, bounds, progress)` |

The host handles device access, permissions and authentication outcomes.
The gallery uses sample hosts. Install the optional `codes` extra to render
QR and Code 128 symbols. Close a source-backed `VideoPlayer` by calling
`close()` when its view is disposed. Applications own any player they inject.

## Rendering limits

Slide, rotation and scale depend on canvas transform support. Hit testing
uses layout coordinates. Staggered grids virtualize batches with a fixed
extent, so choose a batch height that fits the items. Text scaling and
right-to-left row ordering apply to the tree available at build time.
