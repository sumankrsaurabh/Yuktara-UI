from __future__ import annotations

import math

import pytest

from yuktara_runtime_poc import (
    clamp_dimensions_native,
    clamp_dimensions_python,
    rust_clamp_dimensions,
)


pytestmark = pytest.mark.skipif(
    rust_clamp_dimensions is None,
    reason="Build the optional Rust extension with maturin develop --release",
)


def test_native_kernel_matches_python_reference():
    values = [0.0, 8.0, 20.0, 500.0]
    assert clamp_dimensions_native(values, 8.0, 240.0) == (
        clamp_dimensions_python(values, 8.0, 240.0)
    )


@pytest.mark.parametrize(
    ("values", "minimum", "maximum"),
    [
        ([1.0], 10.0, 2.0),
        ([math.inf], 0.0, 10.0),
        ([-1.0], 0.0, 10.0),
        ([1.0], math.nan, 10.0),
    ],
)
def test_native_kernel_rejects_invalid_inputs(values, minimum, maximum):
    with pytest.raises(ValueError):
        clamp_dimensions_native(values, minimum, maximum)


def test_python_reference_rejects_non_list_input():
    with pytest.raises(TypeError):
        clamp_dimensions_python((1.0, 2.0), 0.0, 10.0)  # type: ignore[arg-type]
