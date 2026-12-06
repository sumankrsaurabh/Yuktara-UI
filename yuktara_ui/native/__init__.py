"""Experimental native rendering foundation for Yuktara UI.

This package contains the native SDL3 + Skia runtime and no browser-rendering stack.
"""
from .renderer import SkiaRenderer, RenderSize
from .rendering.backend import RenderBackend, RendererCapabilities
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
    "RenderBackend",
    "RendererCapabilities",
    "SkiaRenderer",
    "WindowAdaptiveInfo", "WindowSizeBreakpoints",
    "WindowWidthSizeClass", "WindowHeightSizeClass",
    "compute_window_adaptive_info",
]

# SDL3 is imported explicitly from yuktara_ui.native.platform to keep it optional.

from .runtime import DesktopApp, NativeRuntime, RuntimeDiagnostics
from .application import run_app
from .animations import (
    AnimationHandle,
    AnimationManager,
    DecaySpec,
    SpringSpec,
    SPRING_BOUNCY,
    SPRING_GENTLE,
    SPRING_RESPONSIVE,
    SPRING_STIFF,
)
from .overlays import OverlayHandle, OverlayManager
__all__ += [
    "NativeRuntime", "DesktopApp", "RuntimeDiagnostics", "run_app",
    "OverlayHandle", "OverlayManager", "AnimationHandle", "AnimationManager",
    "SpringSpec", "DecaySpec", "SPRING_GENTLE", "SPRING_RESPONSIVE",
    "SPRING_BOUNCY", "SPRING_STIFF",
]

from .dependencies import DependencyError, ensure_skia_python, ensure_sdl3_runtime
__all__ += ["DependencyError", "ensure_skia_python", "ensure_sdl3_runtime"]

from .accessibility import SemanticNode, build_accessibility_tree
from .widgets import *  # noqa: F401,F403
from .widgets import __all__ as _widget_exports
__all__ += ["SemanticNode", "build_accessibility_tree", *_widget_exports]

from .theme import NativeTheme
from .elevation import ShadowLayer, Elevation, elevation
from .design_math import (
    U, N, SIGMA, CONTROL_HEIGHTS, CARD_RADII, SPACING_STEPS,
    snap, pixel_snap, pixel_snap_stroke, pixel_snap_rect, space,
    font_size, line_height, tracking_em, control, corner_extent,
    inner_radius, baseline, SM, MD, LG,
 )
from .colorspace import TonalPalette, generate_tonal_palette
from .colors import (
    Appearance,
    BrandPalette,
    Color,
    ColorScheme,
    ColorTheme,
    OKLCH,
    oklch_scale,
    tonal_palette,
    CONTRAST_LARGE_UI,
    CONTRAST_TEXT,
    ContrastResult,
    Intent,
    IntentColors,
    InteractionState,
    STATE_LAYER_OPACITY,
    ThemeColors,
    apply_state_layer,
    audit_contrast,
    colors_for_scheme,
    contrast_failures,
    contrast_ratio,
    fallback_argb,
    resolve_scheme,
)
from .composition_local import CompositionLocal, CompositionLocalProvider, LocalRules, LocalTheme
from .layout import (Alignment, Constraints, Insets, MainAxisAlignment, Point,
                     Rect, Size, LayoutEngine, LayoutNode)
from .modifier import Modifier
from .visual_effects import ShadowStyle, GlassStyle
__all__ += [
    "NativeTheme", "ShadowLayer", "Elevation", "elevation", "U", "N", "SIGMA", "CONTROL_HEIGHTS", "CARD_RADII", "SPACING_STEPS",
    "snap", "pixel_snap", "pixel_snap_stroke", "pixel_snap_rect", "space",
    "font_size", "line_height", "tracking_em", "control", "corner_extent",
    "inner_radius", "baseline", "SM", "MD", "LG", "Appearance", "BrandPalette", "Color", "ColorScheme", "ColorTheme",
    "OKLCH", "oklch_scale", "tonal_palette", "TonalPalette", "generate_tonal_palette",
    "CONTRAST_LARGE_UI", "CONTRAST_TEXT", "ContrastResult", "Intent",
    "IntentColors", "InteractionState", "STATE_LAYER_OPACITY", "ThemeColors",
    "apply_state_layer", "audit_contrast", "colors_for_scheme", "contrast_failures",
    "contrast_ratio", "resolve_scheme",
    "fallback_argb",
    "Alignment", "Constraints", "Insets", "MainAxisAlignment",
    "Point", "Rect", "Size", "LayoutEngine", "LayoutNode",
    "Modifier", "ShadowStyle", "GlassStyle", "CompositionLocal", "CompositionLocalProvider", "LocalRules", "LocalTheme",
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

from .compose.dsl import (
    UI,
    ComposeBox,
    ComposeButton,
    ComposeColumn,
    ComposeRow,
    ComposeText,
    Composable,
    StatefulComposable,
)
__all__ += [
    "UI",
    "ComposeBox",
    "ComposeButton",
    "ComposeColumn",
    "Composable",
    "ComposeRow",
    "StatefulComposable",
    "ComposeText",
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

from .layout.surface_geometry import normalize_corner_radii, resolve_nested_radius
__all__ += ["normalize_corner_radii", "resolve_nested_radius"]

from .compose.dispatchers import MainDispatcher, BackgroundDispatcher, RuntimeDispatchers
__all__ += ["MainDispatcher", "BackgroundDispatcher", "RuntimeDispatchers"]

from .graphics import CanvasContext, CustomPaint, LinearGradient, Paint, Path, RadialGradient
__all__ += ["CanvasContext", "CustomPaint", "LinearGradient", "Paint", "Path", "RadialGradient"]
