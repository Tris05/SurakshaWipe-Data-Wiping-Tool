from setuptools import setup, Extension
import pybind11

ext_modules = [
    Extension(
        "secure_wipe_core",
        sources=["core/pybind_module.cpp", "core/scan_overwrite.cpp"],
        include_dirs=[pybind11.get_include()],
        language="c++",
        extra_compile_args=["-std=c++17"],
    ),
]

setup(
    name="securewipe",
    version="0.1.0",
    author="Your Name",
    description="Secure wipe tool with UI, certificate generation, and sector sampling verification",
    packages=["securewipe"],
    ext_modules=ext_modules,
    install_requires=[
        "PySide6",
        "cryptography",
        "fpdf2",
        "pybind11",
    ],
    python_requires=">=3.8",
)
