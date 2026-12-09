//! Positional remember slots for Compose-style declarative builders.

use std::any::Any;
use std::collections::HashMap;

/// Persistent slot storage for one declarative composition.
///
/// A composer is owned by one UI runtime and must only be used on that
/// runtime's UI thread. Remember calls are matched by call order, so keep
/// their order stable between builds or use separate nested composable
/// functions when conditionally composing stateful sections.
#[derive(Default)]
pub struct Composer {
    cursor: usize,
    slots: HashMap<usize, Box<dyn Any + Send>>,
}

impl Composer {
    /// Creates an empty composer.
    #[must_use]
    pub fn new() -> Self { Self::default() }

    /// Runs one composition and resets the remember cursor for the next build.
    pub fn compose<R>(&mut self, content: impl FnOnce(&mut Self) -> R) -> R {
        self.cursor = 0;
        content(self)
    }

    /// Returns a persistent mutable value for the current remember slot.
    ///
    /// The initializer runs only when the slot is first used or when its
    /// stored type changes. Slot identity is positional within a composition.
    pub fn remember<T: Any + Send>(&mut self, initialize: impl FnOnce() -> T) -> &mut T {
        let slot = self.cursor;
        self.cursor += 1;
        let mut initialize = Some(initialize);
        let entry = self.slots.entry(slot).or_insert_with(|| {
            Box::new(initialize.take().expect("initializer is used once")())
        });
        if !entry.is::<T>() {
            *entry = Box::new(initialize.take().expect("initializer is used once")());
        }
        entry.downcast_mut::<T>().expect("remember slot type was validated")
    }

    /// Removes every remembered value and resets the slot cursor.
    pub fn clear(&mut self) {
        self.cursor = 0;
        self.slots.clear();
    }

    /// Returns the number of currently retained slots.
    #[must_use]
    pub fn slot_count(&self) -> usize { self.slots.len() }
}
