//! Display metrics and host capability contracts.

use yuktara_core::{Insets, Size, UiScale};

/// Runtime host category.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum PlatformKind {
    /// Windows desktop.
    Windows,
    /// Linux desktop (Wayland or X11).
    Linux,
    /// macOS desktop.
    MacOs,
    /// Android device.
    Android,
    /// iOS device.
    Ios,
    /// Browser or WebAssembly host.
    Web,
    /// Headless test host.
    Headless,
}

/// Safe area in logical pixels.
#[derive(Debug, Default, Clone, Copy, PartialEq)]
pub struct SafeArea {
    /// Insets that avoid notches, rounded corners and system UI.
    pub insets: Insets,
}

/// Current display metrics in logical and physical coordinate spaces.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct DisplayInfo {
    /// Display identifier assigned by the platform adapter.
    pub id: u64,
    /// Logical work-area size used by layout.
    pub logical_size: Size,
    /// Physical framebuffer size in pixels.
    pub physical_size: Size,
    /// Logical-to-physical scale.
    pub scale: UiScale,
    /// Refresh rate in Hz, when reported.
    pub refresh_rate_hz: Option<f32>,
    /// Whether the display is the host's primary display.
    pub primary: bool,
    /// Safe-area insets for mobile and browser viewport hosts.
    pub safe_area: SafeArea,
}

impl DisplayInfo {
    /// Creates display metrics and derives physical size from logical size/scale.
    #[must_use]
    pub fn new(id: u64, logical_size: Size, scale: UiScale) -> Self {
        Self {
            id,
            logical_size,
            physical_size: Size::new(
                scale.to_physical(logical_size.width),
                scale.to_physical(logical_size.height),
            ),
            scale,
            refresh_rate_hz: None,
            primary: false,
            safe_area: SafeArea::default(),
        }
    }

    /// Updates the logical size and scale atomically.
    pub fn update_metrics(&mut self, logical_size: Size, scale: UiScale) {
        self.logical_size = logical_size;
        self.scale = scale;
        self.physical_size = Size::new(
            scale.to_physical(logical_size.width),
            scale.to_physical(logical_size.height),
        );
    }
}

/// Features exposed by a platform host.
///
/// Applications should query these rather than assuming every target has
/// hover, windows, a system clipboard or unrestricted filesystem access.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct PlatformCapabilities {
    /// Host can create and manage multiple top-level windows.
    pub multiple_windows: bool,
    /// Host supports pointer hover independently of a pressed button.
    pub pointer_hover: bool,
    /// Host supports direct touch contacts.
    pub touch_input: bool,
    /// Host supports clipboard read/write.
    pub clipboard: bool,
    /// Host supports native file dialogs.
    pub file_dialogs: bool,
    /// Host supports drag-and-drop file input.
    pub file_drop: bool,
    /// Host supports hardware keyboard input.
    pub hardware_keyboard: bool,
    /// Host supports stylus pressure/tilt data.
    pub stylus: bool,
    /// Host supports native accessibility bridge.
    pub accessibility: bool,
    /// Host can continue rendering while not foregrounded.
    pub background_rendering: bool,
    /// Host can change window size at runtime.
    pub resizable_windows: bool,
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn display_metrics_recompute_physical_size() {
        let mut display = DisplayInfo::new(3, Size::new(400.0, 800.0), UiScale::new(2.0));
        assert_eq!(display.physical_size, Size::new(800.0, 1600.0));
        display.update_metrics(Size::new(500.0, 700.0), UiScale::new(1.5));
        assert_eq!(display.physical_size, Size::new(750.0, 1050.0));
    }
}
