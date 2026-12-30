"""Selectable rich text editing built on Yuktara UI's native text input."""
from __future__ import annotations
from core.units import dp
from . import button as _buttons
from ._component_base import LayoutDimension
from compose.modifier import Modifier

from dataclasses import dataclass
from typing import Callable

from layout import Alignment, LayoutNode
from text.measure import TextMeasurer, TextStyleSpan
from ._component_base import WidgetComponent
from .text_input import TextArea


def _span_style(span: TextStyleSpan) -> tuple:
    return (
        span.font_family, span.font_size, span.font_weight, span.color,
        span.underline, span.background, span.italic,
    )


def _replace_range(
    spans: tuple[TextStyleSpan, ...], start: int, end: int, delta: int,
) -> tuple[TextStyleSpan, ...]:
    """Keep unaffected text styles when an input range is inserted or deleted."""
    result: list[TextStyleSpan] = []
    for span in spans:
        if span.end <= start:
            result.append(span)
            continue
        if span.start >= end:
            result.append(TextStyleSpan(
                span.start + delta, span.end + delta, span.font_family,
                span.font_size, span.font_weight, span.color, span.underline,
                span.background, span.italic,
            ))
            continue
        if span.start < start:
            result.append(TextStyleSpan(
                span.start, start, span.font_family, span.font_size,
                span.font_weight, span.color, span.underline, span.background,
                span.italic,
            ))
        if span.end > end:
            result.append(TextStyleSpan(
                end + delta, span.end + delta, span.font_family,
                span.font_size, span.font_weight, span.color, span.underline,
                span.background, span.italic,
            ))
    inserted_length = max(0, end - start + delta)
    if inserted_length:
        inherited = next(
            (span for span in spans if span.start <= start < span.end),
            next((span for span in spans if span.end == start), None),
        )
        if inherited is not None:
            result.append(TextStyleSpan(
                start, start + inserted_length, inherited.font_family,
                inherited.font_size, inherited.font_weight, inherited.color,
                inherited.underline, inherited.background, inherited.italic,
            ))
    result.sort(key=lambda span: span.start)
    return tuple(result)


@dataclass
class RichTextEditor(WidgetComponent):
    """Multiline editor with styled spans and basic character-format controls.

    ``on_change`` receives the new text. ``on_spans_change`` receives the
    normalized style ranges. Keep both values in application state so the
    document can be saved and restored without coupling to the UI runtime.
    """

    value: str = ""
    spans: tuple[TextStyleSpan, ...] = ()
    on_change: Callable[[str], None] | None = None
    on_spans_change: Callable[[tuple[TextStyleSpan, ...]], None] | None = None
    label: str = "Document text"
    placeholder: str = "Start writing…"
    width = LayoutDimension(720)
    rows: int = 18
    show_toolbar: bool = True

    def __post_init__(self) -> None:
        super().__post_init__()
        if not isinstance(self.value, str):
            raise TypeError("RichTextEditor.value must be a string")
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("RichTextEditor.label must be non-empty")
        if not isinstance(self.placeholder, str):
            raise TypeError("RichTextEditor.placeholder must be a string")
        if isinstance(self.width, bool) or not isinstance(self.width, (int, float)) or self.width <= 0:
            raise ValueError("RichTextEditor.width must be positive")
        if isinstance(self.rows, bool) or not isinstance(self.rows, int) or self.rows < 1:
            raise ValueError("RichTextEditor.rows must be a positive integer")
        if not isinstance(self.show_toolbar, bool):
            raise TypeError("RichTextEditor.show_toolbar must be a bool")
        if self.on_change is not None and not callable(self.on_change):
            raise TypeError("RichTextEditor.on_change must be callable or None")
        if self.on_spans_change is not None and not callable(self.on_spans_change):
            raise TypeError("RichTextEditor.on_spans_change must be callable or None")
        self.spans = TextMeasurer._normalize_style_spans(self.value, self.spans)
        self._editor_node = None
        self._text_area = None

    def _emit_spans(self) -> None:
        if self._editor_node is not None:
            self._editor_node.text_style_spans = self.spans
        if self.on_spans_change is not None:
            self.on_spans_change(self.spans)

    def _text_changed(self, value: str) -> None:
        old = self.value
        if old != value:
            prefix = 0
            common = min(len(old), len(value))
            while prefix < common and old[prefix] == value[prefix]:
                prefix += 1
            suffix = 0
            while (suffix < len(old) - prefix and suffix < len(value) - prefix
                   and old[len(old) - suffix - 1] == value[len(value) - suffix - 1]):
                suffix += 1
            old_end = len(old) - suffix
            new_end = len(value) - suffix
            self.spans = _replace_range(self.spans, prefix, old_end, new_end - old_end)
            self.value = value
            self._emit_spans()
        if self.on_change is not None:
            self.on_change(value)

    def _toggle_style(self, attribute: str) -> None:
        node = self._editor_node
        selection = getattr(node, "text_selection", None)
        if selection is None or selection[0] == selection[1]:
            return
        start, end = sorted(selection)
        relevant = [span for span in self.spans if span.start < end and span.end > start]
        covered = start
        if attribute == "font_weight":
            active = bool(relevant)
            for span in relevant:
                active = active and span.start <= covered and span.font_weight == "bold"
                covered = max(covered, min(end, span.end))
            active = active and covered >= end
            value = "normal" if active else "bold"
        else:
            active = bool(relevant)
            for span in relevant:
                active = active and span.start <= covered and bool(getattr(span, attribute))
                covered = max(covered, min(end, span.end))
            active = active and covered >= end
            value = not active

        self.apply_text_style(attribute, value)

    def apply_text_style(self, attribute: str, value: object) -> bool:
        """Apply one supported character style to the current selection.

        Supported fields are the fields on ``TextStyleSpan``: font family,
        size, weight, color, underline, background, and italic.
        """
        if attribute not in {
            "font_family", "font_size", "font_weight", "color",
            "underline", "background", "italic",
        }:
            raise ValueError(f"Unsupported rich text style: {attribute}")
        selection = getattr(self._editor_node, "text_selection", None)
        if selection is None or selection[0] == selection[1]:
            return False
        start, end = sorted(selection)
        points = {start, end}
        for span in self.spans:
            points.update((span.start, span.end))
        ordered = sorted(point for point in points if 0 <= point <= len(self.value))
        result: list[TextStyleSpan] = []
        spans = iter(self.spans)
        current = next(spans, None)
        for left, right in zip(ordered, ordered[1:]):
            while current and current.end <= left:
                current = next(spans, None)
            source = current if current and current.start <= left else None
            selected = left >= start and right <= end
            if source is None and not selected:
                continue
            fields = {
                "font_family": source.font_family if source else None,
                "font_size": source.font_size if source else None,
                "font_weight": source.font_weight if source else None,
                "color": source.color if source else None,
                "underline": source.underline if source else False,
                "background": source.background if source else None,
                "italic": source.italic if source else False,
            }
            if selected:
                fields[attribute] = value
            if not any(fields.values()):
                continue
            candidate = TextStyleSpan(left, right, **fields)
            if result and result[-1].end == left and _span_style(result[-1]) == _span_style(candidate):
                prior = result.pop()
                candidate = TextStyleSpan(prior.start, right, **fields)
            result.append(candidate)
        self.spans = tuple(result)
        self._emit_spans()
        return True

    def paginate(self, measurer, **options):
        """Lay out the current text and styles using the document engine."""
        from dataclasses import replace
        from core.document import DocumentParagraph, DocumentPaginator
        paragraphs = []
        start = index = 0
        for line in self.value.split("\n"):
            text = line.rstrip("\r")
            end = start + len(text)
            while index < len(self.spans) and self.spans[index].end <= start:
                index += 1
            spans = []
            cursor = index
            while cursor < len(self.spans) and self.spans[cursor].start < end:
                span = self.spans[cursor]
                spans.append(replace(span, start=max(start, span.start)-start,
                                     end=min(end, span.end)-start))
                cursor += 1
            paragraphs.append(DocumentParagraph(text, spans=tuple(spans)))
            start += len(line)+1
        return DocumentPaginator(measurer).paginate(paragraphs, **options)

    def preview(self, measurer, *, height=640, **options):
        from .lazy import LazyColumn
        layout = self.paginate(measurer, **options)
        def page(index):
            def paint(renderer, node):
                layout.paint_page(renderer, index, x=node.bounds.x, y=node.bounds.y)
            return LayoutNode.box(width=layout.page_size.width, height=layout.page_size.height,
                                  accessibility_label=f"Page {index+1}", paint_callback=paint)
        return LazyColumn(item_count=layout.page_count, item_builder=page,
                          item_extent=layout.page_size.height, modifier=Modifier().size(dp(layout.page_size.width), dp(height)),
                          theme=self.theme).build()

    def build(self) -> LayoutNode:
        theme = self.theme
        self._text_area = TextArea(
            value=self.value,
            label=self.label,
            placeholder=self.placeholder,
            modifier=Modifier().width(dp(self.width)),
            rows=self.rows,
            on_change=self._text_changed,
            theme=theme,
            key=f"{self.key}:input" if self.key else None,
        )
        editor = self._text_area.build()
        self._editor_node = self._text_area._editor_node
        self._editor_node.text_style_spans = self.spans
        children = []
        if self.show_toolbar:
            children.append(LayoutNode.row(
                _buttons.OutlinedButton(lambda: self._toggle_style('font_weight'), 'Bold', theme=theme),
                _buttons.OutlinedButton(lambda: self._toggle_style('italic'), 'Italic', theme=theme),
                _buttons.OutlinedButton(lambda: self._toggle_style('underline'), 'Underline', theme=theme),
                spacing=theme.space_2,
                cross_align=Alignment.CENTER,
            ))
        children.append(editor)
        return LayoutNode.column(
            *children,
            spacing=theme.space_2,
            key=self.key,
            accessibility_role="group",
            accessibility_label=self.label,
        )
