"""Dialogs, popovers, tooltips, and transient feedback surfaces."""
from ._catalog import component_type

Alert = component_type("Alert", "dialog")
AlertDialog = component_type("AlertDialog", "dialog")
ConfirmationDialog = component_type("ConfirmationDialog", "dialog")
ContextMenu = component_type("ContextMenu", "surface")
Dialog = component_type("Dialog", "dialog")
Popover = component_type("Popover", "surface")
Toast = component_type("Toast", "status")
Tooltip = component_type("Tooltip", "surface")
SideSheet = component_type("SideSheet", "surface")
Modal = component_type("Modal", "dialog")
Popup = component_type("Popup", "surface")
Spotlight = component_type("Spotlight", "surface")
CoachMark = component_type("CoachMark", "surface")
Scrim = component_type("Scrim", "surface")
ContextPopup = component_type("ContextPopup", "dialog")

__all__ = ["Alert", "AlertDialog", "ConfirmationDialog", "ContextMenu", "ContextPopup", "Dialog", "Popover", "Toast", "Tooltip", "SideSheet", "Modal", "Popup", "Spotlight", "CoachMark", "Scrim"]
