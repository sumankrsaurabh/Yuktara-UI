from setuptools import setup
from setuptools_rust import Binding, RustExtension


setup(
    rust_extensions=[
        RustExtension(
            "layout._layout_accel",
            path="rust/layout_accel/Cargo.toml",
            binding=Binding.PyO3,
        )
    ],
    zip_safe=False,
)
