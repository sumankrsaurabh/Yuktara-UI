"""Experimental native rendering foundation for Yuktara UI.

This package contains the native SDL3 + Skia runtime and no browser-rendering stack.
"""
from .renderer import SkiaRenderer, RenderSize
from .preview import (AdaptivePreviewHarness, NodeLayoutSnapshot, ViewportPreview, ViewportProfile)
from .adaptive import (WindowAdaptiveInfo, WindowSizeBreakpoints,
                       WindowWidthSizeClass, WindowHeightSizeClass,
                       compute_window_adaptive_info)
from .typography import (FontConfig, FontResolver, FontRun, DEFAULT_FONT_FAMILY)

__all__ = [
    "AdaptivePreviewHarness", "NodeLayoutSnapshot", "ViewportPreview", "ViewportProfile",
    "DEFAULT_FONT_FAMILY",
    "FontConfig",
    "FontResolver",
    "FontRun",
    "RenderSize",
    "SkiaRenderer",
    "WindowAdaptiveInfo", "WindowSizeBreakpoints",
    "WindowWidthSizeClass", "WindowHeightSizeClass",
    "compute_window_adaptive_info",
]

# SDL3 is imported explicitly from yuktara_ui.native.platform to keep it optional.

from .runtime import DesktopApp, NativeRuntime
from .animations import AnimationHandle, AnimationManager
from .overlays import OverlayHandle, OverlayManager
__all__ += ["NativeRuntime", "DesktopApp", "OverlayHandle", "OverlayManager",
            "AnimationHandle", "AnimationManager"]

from .dependencies import DependencyError, ensure_skia_python, ensure_sdl3_runtime
__all__ += ["DependencyError", "ensure_skia_python", "ensure_sdl3_runtime"]

from .accessibility import SemanticNode, build_accessibility_tree
from .widgets import *  # noqa: F401,F403
from .widgets import __all__ as _widget_exports
__all__ += ["SemanticNode", "build_accessibility_tree", *_widget_exports]

from .theme import NativeTheme
from .composition_local import CompositionLocal, CompositionLocalProvider, LocalRules, LocalTheme
from .layout import (Alignment, Constraints, Insets, MainAxisAlignment, Point,
                     Rect, Size, LayoutEngine, LayoutNode)
from .modifier import Modifier
__all__ += [
    "NativeTheme", "Alignment", "Constraints", "Insets", "MainAxisAlignment",
    "Point", "Rect", "Size", "LayoutEngine", "LayoutNode",
    "Modifier", "CompositionLocal", "CompositionLocalProvider", "LocalRules", "LocalTheme",
]

from .compose.animations import AnimationClock, DEFAULT_CLOCK, animate_float_as_state
from .compose.state import (
    RecomposeScope,
    State,
    Subscription,
    composable,
    flush_recompositions,
    mutable_state_of,
    remember,
)
__all__ += [
    "AnimationClock", "DEFAULT_CLOCK", "animate_float_as_state",
    "RecomposeScope", "State", "Subscription", "composable",
    "flush_recompositions", "mutable_state_of", "remember",
]

from .text import (ParagraphStyle, TextCluster, TextLayout, TextLine, TextMeasurer,
                   TextPaintRun, TextParagraph, TextStyleSpan, HarfBuzzShaper,
                   ShapedCluster, ShapedGlyphRun, ShapedText, grapheme_spans,
                   next_grapheme_boundary, normalize_grapheme_boundary,
                   previous_grapheme_boundary, can_break_between,
                   is_nonbreaking_boundary, line_break_offsets)
__all__ += ["ParagraphStyle", "TextCluster", "TextLayout", "TextLine", "TextMeasurer",
            "TextPaintRun", "TextParagraph", "TextStyleSpan",
            "HarfBuzzShaper", "ShapedCluster", "ShapedGlyphRun", "ShapedText",
            "grapheme_spans", "next_grapheme_boundary",
            "normalize_grapheme_boundary", "previous_grapheme_boundary",
            "can_break_between", "is_nonbreaking_boundary", "line_break_offsets"]

from .document import (PageSize, PageMargins, PageBreak, DocumentParagraph, PageTemplate,
                       PositionedPageText, ParagraphFragment, DocumentPage,
                       DocumentLayout, DocumentPaginator)
__all__ += ["PageSize", "PageMargins", "PageBreak", "DocumentParagraph",
            "PageTemplate", "PositionedPageText", "ParagraphFragment",
            "DocumentPage", "DocumentLayout", "DocumentPaginator"]
