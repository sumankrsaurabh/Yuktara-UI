//! Coalescing scheduler that can be bound to a single UI thread.

use std::collections::{HashMap, VecDeque};
use std::sync::{Arc, Mutex};
use std::thread::{self, ThreadId};

type Task = Box<dyn FnOnce() + Send + 'static>;

#[derive(Default)]
struct SchedulerState {
    owner: Option<ThreadId>,
    queue: VecDeque<u64>,
    tasks: HashMap<u64, Task>,
    batch_depth: usize,
}

/// Cloneable handle to a deterministic, keyed task queue.
#[derive(Clone, Default)]
pub struct Scheduler {
    inner: Arc<Mutex<SchedulerState>>,
}

/// Scheduler operation failures.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ScheduleError {
    /// Flush was attempted from a thread other than the bound UI thread.
    WrongThread,
    /// A batch was ended without a matching begin.
    BatchNotOpen,
    /// The maximum task execution count was reached while work remained.
    FlushLimitReached,
}

impl Scheduler {
    /// Creates an empty scheduler.
    #[must_use]
    pub fn new() -> Self { Self::default() }

    /// Binds the scheduler to the calling thread. Rebinding elsewhere is rejected.
    pub fn bind_current_thread(&self) -> Result<(), ScheduleError> {
        let current = thread::current().id();
        let mut state = self.inner.lock().unwrap_or_else(std::sync::PoisonError::into_inner);
        match state.owner {
            Some(owner) if owner != current => Err(ScheduleError::WrongThread),
            _ => { state.owner = Some(current); Ok(()) }
        }
    }

    /// Queues a task. A later task with the same key replaces the earlier task.
    pub fn schedule(&self, key: u64, task: impl FnOnce() + Send + 'static) {
        let mut state = self.inner.lock().unwrap_or_else(std::sync::PoisonError::into_inner);
        if !state.tasks.contains_key(&key) { state.queue.push_back(key); }
        state.tasks.insert(key, Box::new(task));
    }

    /// Removes a pending task.
    pub fn cancel(&self, key: u64) -> bool {
        let mut state = self.inner.lock().unwrap_or_else(std::sync::PoisonError::into_inner);
        let removed = state.tasks.remove(&key).is_some();
        if removed { state.queue.retain(|queued| *queued != key); }
        removed
    }

    /// Begins a batching scope. Flushes are deferred until the batch ends.
    pub fn begin_batch(&self) {
        self.inner.lock().unwrap_or_else(std::sync::PoisonError::into_inner).batch_depth += 1;
    }

    /// Ends a batching scope.
    pub fn end_batch(&self) -> Result<(), ScheduleError> {
        let mut state = self.inner.lock().unwrap_or_else(std::sync::PoisonError::into_inner);
        if state.batch_depth == 0 { return Err(ScheduleError::BatchNotOpen); }
        state.batch_depth -= 1;
        Ok(())
    }

    /// Executes queued tasks on the owner thread, including tasks queued by tasks.
    pub fn flush(&self, max_tasks: usize) -> Result<usize, ScheduleError> {
        {
            let state = self.inner.lock().unwrap_or_else(std::sync::PoisonError::into_inner);
            if state.owner.is_some_and(|owner| owner != thread::current().id()) {
                return Err(ScheduleError::WrongThread);
            }
            if state.batch_depth > 0 { return Ok(0); }
        }

        let mut executed = 0;
        loop {
            let task = {
                let mut state = self.inner.lock().unwrap_or_else(std::sync::PoisonError::into_inner);
                if executed >= max_tasks && !state.queue.is_empty() {
                    return Err(ScheduleError::FlushLimitReached);
                }
                let Some(key) = state.queue.pop_front() else { return Ok(executed); };
                state.tasks.remove(&key)
            };
            if let Some(task) = task {
                task();
                executed += 1;
            }
        }
    }

    /// Returns the number of pending unique task keys.
    #[must_use]
    pub fn pending_count(&self) -> usize {
        self.inner.lock().unwrap_or_else(std::sync::PoisonError::into_inner).tasks.len()
    }
}
