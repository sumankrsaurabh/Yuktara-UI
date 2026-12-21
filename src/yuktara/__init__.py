"""Public application API for Yuktara UI."""
from importlib.metadata import version

import components as components
from components import *  # noqa: F403
from compose.application import DesktopApp, TitleBar, WebFrame, WebStyle, run_app
from compose.modifier import Modifier
from compose.state import composable, mutable_state_of, remember
from core.document import DocumentParagraph, DocumentPaginator, PageMargins, PageSize, PageTemplate
from core.typography import FontConfig
from text.measure import ParagraphStyle, TextMeasurer, TextStyleSpan

__version__ = version("yuktara-ui")
__all__ = [
    *components.__all__, "components", "DesktopApp", "TitleBar", "WebFrame",
    "WebStyle", "run_app", "Modifier", "composable", "mutable_state_of",
    "remember", "DocumentParagraph", "DocumentPaginator", "PageMargins",
    "PageSize", "PageTemplate", "FontConfig", "ParagraphStyle", "TextMeasurer",
    "TextStyleSpan",
]
