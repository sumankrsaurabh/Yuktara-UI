# Desktop host prototype (winit)

The first native host is isolated in `yuktara-host-winit`. It uses stable winit 0.30.13 and emits Yuktara-owned platform events. The shared runtime and components do not import winit types.

## Minimal host setup

```rust
use std::sync::Arc;
use yuktara_core::Size;
use yuktara_host_winit::{HostEvent, WinitHost};
use winit::window::Window;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    WinitHost::new("Yuktara UI", Size::new(1280.0, 800.0)).run(
        |event, window: &Arc<Window>, host| match event {
            HostEvent::RedrawRequested => {
                // Flush the Yuktara runtime and submit the current scene here.
                // Renderer adapters can create a surface from this native window.
                let _native_window = window;
                let _host = host;
            }
            HostEvent::Input(input) => {
                // Forward normalized input to UiRuntime::route_event.
                let _input = input;
                // Worker-thread state observers can clone `host` and call request_redraw().
            }
            HostEvent::Window(window_event) => {
                // Forward resize/display changes to the runtime and renderer.
                let _window_event = window_event;
            }
            HostEvent::Lifecycle(lifecycle) => {
                // Pause/resume animation clocks and background work as appropriate.
                let _lifecycle = lifecycle;
            }
            HostEvent::CloseRequested => {}
        },
    )?;
    Ok(())
}
```

## Current host behavior

- Creates one resizable native window.
- Uses wait-based event-loop scheduling; the framework should request redraws when dirty or when an animation clock requires a frame.
- Exposes a cloneable thread-safe host handle. Worker threads can call `request_redraw()` to wake the sleeping event loop.
- Exposes the native window as `Arc<Window>` for renderer surface creation.
- Translates mouse movement/buttons, touch contacts, wheel/trackpad scroll, keyboard keys/modifiers, text input and IME preedit/commit into Yuktara platform events.
- Maps common physical keys to stable USB HID usage identifiers and keeps unknown native keys in a separate fallback namespace.
- Reserves a separate pointer-ID namespace for touch contacts so a touch ID cannot collide with the mouse pointer.
- Reports initial display metrics, resize, display scale changes, focus, surface invalidation and application lifecycle. Window focus loss is distinct from application suspension.
- Enables native IME input and explicitly requests the first frame after window creation.
- Reports only capabilities implemented by this host. Clipboard, file dialogs, file drop, multiple top-level windows, native accessibility and stylus are not advertised yet.

## Important limitations

This is a desktop host prototype, not yet a complete application runner. It does not yet provide clipboard/file-dialog/accessibility services, native drag-and-drop, multi-window management, stylus-specific data, or automatic component event callback dispatch. Mobile and Web use separate adapters and lifecycle integration. GPU surface creation and presentation belong to the renderer adapter, not this crate.
