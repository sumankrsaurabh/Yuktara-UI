//! Small Python bridge into the Kavryn Rust layout foundation.

use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use yuktara_core::{Insets, NodeId, Size};
use yuktara_layout::{compute_layout, Direction, Dimension, LayoutNode, LayoutStyle};

/// Returns a stable identifier for the native engine.
#[pyfunction]
fn engine_name() -> &'static str {
    "Kavryn Rust Engine"
}

/// Snaps a logical coordinate to the nearest physical-pixel boundary.
#[pyfunction]
fn snap_to_pixel(value: f64, scale: f64) -> PyResult<f64> {
    if !value.is_finite() {
        return Err(PyValueError::new_err("value must be finite"));
    }
    if !scale.is_finite() || scale <= 0.0 {
        return Err(PyValueError::new_err("scale must be finite and greater than zero"));
    }
    Ok((value * scale).round() / scale)
}

/// Arranges intrinsic-size children in a vertical column using the Rust layout engine.
///
/// Each input item is (intrinsic_width, intrinsic_height). Returned tuples are
/// (x, y, width, height) in logical pixels, in the same order as the inputs.
#[pyfunction]
fn layout_column(
    items: Vec<(f64, f64)>,
    width: f64,
    height: f64,
    gap: f64,
    padding: f64,
) -> PyResult<Vec<(f64, f64, f64, f64)>> {
    for (name, value) in [
        ("width", width),
        ("height", height),
        ("gap", gap),
        ("padding", padding),
    ] {
        if !value.is_finite() || value < 0.0 || value > f32::MAX as f64 {
            return Err(PyValueError::new_err(format!(
                "{name} must be finite, non-negative, and representable as f32"
            )));
        }
    }

    let mut root_style = LayoutStyle::default();
    root_style.direction = Direction::Column;
    root_style.width = Dimension::Px(width as f32);
    root_style.height = Dimension::Px(height as f32);
    root_style.gap = gap as f32;
    root_style.padding = Insets::all(padding as f32);

    let mut root = LayoutNode::new(NodeId(1), root_style);
    for (index, (item_width, item_height)) in items.into_iter().enumerate() {
        if !item_width.is_finite()
            || !item_height.is_finite()
            || item_width < 0.0
            || item_height < 0.0
            || item_width > f32::MAX as f64
            || item_height > f32::MAX as f64
        {
            return Err(PyValueError::new_err(format!(
                "item {index} dimensions must be finite, non-negative, and representable as f32"
            )));
        }
        let child = LayoutNode::new(NodeId(index as u64 + 2), LayoutStyle::default())
            .with_intrinsic_size(Size::new(item_width as f32, item_height as f32));
        root.push(child);
    }

    compute_layout(&mut root, Size::new(width as f32, height as f32))
        .map_err(|error| PyValueError::new_err(format!("layout failed: {error:?}")))?;

    Ok(root.children.iter().map(|node| (
        f64::from(node.bounds.origin.x),
        f64::from(node.bounds.origin.y),
        f64::from(node.bounds.size.width),
        f64::from(node.bounds.size.height),
    )).collect())
}

/// Python extension module: kavryn._native.
#[pymodule]
fn _native(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(engine_name, module)?)?;
    module.add_function(wrap_pyfunction!(snap_to_pixel, module)?)?;
    module.add_function(wrap_pyfunction!(layout_column, module)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::{layout_column, snap_to_pixel};

    #[test]
    fn snaps_using_device_scale() {
        assert_eq!(snap_to_pixel(10.24, 2.0).unwrap(), 10.0);
        assert_eq!(snap_to_pixel(10.26, 2.0).unwrap(), 10.5);
    }

    #[test]
    fn rejects_invalid_scale() {
        assert!(snap_to_pixel(1.0, 0.0).is_err());
        assert!(snap_to_pixel(1.0, f64::NAN).is_err());
    }

    #[test]
    fn delegates_column_arrangement_to_rust_layout_crate() {
        let result = layout_column(vec![(40.0, 20.0), (60.0, 30.0)], 200.0, 120.0, 8.0, 12.0)
            .unwrap();
        assert_eq!(result, vec![(12.0, 12.0, 176.0, 20.0), (12.0, 40.0, 176.0, 30.0)]);
    }

    #[test]
    fn rejects_invalid_layout_inputs() {
        assert!(layout_column(vec![(10.0, f64::NAN)], 100.0, 100.0, 0.0, 0.0).is_err());
        assert!(layout_column(vec![], 100.0, 100.0, -1.0, 0.0).is_err());
    }
}
