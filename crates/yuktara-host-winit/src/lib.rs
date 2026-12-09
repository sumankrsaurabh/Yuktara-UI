//! First desktop host adapter, built on stable winit 0.30.
//!
//! The host emits Yuktara-owned events and exposes the native window handle
//! through an Arc so renderer adapters can create GPU surfaces without making
//! the runtime depend on winit.

use std::sync::Arc;

use yuktara_core::{Point, Size, UiScale};
use yuktara_platform::{
    DisplayInfo, ImeEvent, InputEvent, Key, KeyCode, LifecycleEvent, Modifiers,
    PlatformCapabilities, PointerButton, PointerEvent, PointerId, PointerKind,
    ScrollDelta, WindowEvent as PlatformWindowEvent,
};
use winit::application::ApplicationHandler;
use winit::dpi::{LogicalSize, PhysicalPosition};
use winit::event::{
    ElementState, Ime, MouseButton, MouseScrollDelta, TouchPhase, WindowEvent,
};
use winit::event_loop::{ActiveEventLoop, ControlFlow, EventLoop, EventLoopProxy};
use winit::keyboard::{Key as WinitKey, KeyCode as WinitPhysicalKeyCode, ModifiersState, NamedKey, PhysicalKey};
use winit::window::{Window, WindowId};

/// Events emitted by the desktop host.
#[derive(Debug, Clone, PartialEq)]
pub enum HostEvent {
    /// Normalized user input.
    Input(InputEvent),
    /// Window lifecycle or display metrics.
    Window(PlatformWindowEvent),
    /// Application lifecycle.
    Lifecycle(LifecycleEvent),
    /// Native close was requested.
    CloseRequested,
    /// Host asks the framework to render a frame.
    RedrawRequested,
}

/// Desktop host configuration.
#[derive(Debug, Clone)]
pub struct WinitHost {
    title: String,
    initial_size: Size,
}

impl WinitHost {
    /// Creates a host with a title and initial logical window dimensions.
    #[must_use]
    pub fn new(title: impl Into<String>, initial_size: Size) -> Self {
        Self { title: title.into(), initial_size }
    }

    /// Returns the capabilities of this desktop host.
    #[must_use]
    pub const fn capabilities() -> PlatformCapabilities {
        PlatformCapabilities {
            multiple_windows: false,
            pointer_hover: true,
            touch_input: true,
            clipboard: false,
            file_dialogs: false,
            file_drop: false,
            hardware_keyboard: true,
            stylus: false,
            accessibility: false,
            background_rendering: false,
            resizable_windows: true,
        }
    }

    /// Runs the native event loop.
    ///
    /// The callback receives normalized events and a shared native window
    /// handle. Clone the Arc if a renderer needs to retain it for surface
    /// creation. The event loop exits automatically on native close request.
    pub fn run(
        self,
        callback: impl FnMut(HostEvent, &Arc<Window>, &WinitHostHandle) + 'static,
    ) -> Result<(), HostError> {
        let event_loop = EventLoop::<HostUserEvent>::with_user_event()
            .build()
            .map_err(|error| HostError::EventLoop(error.to_string()))?;
        event_loop.set_control_flow(ControlFlow::Wait);
        let handle = WinitHostHandle { proxy: event_loop.create_proxy() };
        let mut app = WinitApplication {
            title: self.title,
            initial_size: self.initial_size,
            window: None,
            callback: Box::new(callback),
            handle: handle.clone(),
            modifiers: ModifiersState::empty(),
            cursor: Point::default(),
            buttons: 0,
            ime_active: false,
            create_error: None,
        };
        event_loop.run_app(&mut app).map_err(|error| HostError::EventLoop(error.to_string()))?;
        if let Some(error) = app.create_error {
            return Err(HostError::WindowCreation(error));
        }
        Ok(())
    }
}

/// Errors raised while creating or running the desktop host.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum HostError {
    /// Event loop initialization or execution failed.
    EventLoop(String),
    /// Native window creation failed.
    WindowCreation(String),
}

type HostCallback = Box<dyn FnMut(HostEvent, &Arc<Window>, &WinitHostHandle)>;

#[derive(Debug, Clone, Copy)]
enum HostUserEvent { Wake }

/// Thread-safe handle for waking the native event loop from worker threads.
#[derive(Clone)]
pub struct WinitHostHandle {
    proxy: EventLoopProxy<HostUserEvent>,
}

impl WinitHostHandle {
    /// Requests a redraw and wakes the event loop if it is waiting.
    ///
    /// Returns false if the event loop has already exited.
    pub fn request_redraw(&self) -> bool {
        self.proxy.send_event(HostUserEvent::Wake).is_ok()
    }
}

struct WinitApplication {
    title: String,
    initial_size: Size,
    window: Option<Arc<Window>>,
    callback: HostCallback,
    handle: WinitHostHandle,
    modifiers: ModifiersState,
    cursor: Point,
    buttons: u32,
    ime_active: bool,
    create_error: Option<String>,
}

impl WinitApplication {
    fn emit(&mut self, event: HostEvent) {
        if let Some(window) = &self.window {
            (self.callback)(event, window, &self.handle);
        }
    }

    fn scale(&self) -> UiScale {
        UiScale::new(self.window.as_ref().map_or(1.0, |window| window.scale_factor() as f32))
    }

    fn logical_position(&self, position: PhysicalPosition<f64>) -> Point {
        let scale = self.scale();
        Point::new(scale.to_logical(position.x as f32), scale.to_logical(position.y as f32))
    }

    fn modifiers(&self) -> Modifiers {
        Modifiers {
            shift: self.modifiers.shift_key(),
            control: self.modifiers.control_key(),
            alt: self.modifiers.alt_key(),
            meta: self.modifiers.super_key(),
            caps_lock: false,
            num_lock: false,
        }
    }

    fn pointer_event(&self, button: Option<PointerButton>) -> PointerEvent {
        PointerEvent {
            id: PointerId(0),
            kind: PointerKind::Mouse,
            position: self.cursor,
            button,
            buttons: self.buttons,
            pressure: None,
            tilt_x: None,
            tilt_y: None,
            modifiers: self.modifiers(),
        }
    }
}

impl ApplicationHandler<HostUserEvent> for WinitApplication {
    fn user_event(&mut self, _event_loop: &ActiveEventLoop, event: HostUserEvent) {
        match event {
            HostUserEvent::Wake => {
                if let Some(window) = &self.window { window.request_redraw(); }
            }
        }
    }

    fn suspended(&mut self, _event_loop: &ActiveEventLoop) {
        self.emit(HostEvent::Lifecycle(LifecycleEvent::Paused));
    }

    fn resumed(&mut self, event_loop: &ActiveEventLoop) {
        if self.window.is_some() { return; }
        let attributes = Window::default_attributes()
            .with_title(self.title.clone())
            .with_inner_size(LogicalSize::new(
                f64::from(self.initial_size.width),
                f64::from(self.initial_size.height),
            ));
        match event_loop.create_window(attributes) {
            Ok(window) => {
                window.set_ime_allowed(true);
                self.window = Some(Arc::new(window));
                self.emit(HostEvent::Window(PlatformWindowEvent::Created { window_id: 1 }));
                if let Some(window) = &self.window {
                    let physical = window.inner_size();
                    let scale = self.scale();
                    let logical = Size::new(
                        scale.to_logical(physical.width as f32),
                        scale.to_logical(physical.height as f32),
                    );
                    let mut display = DisplayInfo::new(0, logical, scale);
                    display.primary = true;
                    self.emit(HostEvent::Window(PlatformWindowEvent::DisplayChanged {
                        window_id: 1,
                        display,
                    }));
                }
                self.emit(HostEvent::Lifecycle(LifecycleEvent::Resumed));
                if let Some(window) = &self.window {
                    window.request_redraw();
                }
            }
            Err(error) => {
                self.create_error = Some(error.to_string());
                event_loop.exit();
            }
        }
    }

    fn window_event(&mut self, event_loop: &ActiveEventLoop, window_id: WindowId, event: WindowEvent) {
        let Some(window) = self.window.as_ref() else { return; };
        if window.id() != window_id { return; }

        match event {
            WindowEvent::CloseRequested => {
                self.emit(HostEvent::CloseRequested);
                self.emit(HostEvent::Window(PlatformWindowEvent::Destroyed { window_id: 1 }));
                self.emit(HostEvent::Lifecycle(LifecycleEvent::Exiting));
                event_loop.exit();
            }
            WindowEvent::Resized(size) => {
                let scale = self.scale();
                self.emit(HostEvent::Window(PlatformWindowEvent::Resized {
                    window_id: 1,
                    logical_size: Size::new(
                        scale.to_logical(size.width as f32),
                        scale.to_logical(size.height as f32),
                    ),
                }));
            }
            WindowEvent::ScaleFactorChanged { .. } => {
                if let Some(window) = &self.window {
                    let size = window.inner_size();
                    let scale = self.scale();
                    let mut display = DisplayInfo::new(
                        0,
                        Size::new(
                            scale.to_logical(size.width as f32),
                            scale.to_logical(size.height as f32),
                        ),
                        scale,
                    );
                    display.primary = true;
                    self.emit(HostEvent::Window(PlatformWindowEvent::DisplayChanged {
                        window_id: 1,
                        display,
                    }));
                    self.emit(HostEvent::Window(PlatformWindowEvent::SurfaceInvalidated { window_id: 1 }));
                }
            }
            WindowEvent::Focused(focused) => {
                self.emit(HostEvent::Window(PlatformWindowEvent::FocusChanged {
                    window_id: 1, focused,
                }));
            }
            WindowEvent::CursorMoved { position, .. } => {
                self.cursor = self.logical_position(position);
                let pointer = self.pointer_event(None);
                self.emit(HostEvent::Input(InputEvent::PointerMove(pointer)));
            }
            WindowEvent::CursorEntered { .. } => {
                self.emit(HostEvent::Input(InputEvent::PointerEnter {
                    id: PointerId(0), kind: PointerKind::Mouse,
                }));
            }
            WindowEvent::CursorLeft { .. } => {
                self.emit(HostEvent::Input(InputEvent::PointerLeave {
                    id: PointerId(0), kind: PointerKind::Mouse,
                }));
            }
            WindowEvent::ModifiersChanged(modifiers) => {
                self.modifiers = modifiers.state();
            }
            WindowEvent::MouseInput { state, button, .. } => {
                let button = map_mouse_button(button);
                let mask = button_mask(button);
                if state == ElementState::Pressed {
                    self.buttons |= mask;
                } else {
                    self.buttons &= !mask;
                }
                let pointer = self.pointer_event(Some(button));
                let event = if state == ElementState::Pressed {
                    InputEvent::PointerDown(pointer)
                } else {
                    InputEvent::PointerUp(pointer)
                };
                self.emit(HostEvent::Input(event));
            }
            WindowEvent::MouseWheel { delta, .. } => {
                let scale = self.scale();
                let delta = match delta {
                    MouseScrollDelta::LineDelta(x, y) => ScrollDelta::Lines { x, y },
                    MouseScrollDelta::PixelDelta(position) => ScrollDelta::Pixels {
                        x: scale.to_logical(position.x as f32),
                        y: scale.to_logical(position.y as f32),
                    },
                };
                self.emit(HostEvent::Input(InputEvent::Scroll {
                    position: self.cursor,
                    delta,
                    modifiers: self.modifiers(),
                }));
            }
            WindowEvent::KeyboardInput { event, is_synthetic: false, .. } => {
                let code = map_physical_key(event.physical_key);
                let key = map_logical_key(event.logical_key.as_ref());
                let modifiers = self.modifiers();
                let normalized = if event.state == ElementState::Pressed {
                    InputEvent::KeyDown { code, key, repeat: event.repeat, modifiers }
                } else {
                    InputEvent::KeyUp { code, key, modifiers }
                };
                self.emit(HostEvent::Input(normalized));
                if event.state == ElementState::Pressed {
                    if !self.ime_active {
                        if let Some(text) = event.text {
                            if !text.is_empty() {
                                self.emit(HostEvent::Input(InputEvent::TextInput(text.to_string())));
                            }
                        }
                    }
                }
            }
            WindowEvent::KeyboardInput { is_synthetic: true, .. } => {}
            WindowEvent::Ime(ime) => match ime {
                Ime::Preedit(text, _) => self.emit(HostEvent::Input(InputEvent::Ime(
                    ImeEvent::Preedit { text, selection: None },
                ))),
                Ime::Commit(text) => self.emit(HostEvent::Input(InputEvent::Ime(ImeEvent::Commit(text)))),
                Ime::Disabled => {
                    self.ime_active = false;
                    self.emit(HostEvent::Input(InputEvent::Ime(ImeEvent::Cancel)));
                }
                Ime::Enabled => { self.ime_active = true; }
            },
            WindowEvent::Touch(touch) => {
                let id = touch_pointer_id(touch.id);
                let position = self.logical_position(touch.location);
                let pointer = PointerEvent {
                    id,
                    kind: PointerKind::Touch,
                    position,
                    button: Some(PointerButton::Primary),
                    buttons: if touch.phase == TouchPhase::Ended || touch.phase == TouchPhase::Cancelled { 0 } else { 1 },
                    pressure: None,
                    tilt_x: None,
                    tilt_y: None,
                    modifiers: self.modifiers(),
                };
                let normalized = match touch.phase {
                    TouchPhase::Started => Some(InputEvent::PointerDown(pointer)),
                    TouchPhase::Moved => Some(InputEvent::PointerMove(pointer)),
                    TouchPhase::Ended => Some(InputEvent::PointerUp(pointer)),
                    TouchPhase::Cancelled => Some(InputEvent::PointerCancel { id, kind: PointerKind::Touch }),
                };
                if let Some(event) = normalized { self.emit(HostEvent::Input(event)); }
            }
            WindowEvent::RedrawRequested => self.emit(HostEvent::RedrawRequested),
            WindowEvent::DroppedFile(_) => {}
            _ => {}
        }
    }
}

fn touch_pointer_id(native_id: u64) -> PointerId {
    // Mouse uses ID 0. Reserve the high-bit namespace for touch contacts so
    // a touch contact can never alias the desktop mouse pointer.
    PointerId(native_id | (1_u64 << 63))
}

fn map_mouse_button(button: MouseButton) -> PointerButton {
    match button {
        MouseButton::Left => PointerButton::Primary,
        MouseButton::Right => PointerButton::Secondary,
        MouseButton::Middle => PointerButton::Middle,
        MouseButton::Back => PointerButton::Auxiliary(1),
        MouseButton::Forward => PointerButton::Auxiliary(2),
        MouseButton::Other(value) => PointerButton::Auxiliary(value.min(u16::from(u8::MAX)) as u8),
    }
}

fn button_mask(button: PointerButton) -> u32 {
    match button {
        PointerButton::Primary => 1,
        PointerButton::Secondary => 2,
        PointerButton::Middle => 4,
        PointerButton::Auxiliary(index) => 1_u32.checked_shl(u32::from(index) + 2).unwrap_or(0),
    }
}

fn map_physical_key(key: PhysicalKey) -> KeyCode {
    // Use USB HID keyboard usage IDs for common keys. These values are stable
    // across operating systems and do not depend on winit's enum layout.
    let usage = match key {
        PhysicalKey::Code(code) => match code {
            WinitPhysicalKeyCode::KeyA => 0x04,
            WinitPhysicalKeyCode::KeyB => 0x05,
            WinitPhysicalKeyCode::KeyC => 0x06,
            WinitPhysicalKeyCode::KeyD => 0x07,
            WinitPhysicalKeyCode::KeyE => 0x08,
            WinitPhysicalKeyCode::KeyF => 0x09,
            WinitPhysicalKeyCode::KeyG => 0x0a,
            WinitPhysicalKeyCode::KeyH => 0x0b,
            WinitPhysicalKeyCode::KeyI => 0x0c,
            WinitPhysicalKeyCode::KeyJ => 0x0d,
            WinitPhysicalKeyCode::KeyK => 0x0e,
            WinitPhysicalKeyCode::KeyL => 0x0f,
            WinitPhysicalKeyCode::KeyM => 0x10,
            WinitPhysicalKeyCode::KeyN => 0x11,
            WinitPhysicalKeyCode::KeyO => 0x12,
            WinitPhysicalKeyCode::KeyP => 0x13,
            WinitPhysicalKeyCode::KeyQ => 0x14,
            WinitPhysicalKeyCode::KeyR => 0x15,
            WinitPhysicalKeyCode::KeyS => 0x16,
            WinitPhysicalKeyCode::KeyT => 0x17,
            WinitPhysicalKeyCode::KeyU => 0x18,
            WinitPhysicalKeyCode::KeyV => 0x19,
            WinitPhysicalKeyCode::KeyW => 0x1a,
            WinitPhysicalKeyCode::KeyX => 0x1b,
            WinitPhysicalKeyCode::KeyY => 0x1c,
            WinitPhysicalKeyCode::KeyZ => 0x1d,
            WinitPhysicalKeyCode::Digit1 => 0x1e,
            WinitPhysicalKeyCode::Digit2 => 0x1f,
            WinitPhysicalKeyCode::Digit3 => 0x20,
            WinitPhysicalKeyCode::Digit4 => 0x21,
            WinitPhysicalKeyCode::Digit5 => 0x22,
            WinitPhysicalKeyCode::Digit6 => 0x23,
            WinitPhysicalKeyCode::Digit7 => 0x24,
            WinitPhysicalKeyCode::Digit8 => 0x25,
            WinitPhysicalKeyCode::Digit9 => 0x26,
            WinitPhysicalKeyCode::Digit0 => 0x27,
            WinitPhysicalKeyCode::Enter => 0x28,
            WinitPhysicalKeyCode::Escape => 0x29,
            WinitPhysicalKeyCode::Backspace => 0x2a,
            WinitPhysicalKeyCode::Tab => 0x2b,
            WinitPhysicalKeyCode::Space => 0x2c,
            WinitPhysicalKeyCode::Minus => 0x2d,
            WinitPhysicalKeyCode::Equal => 0x2e,
            WinitPhysicalKeyCode::BracketLeft => 0x2f,
            WinitPhysicalKeyCode::BracketRight => 0x30,
            WinitPhysicalKeyCode::Backslash => 0x31,
            WinitPhysicalKeyCode::Semicolon => 0x33,
            WinitPhysicalKeyCode::Quote => 0x34,
            WinitPhysicalKeyCode::Backquote => 0x35,
            WinitPhysicalKeyCode::Comma => 0x36,
            WinitPhysicalKeyCode::Period => 0x37,
            WinitPhysicalKeyCode::Slash => 0x38,
            WinitPhysicalKeyCode::CapsLock => 0x39,
            WinitPhysicalKeyCode::F1 => 0x3a,
            WinitPhysicalKeyCode::F2 => 0x3b,
            WinitPhysicalKeyCode::F3 => 0x3c,
            WinitPhysicalKeyCode::F4 => 0x3d,
            WinitPhysicalKeyCode::F5 => 0x3e,
            WinitPhysicalKeyCode::F6 => 0x3f,
            WinitPhysicalKeyCode::F7 => 0x40,
            WinitPhysicalKeyCode::F8 => 0x41,
            WinitPhysicalKeyCode::F9 => 0x42,
            WinitPhysicalKeyCode::F10 => 0x43,
            WinitPhysicalKeyCode::F11 => 0x44,
            WinitPhysicalKeyCode::F12 => 0x45,
            WinitPhysicalKeyCode::Insert => 0x49,
            WinitPhysicalKeyCode::Home => 0x4a,
            WinitPhysicalKeyCode::PageUp => 0x4b,
            WinitPhysicalKeyCode::Delete => 0x4c,
            WinitPhysicalKeyCode::End => 0x4d,
            WinitPhysicalKeyCode::PageDown => 0x4e,
            WinitPhysicalKeyCode::ArrowRight => 0x4f,
            WinitPhysicalKeyCode::ArrowLeft => 0x50,
            WinitPhysicalKeyCode::ArrowDown => 0x51,
            WinitPhysicalKeyCode::ArrowUp => 0x52,
            WinitPhysicalKeyCode::ControlLeft => 0xe0,
            WinitPhysicalKeyCode::ShiftLeft => 0xe1,
            WinitPhysicalKeyCode::AltLeft => 0xe2,
            WinitPhysicalKeyCode::SuperLeft => 0xe3,
            WinitPhysicalKeyCode::ControlRight => 0xe4,
            WinitPhysicalKeyCode::ShiftRight => 0xe5,
            WinitPhysicalKeyCode::AltRight => 0xe6,
            WinitPhysicalKeyCode::SuperRight => 0xe7,
            _ => stable_fallback_key_hash(&format!("{code:?}")),
        },
        PhysicalKey::Unidentified(native) => stable_fallback_key_hash(&format!("{native:?}")),
    };
    KeyCode(usage)
}

fn stable_fallback_key_hash(name: &str) -> u32 {
    let mut hash = 0x811c_9dc5_u32;
    for byte in name.bytes() {
        hash ^= u32::from(byte);
        hash = hash.wrapping_mul(0x0100_0193);
    }
    // Reserve zero and the USB HID range for known standardized usages.
    hash | 0x8000_0000
}

fn map_logical_key(key: WinitKey<&str>) -> Key {
    match key {
        WinitKey::Character(value) => Key::Character(value.to_owned()),
        WinitKey::Named(named) => match named {
            NamedKey::Escape => Key::Escape,
            NamedKey::Enter => Key::Enter,
            NamedKey::Tab => Key::Tab,
            NamedKey::Backspace => Key::Backspace,
            NamedKey::Delete => Key::Delete,
            NamedKey::Insert => Key::Insert,
            NamedKey::Space => Key::Space,
            NamedKey::ArrowUp => Key::ArrowUp,
            NamedKey::ArrowDown => Key::ArrowDown,
            NamedKey::ArrowLeft => Key::ArrowLeft,
            NamedKey::ArrowRight => Key::ArrowRight,
            NamedKey::Home => Key::Home,
            NamedKey::End => Key::End,
            NamedKey::PageUp => Key::PageUp,
            NamedKey::PageDown => Key::PageDown,
            _ => {
                let name = format!("{named:?}");
                name.strip_prefix('F')
                    .and_then(|number| number.parse::<u8>().ok())
                    .map_or(Key::Unidentified, Key::Function)
            }
        },
        WinitKey::Dead(_) | WinitKey::Unidentified(_) => Key::Unidentified,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use winit::keyboard::{KeyCode as WinitKeyCode, PhysicalKey};

    #[test]
    fn desktop_capabilities_only_advertise_implemented_services() {
        let capabilities = WinitHost::capabilities();
        assert!(capabilities.pointer_hover);
        assert!(capabilities.touch_input);
        assert!(capabilities.hardware_keyboard);
        assert!(capabilities.resizable_windows);
        assert!(!capabilities.multiple_windows);
        assert!(!capabilities.clipboard);
        assert!(!capabilities.file_drop);
        assert!(!capabilities.accessibility);
    }

    #[test]
    fn physical_key_mapping_uses_stable_usb_hid_usages() {
        assert_eq!(map_physical_key(PhysicalKey::Code(WinitKeyCode::KeyA)), KeyCode(0x04));
        assert_eq!(map_physical_key(PhysicalKey::Code(WinitKeyCode::KeyZ)), KeyCode(0x1d));
        assert_eq!(map_physical_key(PhysicalKey::Code(WinitKeyCode::Enter)), KeyCode(0x28));
        assert_eq!(map_physical_key(PhysicalKey::Code(WinitKeyCode::ArrowLeft)), KeyCode(0x50));
        assert_eq!(map_physical_key(PhysicalKey::Code(WinitKeyCode::F12)), KeyCode(0x45));
        assert_eq!(map_physical_key(PhysicalKey::Code(WinitKeyCode::ShiftRight)), KeyCode(0xe5));
        let unknown = PhysicalKey::Code(WinitKeyCode::NumpadAdd);
        assert_eq!(map_physical_key(unknown), map_physical_key(unknown));
        assert_ne!(map_physical_key(unknown).0 & 0x8000_0000, 0);
    }

    #[test]
    fn logical_key_mapping_preserves_unicode_and_navigation() {
        assert_eq!(map_logical_key(WinitKey::Character("क")), Key::Character("क".to_owned()));
        assert_eq!(map_logical_key(WinitKey::Named(NamedKey::Escape)), Key::Escape);
        assert_eq!(map_logical_key(WinitKey::Named(NamedKey::ArrowLeft)), Key::ArrowLeft);
    }

    #[test]
    fn touch_ids_do_not_collide_with_mouse_pointer() {
        assert_ne!(touch_pointer_id(0), PointerId(0));
        assert_eq!(touch_pointer_id(17), touch_pointer_id(17));
    }

    #[test]
    fn mouse_button_masks_do_not_overlap() {
        let primary = map_mouse_button(MouseButton::Left);
        let secondary = map_mouse_button(MouseButton::Right);
        assert_eq!(button_mask(primary) & button_mask(secondary), 0);
        assert_eq!(button_mask(primary), 1);
    }
}
