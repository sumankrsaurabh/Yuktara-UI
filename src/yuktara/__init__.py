"""Public application API for Yuktara UI."""
from importlib.metadata import version

import component as components
from component import *  # noqa: F403
from component import __all__ as _component_all
from compose.application import DesktopApp, TitleBar, WebFrame, WebStyle, run_app
from compose.modifier import Modifier
from compose.state import composable, mutable_state_of, remember
from core.document import DocumentParagraph, DocumentPaginator, PageBreak, PageMargins, PageSize, PageTemplate
from core.theme import NativeTheme
from core.typography import FontConfig
from text.measure import ParagraphStyle, TextMeasurer, TextStyleSpan

__version__ = version("yuktara-ui")
__all__ = [
    *_component_all, "components", "DesktopApp", "TitleBar", "WebFrame", "NativeTheme",
    "WebStyle", "run_app", "Modifier", "composable", "mutable_state_of",
    "remember", "DocumentParagraph", "DocumentPaginator", "PageBreak", "PageMargins",
    "PageSize", "PageTemplate", "FontConfig", "ParagraphStyle", "TextMeasurer",
    "TextStyleSpan",
]
