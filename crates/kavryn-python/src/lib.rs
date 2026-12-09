//! Small, optional Python bridge into the Kavryn Rust foundation.

use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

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

/// Python extension module: kavryn._native.
#[pymodule]
fn _native(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(engine_name, module)?)?;
    module.add_function(wrap_pyfunction!(snap_to_pixel, module)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::snap_to_pixel;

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
}
