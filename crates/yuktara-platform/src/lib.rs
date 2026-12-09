//! Platform contracts shared by desktop, mobile and web hosts.
//!
//! This crate intentionally contains no OS, windowing or GPU dependency.
//! Concrete adapters translate native events into these stable logical types.

mod display;
mod event;
mod lifecycle;

pub use display::{DisplayInfo, PlatformCapabilities, PlatformKind, SafeArea};
pub use event::{
    ImeEvent, InputEvent, Key, KeyCode, Modifiers, PointerButton, PointerEvent,
    PointerId, PointerKind, ScrollDelta, TextSelection,
};
pub use lifecycle::{LifecycleEvent, WindowEvent};

#[cfg(test)]
mod tests;
