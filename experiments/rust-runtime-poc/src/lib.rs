//! Small, isolated PyO3 experiment. This is not production runtime code.

use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

/// Clamp a batch of logical dimensions using a validated numeric contract.
///
/// Values are owned across the Python/Rust boundary. The function does not
/// retain Python objects, create threads, or access UI/graphics resources.
fn clamp_dimensions_impl(
    widths: Vec<f64>,
    min_width: f64,
    max_width: f64,
) -> Result<Vec<f64>, &'static str> {
    if !min_width.is_finite() || !max_width.is_finite() {
        return Err("minimum and maximum widths must be finite");
    }
    if min_width < 0.0 || min_width > max_width {
        return Err("width bounds must satisfy 0 <= minimum <= maximum");
    }
    if widths.iter().any(|width| !width.is_finite() || *width < 0.0) {
        return Err("all widths must be finite and non-negative");
    }

    Ok(widths
        .into_iter()
        .map(|width| width.clamp(min_width, max_width))
        .collect())
}

/// Python wrapper for the pure Rust dimension-clamping kernel.
#[pyfunction]
fn clamp_dimensions(
    widths: Vec<f64>,
    min_width: f64,
    max_width: f64,
) -> PyResult<Vec<f64>> {
    clamp_dimensions_impl(widths, min_width, max_width)
        .map_err(PyValueError::new_err)
}

/// Register the private extension module.
#[pymodule]
fn _native(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(clamp_dimensions, module)?)?;
    module.add("__version__", env!("CARGO_PKG_VERSION"))?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::clamp_dimensions_impl;

    #[test]
    fn clamps_values_to_the_requested_range() {
        assert_eq!(
            clamp_dimensions_impl(vec![2.0, 12.0, 40.0], 8.0, 24.0).unwrap(),
            vec![8.0, 12.0, 24.0]
        );
    }

    #[test]
    fn rejects_invalid_bounds() {
        assert!(clamp_dimensions_impl(vec![1.0], 10.0, 2.0).is_err());
        assert!(clamp_dimensions_impl(vec![1.0], f64::NAN, 2.0).is_err());
    }

    #[test]
    fn rejects_invalid_input_values() {
        assert!(clamp_dimensions_impl(vec![f64::INFINITY], 0.0, 10.0).is_err());
        assert!(clamp_dimensions_impl(vec![-1.0], 0.0, 10.0).is_err());
    }
}
