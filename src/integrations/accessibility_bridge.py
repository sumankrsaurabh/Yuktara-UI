"""Platform accessibility bridges translating SemanticNode trees to OS roles."""
from __future__ import annotations

import sys
from typing import Any, Protocol

from core.accessibility import SemanticNode


class AccessibilityBridge(Protocol):
    """Contract for OS accessibility provider adapters."""

    platform: str

    def map_role(self, role: str) -> str: ...
    def build_node_payload(self, node: SemanticNode) -> dict[str, Any]: ...
    def sync(self, root: SemanticNode) -> dict[str, Any]: ...


_UIA_ROLES = {
    "button": "UIA_ButtonControlTypeId",
    "checkbox": "UIA_CheckBoxControlTypeId",
    "switch": "UIA_ButtonControlTypeId",
    "radio": "UIA_RadioButtonControlTypeId",
    "slider": "UIA_SliderControlTypeId",
    "textbox": "UIA_EditControlTypeId",
    "combobox": "UIA_ComboBoxControlTypeId",
    "tab": "UIA_TabItemControlTypeId",
    "tablist": "UIA_TabControlTypeId",
    "text": "UIA_TextControlTypeId",
    "heading": "UIA_TextControlTypeId",
    "link": "UIA_HyperlinkControlTypeId",
    "image": "UIA_ImageControlTypeId",
    "list": "UIA_ListControlTypeId",
    "listitem": "UIA_ListItemControlTypeId",
    "menu": "UIA_MenuControlTypeId",
    "menuitem": "UIA_MenuItemControlTypeId",
    "dialog": "UIA_WindowControlTypeId",
    "progressbar": "UIA_ProgressBarControlTypeId",
    "group": "UIA_GroupControlTypeId",
}

_NS_ROLES = {
    "button": "NSAccessibilityButtonRole",
    "checkbox": "NSAccessibilityCheckBoxRole",
    "switch": "NSAccessibilityCheckBoxRole",
    "radio": "NSAccessibilityRadioButtonRole",
    "slider": "NSAccessibilitySliderRole",
    "textbox": "NSAccessibilityTextFieldRole",
    "combobox": "NSAccessibilityComboBoxRole",
    "tab": "NSAccessibilityRadioButtonRole",
    "tablist": "NSAccessibilityTabGroupRole",
    "text": "NSAccessibilityStaticTextRole",
    "heading": "NSAccessibilityStaticTextRole",
    "link": "NSAccessibilityLinkRole",
    "image": "NSAccessibilityImageRole",
    "list": "NSAccessibilityListRole",
    "listitem": "NSAccessibilityRowRole",
    "menu": "NSAccessibilityMenuRole",
    "menuitem": "NSAccessibilityMenuItemRole",
    "dialog": "NSAccessibilitySheetRole",
    "progressbar": "NSAccessibilityProgressIndicatorRole",
    "group": "NSAccessibilityGroupRole",
}

_ATSPI_ROLES = {
    "button": "ATSPI_ROLE_PUSH_BUTTON",
    "checkbox": "ATSPI_ROLE_CHECK_BOX",
    "switch": "ATSPI_ROLE_TOGGLE_BUTTON",
    "radio": "ATSPI_ROLE_RADIO_BUTTON",
    "slider": "ATSPI_ROLE_SLIDER",
    "textbox": "ATSPI_ROLE_TEXT",
    "combobox": "ATSPI_ROLE_COMBO_BOX",
    "tab": "ATSPI_ROLE_PAGE_TAB",
    "tablist": "ATSPI_ROLE_PAGE_TAB_LIST",
    "text": "ATSPI_ROLE_LABEL",
    "heading": "ATSPI_ROLE_HEADING",
    "link": "ATSPI_ROLE_LINK",
    "image": "ATSPI_ROLE_IMAGE",
    "list": "ATSPI_ROLE_LIST",
    "listitem": "ATSPI_ROLE_LIST_ITEM",
    "menu": "ATSPI_ROLE_MENU",
    "menuitem": "ATSPI_ROLE_MENU_ITEM",
    "dialog": "ATSPI_ROLE_DIALOG",
    "progressbar": "ATSPI_ROLE_PROGRESS_BAR",
    "group": "ATSPI_ROLE_PANEL",
}


class _BaseBridge:
    platform: str = "generic"
    _role_map: dict[str, str] = {}
    _default_role: str = "group"

    def __init__(self) -> None:
        self.last_tree: dict[str, Any] | None = None

    def map_role(self, role: str) -> str:
        return self._role_map.get(role.lower(), self._default_role)

    def build_node_payload(self, node: SemanticNode) -> dict[str, Any]:
        return {
            "platform": self.platform,
            "role": self.map_role(node.role),
            "name": node.label or "",
            "value": node.value,
            "hint": node.hint,
            "enabled": not node.disabled,
            "checked": node.checked,
            "selected": node.selected,
            "expanded": node.expanded,
            "focused": node.focused,
            "identifier": node.identifier,
            "role_description": node.role_description,
            "orientation": node.orientation,
            "live": node.live,
            "read_only": node.read_only,
            "required": node.required,
            "invalid": node.invalid,
            "range": (
                (node.range_min, node.range_max, node.range_value)
                if (
                    node.range_min is not None
                    or node.range_max is not None
                    or node.range_value is not None
                )
                else None
            ),
            "bounds": (node.bounds.x, node.bounds.y, node.bounds.width, node.bounds.height),
            "actions": node.actions,
            "children": [self.build_node_payload(child) for child in node.children],
        }

    def sync(self, root: SemanticNode) -> dict[str, Any]:
        payload = self.build_node_payload(root)
        self.last_tree = payload
        return payload


class WindowsUIABridge(_BaseBridge):
    """Windows UI Automation semantic tree adapter."""

    platform = "windows-uia"
    _role_map = _UIA_ROLES
    _default_role = "UIA_CustomControlTypeId"


class MacOSAccessibilityBridge(_BaseBridge):
    """macOS NSAccessibility semantic tree adapter."""

    platform = "macos-nsaccessibility"
    _role_map = _NS_ROLES
    _default_role = "NSAccessibilityUnknownRole"


class LinuxATSPIBridge(_BaseBridge):
    """Linux AT-SPI semantic tree adapter."""

    platform = "linux-atspi"
    _role_map = _ATSPI_ROLES
    _default_role = "ATSPI_ROLE_UNKNOWN"


class NullAccessibilityBridge(_BaseBridge):
    """Fallback adapter for headless or unsupported platforms."""

    platform = "null"


def create_accessibility_bridge(platform: str | None = None) -> AccessibilityBridge:
    """Return the accessibility bridge matching ``platform`` (defaults to ``sys.platform``)."""
    target = (platform or sys.platform).lower()
    if target.startswith("win"):
        return WindowsUIABridge()
    if target == "darwin" or target.startswith("mac"):
        return MacOSAccessibilityBridge()
    if target.startswith("linux"):
        return LinuxATSPIBridge()
    return NullAccessibilityBridge()


__all__ = [
    "AccessibilityBridge",
    "LinuxATSPIBridge",
    "MacOSAccessibilityBridge",
    "NullAccessibilityBridge",
    "WindowsUIABridge",
    "create_accessibility_bridge",
]
