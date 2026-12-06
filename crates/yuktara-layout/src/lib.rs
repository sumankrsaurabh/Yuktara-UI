//! Backend-independent constraint layout primitives.
//!
//! This crate owns Yuktara's layout semantics. Platform and renderer crates
//! consume arranged rectangles; they do not participate in measurement.

mod engine;
mod node;
mod style;

pub use engine::{LayoutError, LayoutResult, compute_layout};
pub use node::{LayoutNode, LayoutTree};
pub use style::{
    Align, Dimension, Direction, Justify, LayoutStyle, Overflow, Position,
    SizeRange,
};

#[cfg(test)]
mod tests;
