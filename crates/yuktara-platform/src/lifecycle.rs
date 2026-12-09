//! Window and application lifecycle events.

use yuktara_core::Size;

use crate::DisplayInfo;

/// Application lifecycle transitions.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum LifecycleEvent {
    /// Application entered foreground and may resume interactive work.
    Resumed,
    /// Application is becoming inactive but may remain visible.
    Paused,
    /// Application is backgrounded or occluded.
    Suspended,
    /// Host is terminating the application.
    Exiting,
}

/// Window lifecycle and surface metrics.
#[derive(Debug, Clone, PartialEq)]
pub enum WindowEvent {
    /// A window became available.
    Created { window_id: u64 },
    /// A window is about to be destroyed.
    Destroyed { window_id: u64 },
    /// Window logical size changed.
    Resized { window_id: u64, logical_size: Size },
    /// Display association or scale factor changed.
    DisplayChanged { window_id: u64, display: DisplayInfo },
    /// Window gained or lost keyboard focus.
    FocusChanged { window_id: u64, focused: bool },
    /// Native surface was lost or recreated (e.g. device/display transition).
    SurfaceInvalidated { window_id: u64 },
    /// Host requested a redraw.
    RedrawRequested { window_id: u64 },
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn lifecycle_has_explicit_suspend_and_resume_states() {
        assert_ne!(LifecycleEvent::Resumed, LifecycleEvent::Suspended);
    }
}
