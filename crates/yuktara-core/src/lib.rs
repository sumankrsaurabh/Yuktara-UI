//! Backend-independent foundations for Yuktara UI.
//!
//! This crate intentionally has no windowing, GPU, text, or platform dependency.
//! Public framework contracts belong here only when shared by higher-level crates.

pub mod geometry;

pub use geometry::{Insets, Point, Rect, Size, UiScale};

/// Logical UI pixels, independent of the physical display backing scale.
pub type LogicalPx = f32;

/// A stable identifier assigned to a retained UI node.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct NodeId(pub u64);

/// A stable identifier for an application-level component key.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct ComponentKey(pub String);
