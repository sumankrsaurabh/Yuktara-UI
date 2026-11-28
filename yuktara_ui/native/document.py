"""Compatibility exports for native document pagination."""

from .core.document import (
    DocumentLayout,
    DocumentPage,
    DocumentPaginator,
    DocumentParagraph,
    PageBreak,
    PageMargins,
    PageSize,
    PageTemplate,
    ParagraphFragment,
    PositionedPageText,
)

__all__ = [
    "PageSize",
    "PageMargins",
    "PageBreak",
    "DocumentParagraph",
    "PageTemplate",
    "PositionedPageText",
    "ParagraphFragment",
    "DocumentPage",
    "DocumentLayout",
    "DocumentPaginator",
]