//! Reactive runtime primitives and frame orchestration for Yuktara UI.

mod composer;
mod event_router;
mod reconcile;
mod runtime;
mod scheduler;
mod state;

pub use composer::Composer;
pub use event_router::{EventRoute, EventRouter};
pub use reconcile::{ReconcileError, ReconcileStats, reconcile};
pub use runtime::{RuntimeError, UiRuntime};
pub use scheduler::{ScheduleError, Scheduler};
pub use state::{State, Subscription};

#[cfg(test)]
mod composer_tests;
#[cfg(test)]
mod tests;
