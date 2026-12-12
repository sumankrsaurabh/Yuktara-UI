"""Accessibility helpers and interactive-state observables."""
from __future__ import annotations

from dataclasses import dataclass

from ._catalog import component_type


@dataclass
class InteractionSource:
    pressed: bool = False
    hovered: bool = False
    focused: bool = False
    dragged: bool = False


Semantics = component_type("Semantics", "utility")
ContentDescription = component_type("ContentDescription", "utility")
FocusManager = component_type("FocusManager", "utility")
FocusRequester = component_type("FocusRequester", "utility")
KeyboardActions = component_type("KeyboardActions", "utility")
AccessibilityHeading = component_type("AccessibilityHeading", "text")
LiveRegion = component_type("LiveRegion", "utility")
HighContrastMode = component_type("HighContrastMode", "utility")
ReducedMotion = component_type("ReducedMotion", "utility")
TextScale = component_type("TextScale", "utility")
RTLContainer = component_type("RTLContainer", "surface")
TooltipProvider = component_type("TooltipProvider", "utility")
ErrorBoundary = component_type("ErrorBoundary", "surface")

__all__ = ["AccessibilityHeading", "ContentDescription", "ErrorBoundary", "FocusManager", "FocusRequester", "HighContrastMode", "InteractionSource", "KeyboardActions", "LiveRegion", "RTLContainer", "ReducedMotion", "Semantics", "TextScale", "TooltipProvider"]
