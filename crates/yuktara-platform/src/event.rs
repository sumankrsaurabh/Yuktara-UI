//! Normalized input events. All pointer coordinates and scroll distances are logical.

use yuktara_core::Point;

/// Stable pointer identity within one host window.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct PointerId(pub u64);

/// Pointer source category.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum PointerKind {
    /// Mouse pointer.
    Mouse,
    /// Touch contact.
    Touch,
    /// Pen or stylus.
    Stylus,
    /// Trackpad or indirect pointer.
    Trackpad,
}

/// Mouse or pen button.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum PointerButton {
    /// Primary/left button.
    Primary,
    /// Secondary/right button.
    Secondary,
    /// Middle button.
    Middle,
    /// Auxiliary button index for device-specific buttons.
    Auxiliary(u8),
}

/// Keyboard modifiers at the time of an input event.
#[derive(Debug, Default, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Modifiers {
    /// Shift is pressed.
    pub shift: bool,
    /// Control is pressed.
    pub control: bool,
    /// Alt/Option is pressed.
    pub alt: bool,
    /// Meta/Command/Windows key is pressed.
    pub meta: bool,
    /// Caps Lock is active.
    pub caps_lock: bool,
    /// Num Lock is active.
    pub num_lock: bool,
}

/// Platform-independent physical key identity.
///
/// The adapter maps native scan codes into this stable namespace. Unknown
/// keys retain their platform code rather than being discarded.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct KeyCode(pub u32);

/// Semantic key value used for navigation and shortcuts.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub enum Key {
    /// Printable character produced by keyboard layout.
    Character(String),
    /// Escape.
    Escape,
    /// Enter/Return.
    Enter,
    /// Tab.
    Tab,
    /// Backspace.
    Backspace,
    /// Delete.
    Delete,
    /// Insert.
    Insert,
    /// Space.
    Space,
    /// Arrow up.
    ArrowUp,
    /// Arrow down.
    ArrowDown,
    /// Arrow left.
    ArrowLeft,
    /// Arrow right.
    ArrowRight,
    /// Home.
    Home,
    /// End.
    End,
    /// Page up.
    PageUp,
    /// Page down.
    PageDown,
    /// Function key number.
    Function(u8),
    /// Unmapped platform key.
    Unidentified,
}

/// Pointer event payload.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct PointerEvent {
    /// Device/contact identity.
    pub id: PointerId,
    /// Input source.
    pub kind: PointerKind,
    /// Position in logical UI coordinates.
    pub position: Point,
    /// Optional button associated with the event.
    pub button: Option<PointerButton>,
    /// Current pressed-button bitset, adapter-defined stable bits.
    pub buttons: u32,
    /// Pressure in [0, 1], when available.
    pub pressure: Option<f32>,
    /// Horizontal stylus tilt in degrees, when available.
    pub tilt_x: Option<f32>,
    /// Vertical stylus tilt in degrees, when available.
    pub tilt_y: Option<f32>,
    /// Current keyboard modifiers.
    pub modifiers: Modifiers,
}

/// Scroll delta in logical pixels.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum ScrollDelta {
    /// Pixel-based scrolling.
    Pixels { x: f32, y: f32 },
    /// Line-based scrolling from a wheel.
    Lines { x: f32, y: f32 },
}

/// Text selection in UTF-8 byte offsets, always on valid character boundaries.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct TextSelection {
    /// Selection anchor byte offset.
    pub anchor: usize,
    /// Selection active byte offset.
    pub active: usize,
}

/// IME composition lifecycle.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum ImeEvent {
    /// Composition preedit text and selected range in UTF-8 byte offsets.
    Preedit { text: String, selection: Option<TextSelection> },
    /// Committed text.
    Commit(String),
    /// Current composition was cancelled.
    Cancel,
}

/// Normalized input event delivered to the runtime.
#[derive(Debug, Clone, PartialEq)]
pub enum InputEvent {
    /// Pointer moved or hover position changed.
    PointerMove(PointerEvent),
    /// Pointer button/contact pressed.
    PointerDown(PointerEvent),
    /// Pointer button/contact released.
    PointerUp(PointerEvent),
    /// Pointer contact was cancelled by the host.
    PointerCancel { id: PointerId, kind: PointerKind },
    /// Pointer entered the host surface.
    PointerEnter { id: PointerId, kind: PointerKind },
    /// Pointer left the host surface.
    PointerLeave { id: PointerId, kind: PointerKind },
    /// Scroll or trackpad gesture.
    Scroll { position: Point, delta: ScrollDelta, modifiers: Modifiers },
    /// Physical key pressed.
    KeyDown { code: KeyCode, key: Key, repeat: bool, modifiers: Modifiers },
    /// Physical key released.
    KeyUp { code: KeyCode, key: Key, modifiers: Modifiers },
    /// Text emitted by the active keyboard layout.
    TextInput(String),
    /// IME composition update or commit.
    Ime(ImeEvent),
    /// Platform accessibility or virtual-keyboard action.
    AccessibilityAction { target: u64, action: String },
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn touch_and_stylus_keep_device_identity_and_logical_position() {
        let event = InputEvent::PointerDown(PointerEvent {
            id: PointerId(44),
            kind: PointerKind::Stylus,
            position: Point::new(12.5, 18.0),
            button: Some(PointerButton::Primary),
            buttons: 1,
            pressure: Some(0.75),
            tilt_x: Some(5.0),
            tilt_y: Some(-2.0),
            modifiers: Modifiers::default(),
        });
        let InputEvent::PointerDown(pointer) = event else { panic!("expected pointer down"); };
        assert_eq!(pointer.id, PointerId(44));
        assert_eq!(pointer.position, Point::new(12.5, 18.0));
        assert_eq!(pointer.pressure, Some(0.75));
    }

    #[test]
    fn ime_supports_devanagari_preedit_and_commit() {
        let preedit = ImeEvent::Preedit {
            text: "नमस्ते".to_owned(),
            selection: Some(TextSelection { anchor: 0, active: "नम".len() }),
        };
        assert!(matches!(preedit, ImeEvent::Preedit { .. }));
        assert_eq!(ImeEvent::Commit("भारत".to_owned()), ImeEvent::Commit("भारत".to_owned()));
    }
}
