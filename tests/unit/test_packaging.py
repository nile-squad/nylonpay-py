"""Packaging checks: what must sit inside the package folder to reach the wheel."""

from __future__ import annotations

from pathlib import Path

import nylonpay


def test_py_typed_marker_sits_inside_the_package():
    # The wheel is built from src/nylonpay only. A marker beside it (project
    # root) never ships, and then no merchant gets type hints from the package.
    package_dir = Path(nylonpay.__file__).parent
    assert (package_dir / "py.typed").is_file()
