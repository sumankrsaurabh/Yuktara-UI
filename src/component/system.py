"""Platform-backed affordances presented through the common component API."""
from ._catalog import component_type
from .pickers import FilePicker

PermissionDialog = component_type("PermissionDialog", "dialog")
BiometricPrompt = component_type("BiometricPrompt", "dialog")
ShareSheet = component_type("ShareSheet", "surface")
DocumentPicker = component_type("DocumentPicker", "surface")
CameraPreview = component_type("CameraPreview", "image")
CameraCapture = component_type("CameraCapture", "button")
LocationPicker = component_type("LocationPicker", "surface")
SystemBars = component_type("SystemBars", "utility")
KeyboardController = component_type("KeyboardController", "utility")
HapticFeedback = component_type("HapticFeedback", "utility")
ClipboardAction = component_type("ClipboardAction", "button")
WebViewContainer = component_type("WebViewContainer", "surface")
SystemBackHandler = component_type("SystemBackHandler", "utility")

__all__ = ["BiometricPrompt", "CameraCapture", "CameraPreview", "ClipboardAction", "DocumentPicker", "FilePicker", "HapticFeedback", "KeyboardController", "LocationPicker", "PermissionDialog", "ShareSheet", "SystemBackHandler", "SystemBars", "WebViewContainer"]
