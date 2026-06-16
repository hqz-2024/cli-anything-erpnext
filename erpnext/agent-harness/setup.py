from setuptools import find_namespace_packages, setup


setup(
    name="cli-anything-erpnext",
    version="0.1.0",
    packages=find_namespace_packages(include=["cli_anything.*"]),
    include_package_data=True,
    package_data={"cli_anything.erpnext": ["skills/*.md"]},
    install_requires=[
        "click>=8.1.0",
        "prompt-toolkit>=3.0.0",
        "requests>=2.31.0",
    ],
    entry_points={
        "console_scripts": [
            "cli-anything-erpnext=cli_anything.erpnext.erpnext_cli:main",
        ],
    },
    python_requires=">=3.10",
)
