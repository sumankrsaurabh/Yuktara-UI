"""Platform-backed affordances presented through the common component API."""
from core.units import dp
from compose.modifier import Modifier
from . import button as _buttons
from ._catalog import component_type
from .pickers import FilePicker

from ._catalog import CatalogComponent
from .display import _as_node


class _Action(CatalogComponent):
    """Host actions accept a payload and a completion callback."""
    def run(self, event=None):
        if getattr(self, "on_click", None):
            return self.on_click(event)
        service = getattr(self, "service", None)
        method = getattr(service, self.operation, None)
        if not callable(method):
            raise RuntimeError(f"Host does not provide {self.operation}")
        return method(getattr(self, "value", getattr(self, "text", "")),
                      getattr(self, "on_result", lambda *args: None))

    def build(self):
        available = callable(getattr(self, "on_click", None)) or callable(
            getattr(getattr(self, "service", None), self.operation, None))
        node = _buttons.Button(
            self.run,
            getattr(self, 'title', self.label),
            enabled=not (not available or getattr(self, 'disabled', False)),
            key=self.key,
            theme=self.theme,
        )
        if not available:
            node.accessibility_hint = "Unavailable on this device"
        return node


class ClipboardAction(_Action):
    operation, label = "copy_text", "Copy"


class ShareSheet(_Action):
    operation, label = "share", "Share"


class CameraCapture(_Action):
    operation, label = "capture", "Take photo"


class LocationPicker(_Action):
    operation, label = "pick_location", "Choose location"


class SystemBars(_Action):
    operation, label = "set_system_bars", "Apply system bars"


class KeyboardController(_Action):
    operation, label = "set_keyboard_visible", "Toggle keyboard"


class HapticFeedback(_Action):
    operation, label = "haptic_feedback", "Vibrate"


class PermissionDialog(_Action):
    operation, label = "request_permission", "Request permission"

    def build(self):
        from .overlays import Dialog
        if not callable(getattr(getattr(self, "service", None), self.operation, None)):
            return super().build()
        return Dialog(title=getattr(self, "title", self.label), subtitle=getattr(self, "description", None),
                      on_confirm=self.run, on_cancel=getattr(self, "on_cancel", None),
                      theme=self.theme, key=self.key).build()


class BiometricPrompt(PermissionDialog):
    operation, label = "authenticate", "Verify identity"


class DocumentPicker(FilePicker):
    def build(self):
        node = super().build()
        node.accessibility_role_description = "Document picker"
        return node


class CameraPreview(CatalogComponent):
    def build(self):
        from .display import Image
        if hasattr(self, "view"):
            return _as_node(self.view)
        if not hasattr(self, "source"):
            raise ValueError("Provide a camera view or frame source")
        return Image(source=self.source, modifier=Modifier().size(dp(getattr(self, "width", 320)), dp(getattr(self, "height", 240))),
                     alt="Camera preview", theme=self.theme).build()


class WebViewContainer(CatalogComponent):
    def build(self):
        return _as_node(self.service.web_view(self.url))


class SystemBackHandler(CatalogComponent):
    def build(self):
        from ._keys import _KEY_ESCAPE
        node = _as_node(self.child)
        prior = node.on_key_down
        def handle(event):
            if event.key.keycode == _KEY_ESCAPE and getattr(self, "enabled", True):
                self.on_back()
                return True
            return prior(event) if prior else False
        node.on_key_down = handle
        return node

__all__ = ["BiometricPrompt", "CameraCapture", "CameraPreview", "ClipboardAction", "DocumentPicker", "FilePicker", "HapticFeedback", "KeyboardController", "LocationPicker", "PermissionDialog", "ShareSheet", "SystemBackHandler", "SystemBars", "WebViewContainer"]
