"""Native window decorations. No GUI toolkit is imported on unsupported hosts."""
from __future__ import annotations

import ctypes
from enum import Enum
import sys


class TitleBar(str, Enum):
    """Use NATIVE for Mica or Liquid Glass, FROSTED for Acrylic or vibrancy."""

    AUTO = "auto"
    NATIVE = "native"
    FROSTED = "frosted"
    TRANSPARENT = "transparent"
    MICA = "mica"
    MICA_ALT = "mica_alt"
    ACRYLIC = "acrylic"
    NONE = "none"
    LIQUID_GLASS = "liquid_glass"
    VIBRANCY = "vibrancy"

    @classmethod
    def for_platform(cls, *, windows: TitleBar | str = "native",
                     macos: TitleBar | str = "native") -> TitleBar:
        """Choose separate presets and validate both targets on every host."""
        win, mac = cls(windows), cls(macos)
        if win not in cls.options("win32"):
            raise ValueError(f"{win.value} is unavailable on Windows")
        if mac not in cls.options("darwin"):
            raise ValueError(f"{mac.value} is unavailable on macOS")
        return {"win32": win, "darwin": mac}.get(sys.platform, cls.AUTO)

    @classmethod
    def options(cls, platform: str | None = None) -> tuple[TitleBar, ...]:
        """Choices for the host OS, before OS version and accessibility checks."""
        platform = sys.platform if platform is None else platform
        common = (cls.AUTO, cls.NATIVE, cls.FROSTED, cls.TRANSPARENT)
        if platform == "win32":
            return (*common, cls.MICA, cls.MICA_ALT, cls.ACRYLIC, cls.NONE)
        if platform == "darwin":
            return (*common, cls.LIQUID_GLASS, cls.VIBRANCY)
        return (cls.AUTO,)

    def resolve(self, platform: str | None = None) -> TitleBar:
        """Map a portable choice to a platform material or the default frame."""
        platform = sys.platform if platform is None else platform
        if self not in self.options(platform):
            return TitleBar.AUTO
        if self is TitleBar.NATIVE:
            return TitleBar.MICA if platform == "win32" else TitleBar.LIQUID_GLASS
        if self is TitleBar.FROSTED:
            return TitleBar.ACRYLIC if platform == "win32" else TitleBar.VIBRANCY
        return self


# DWM_SYSTEMBACKDROP_TYPE. A transparent caption uses the default backdrop.
BACKDROPS = {"auto": 0, "none": 1, "mica": 2, "acrylic": 3, "mica_alt": 4, "transparent": 0}
TITLE_BAR_MODES = tuple(mode.value for mode in TitleBar)


def apply_windows_corner_preference(hwnd, radius, set_attribute):
    """Use Windows' native rounded-corner preference for a nonzero radius."""
    data = ctypes.c_uint32(2 if radius > 0 else 1)
    return set_attribute(
        int(hwnd), 33, ctypes.byref(data), ctypes.sizeof(data)
    ) == 0


def apply_cocoa_corner_radius(pointer, radius):
    """Clip a Cocoa window's content view to the requested corner radius."""
    import AppKit
    import objc

    window = objc.objc_object(c_void_p=pointer)
    content = window.contentView()
    content.setWantsLayer_(True)
    layer = content.layer()
    layer.setCornerRadius_(float(radius))
    layer.setMasksToBounds_(radius > 0)


def windows_material(hwnd, mode, dark, set_attribute):
    """Return the accepted backdrop mode, falling back to the system frame."""
    def apply(attribute, value):
        data = ctypes.c_uint32(value)
        return set_attribute(int(hwnd), attribute, ctypes.byref(data), ctypes.sizeof(data)) == 0

    if dark is not None:
        apply(20, int(dark))  # DWMWA_USE_IMMERSIVE_DARK_MODE
    if mode not in BACKDROPS:
        mode = "auto"
    # Reset any previous explicit caption colour, including on mode changes.
    caption = apply(35, 0xFFFFFFFE if mode == "transparent" else 0xFFFFFFFF)
    if not apply(38, BACKDROPS[mode]):
        apply(38, 0)
        return "auto"
    return "auto" if mode == "transparent" and not caption else mode


class CocoaTitleBar:
    """Own just our accessory, leaving SDL's content view and other accessories intact."""

    def __init__(self, pointer):
        import AppKit
        import objc

        self.kit = AppKit
        self.window = objc.objc_object(c_void_p=pointer)
        self.original_visibility = self.window.titleVisibility()
        self.original_transparency = self.window.titlebarAppearsTransparent()
        self.original_appearance = self.window.appearance()
        self.accessory = None

    def reset(self):
        window = self.window
        if self.accessory is not None:
            for index, item in enumerate(window.titlebarAccessoryViewControllers()):
                if item == self.accessory:
                    window.removeTitlebarAccessoryViewControllerAtIndex_(index)
                    break
            self.accessory = None
        window.setTitleVisibility_(self.original_visibility)
        window.setTitlebarAppearsTransparent_(self.original_transparency)
        window.setAppearance_(self.original_appearance)

    def apply(self, mode, dark):
        kit, window = self.kit, self.window
        self.reset()
        if dark is not None:
            name = kit.NSAppearanceNameDarkAqua if dark else kit.NSAppearanceNameAqua
            window.setAppearance_(kit.NSAppearance.appearanceNamed_(name))
        if mode == "transparent":
            window.setTitlebarAppearsTransparent_(True)
            return mode
        if mode not in ("liquid_glass", "vibrancy"):
            return "auto"
        if kit.NSWorkspace.sharedWorkspace().accessibilityDisplayShouldReduceTransparency():
            return "auto"
        label = kit.NSTextField.labelWithString_(window.title())
        label.setAlignment_(kit.NSTextAlignmentCenter)
        label.setLineBreakMode_(kit.NSLineBreakByTruncatingTail)
        width = min(260, label.intrinsicContentSize().width + 28)
        frame = ((0, 0), (width, 26))
        label.setFrame_(((10, 4), (width - 20, 18)))
        content = kit.NSView.alloc().initWithFrame_(frame)
        content.addSubview_(label)
        glass = getattr(kit, "NSGlassEffectView", None)
        if mode == "liquid_glass" and glass is not None:
            view = glass.alloc().initWithFrame_(frame)
            view.setCornerRadius_(13)
            view.setContentView_(content)
        else:
            mode = "vibrancy"
            view = kit.NSVisualEffectView.alloc().initWithFrame_(frame)
            view.setMaterial_(kit.NSVisualEffectMaterialTitlebar)
            view.setBlendingMode_(kit.NSVisualEffectBlendingModeWithinWindow)
            view.addSubview_(content)
        controller = kit.NSTitlebarAccessoryViewController.alloc().init()
        controller.setLayoutAttribute_(kit.NSLayoutAttributeRight)
        controller.setView_(view)
        self.accessory = controller
        window.addTitlebarAccessoryViewController_(controller)
        window.setTitleVisibility_(kit.NSWindowTitleHidden)
        return mode
