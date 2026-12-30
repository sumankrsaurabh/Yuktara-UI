# New public components

**Proposal** · The [current inventory](DECLARATIVE_WIDGET_INVENTORY.md) has 77
composables. This plan proposes ten additions in three independently shippable
groups. Four introduce new interactions and six develop existing internal
controls into public composables. None of the proposed names is available
through the public catalog yet.

Start with **FlowRow, Stepper and DisclosureGroup**. Together they support
responsive filter panels, settings screens and quantity editors. They also
exercise the layout, controlled state and slot behavior needed by later groups.

## API contract

Follow the [UI upgrade plan](UI_UPGRADE_PLAN.md). The sketches below omit
the shared keyword-only `modifier=None`, `key=None` and `theme=None`.
Each function returns a composed node. Use explicit types, named slots,
zero-argument actions and `enabled` on interactive controls. Keep size,
outer padding and weight in `Modifier`. Do not add variant strings, legacy
constructors, aliases or arbitrary keyword forwarding.

The caller owns committed values. Emit one proposed change per gesture.
If the caller rejects it, preserve the displayed value and accessibility
state. Keep transient focus, hover and IME composition local. Use stable
string IDs for collections so sorting never changes which item is selected.

## 1. Responsive settings

| Proposed API | Starting point and implementation | Acceptance check |
|---|---|---|
| `FlowRow(*children, content=None, spacing=None, wrapSpacing=None)` | Reuse wrapping in `containers.py`. Support the same child, slot and scope forms as Row. Reject simultaneous children and content. | Resize across a wrap boundary, then widen again. Preserve order, focus and one copy of every child. |
| `Stepper(value, on_value_change, *, label, step=1, minimum=None, maximum=None, enabled=True)` | Refactor `extended.py` to remove its eager value mutation. Use the shared IconButton functions. Validate finite values, positive step and bounds. | At each bound disable only the unavailable direction. Check keyboard increments, fractional steps and rejected updates. |
| `DisclosureGroup(expanded, on_expanded_change, *, title, content, enabled=True)` | Use the implementation in `surfaces.py`. Remove the duplicate generated shell in `extended.py`. Accept a string or slot for the title. Defer callable content until expanded. | Enter and Space request one toggle. Collapse returns focus from hidden content to the header. Announce expanded state. |

**Gallery milestone** · A settings panel wraps filter chips and reveals a
quantity editor. Render at 320 and 900 logical pixels with large text.

## 2. Editing and selection

These four components introduce new behavior. Compose existing fields,
chips, lists and actions. Keep the interaction logic in focused modules
with independent state transition tests.

| Proposed API | Behavior and dependencies | Acceptance check |
|---|---|---|
| `TagField(tags, on_tags_change, *, label, enabled=True)` | Combine FlowRow, InputChip and TextField. Keep draft input local. Enter commits a trimmed nonempty tag. Emit an immutable tuple. | Reject exact duplicates, preserve the draft on rejection, and ignore Enter during IME composition. Backspace on an empty draft focuses the last chip. |
| `InlineEdit(value, on_commit, *, label, enabled=True)` | Switch between a display label and a single-line TextField. Keep a draft until explicit Save or Enter. Escape cancels. | Never commit on blur. Preserve the draft if rejected. Restore focus after acceptance or cancellation. Test an external value change while editing. |
| `TransferList(items, selected_ids, on_selection_change, *, item_key, item_content, enabled=True)` | Use two keyed LazyColumn lists with labeled move actions. Render available and chosen items in source order. Stack panes on narrow screens. | Move one or several items in a single request. Preserve IDs through filtering, support keyboard-only use and reject duplicate keys. |
| `KeyValueEditor(entries, on_entries_change, *, enabled=True)` | Compose InlineEdit and row actions. Use immutable `KeyValueEntry(id, key, value)` records so renaming a key preserves row identity. | Add, rename and remove rows. Reject blank or duplicate keys without losing the draft. Focus a surviving row after removal. |

**Gallery milestone** · A project editor demonstrates tags, a project name,
team assignment and metadata. Include a mode that rejects edits so users
can inspect controlled behavior. Ship TagField after FlowRow and
KeyValueEditor after InlineEdit. Gate TransferList on keyed lazy focus tests.

## 3. Browsing larger collections

| Proposed API | Starting point and implementation | Acceptance check |
|---|---|---|
| `Breadcrumbs(items, on_navigate, *, enabled=True)` | Adapt `patterns.py` to immutable `Breadcrumb(id, label)` items. Keep the current page as text. Collapse middle items into an accessible overflow menu. | Navigate by ID even with repeated labels. Preserve the final item at narrow widths and restore focus after the menu closes. |
| `Pagination(page, on_page_change, *, page_count, enabled=True)` | Replace the per-page loop in `patterns.py` with first, last, a bounded window and ellipses. Use one-based pages. Hide the control for an empty result set. | At 100,000 pages, render at most seven page or ellipsis positions plus previous and next. Validate bounds and announce the current page. |
| `DataTable(rows, *, columns, row_key, sort=None, on_sort_change=None, enabled=True)` | Audit `data_display.py` and `data_views.py` for reusable cells. Define `TableColumn(id, heading, cell, sortable=False)` and `TableSort(column_id, descending)`. Let callers sort and page the rows. | Check header and cell associations, one sort request per activation, stable focus after reorder, empty results and horizontal overflow. |

**Gallery milestone** · A file browser uses breadcrumbs, sortable columns and
pagination. Pass only the current page to DataTable. Defer arbitrary row
virtualization, spreadsheet editing and column resizing to a separate review.

## Release checklist for each group

1. Add explicit functions and slot handling in `src/yuktara/ui/_widgets.py`
   or a dedicated module. Register functions in `compose.py` and verify
   namespace identity. Keep record types outside `WIDGETS`.
2. Add a recipe in `src/components/_studio.py` and an interactive example in
   `examples/component_gallery.py`. Check generated snippets import only
   public names. Retire any duplicate gallery entry.
3. Extend `test_widget_constructors.py` and `test_studio.py`. Add targeted
   tests for state rejection, keyboard navigation, accessibility, disabled
   actions, slot cleanup and a single modifier application.
4. Check light and dark themes, narrow layouts, text scaling and focus order.
   Record mobile compiler support separately. Verify unsupported cases give
   a clear diagnostic before advertising native availability.
5. Run `python -m pytest tests/unit -q`. Update the inventory and component
   guide only for shipped functions. Keep the next group independent of
   unfinished controls unless an explicit dependency above requires them.
