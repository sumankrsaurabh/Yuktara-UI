//! Thread-safe observable state with cancellable subscriptions.

use std::collections::HashMap;
use std::sync::{Arc, Mutex, Weak};

type Observer<T> = Arc<dyn Fn(T, T) + Send + Sync + 'static>;

struct StateInner<T> {
    value: T,
    next_id: u64,
    observers: HashMap<u64, Observer<T>>,
}

/// A cloneable observable value.
///
/// Reads and writes are synchronized. Observer callbacks run after the state
/// lock is released, allowing callbacks to safely access other state values.
pub struct State<T> {
    inner: Arc<Mutex<StateInner<T>>>,
}

impl<T> Clone for State<T> {
    fn clone(&self) -> Self { Self { inner: Arc::clone(&self.inner) } }
}

impl<T> State<T>
where
    T: Clone + PartialEq + Send + 'static,
{
    /// Creates state with an initial value.
    #[must_use]
    pub fn new(initial: T) -> Self {
        Self {
            inner: Arc::new(Mutex::new(StateInner {
                value: initial,
                next_id: 1,
                observers: HashMap::new(),
            })),
        }
    }

    /// Returns a cloned snapshot of the current value.
    #[must_use]
    pub fn get(&self) -> T {
        self.inner.lock().unwrap_or_else(std::sync::PoisonError::into_inner).value.clone()
    }

    /// Replaces the value and notifies observers only when it changes.
    pub fn set(&self, value: T) -> bool {
        let (old, observers) = {
            let mut inner = self.inner.lock().unwrap_or_else(std::sync::PoisonError::into_inner);
            if inner.value == value { return false; }
            let old = std::mem::replace(&mut inner.value, value.clone());
            (old, inner.observers.values().cloned().collect::<Vec<_>>())
        };
        for observer in observers { observer(value.clone(), old.clone()); }
        true
    }

    /// Updates the value atomically and notifies observers when it changes.
    pub fn update(&self, update: impl FnOnce(&T) -> T) -> T {
        let (new, old, observers) = {
            let mut inner = self.inner.lock().unwrap_or_else(std::sync::PoisonError::into_inner);
            let new = update(&inner.value);
            if inner.value == new { return inner.value.clone(); }
            let old = std::mem::replace(&mut inner.value, new.clone());
            (new, old, inner.observers.values().cloned().collect::<Vec<_>>())
        };
        for observer in observers { observer(new.clone(), old.clone()); }
        new
    }

    /// Subscribes to changes. Dropping the returned handle cancels the observer.
    pub fn subscribe(&self, observer: impl Fn(T, T) + Send + Sync + 'static) -> Subscription<T> {
        let mut inner = self.inner.lock().unwrap_or_else(std::sync::PoisonError::into_inner);
        let id = inner.next_id;
        inner.next_id = inner.next_id.wrapping_add(1).max(1);
        inner.observers.insert(id, Arc::new(observer));
        Subscription { state: Arc::downgrade(&self.inner), id, active: true }
    }
}

/// RAII subscription handle. Dropping it unregisters the observer.
pub struct Subscription<T> {
    state: Weak<Mutex<StateInner<T>>>,
    id: u64,
    active: bool,
}

impl<T> Subscription<T> {
    /// Cancels this subscription immediately.
    pub fn cancel(&mut self) {
        if !self.active { return; }
        if let Some(state) = self.state.upgrade() {
            state.lock().unwrap_or_else(std::sync::PoisonError::into_inner)
                .observers.remove(&self.id);
        }
        self.active = false;
    }

    /// Returns whether this subscription is still active.
    #[must_use]
    pub const fn is_active(&self) -> bool { self.active }
}

impl<T> Drop for Subscription<T> {
    fn drop(&mut self) { self.cancel(); }
}
