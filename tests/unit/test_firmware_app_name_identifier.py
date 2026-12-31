"""App names that are not identifiers still give valid Linux and Zephyr projects."""

from __future__ import annotations

import re

import pytest

from eostudio.codegen.hardware import FirmwareGenerator


@pytest.mark.parametrize(
    ("app_name", "ident"),
    [("app", "app"), ("my-app", "my_app"), ("LED Blinker", "LED_Blinker"), ("3d-printer", "_3d_printer")],
)
def test_names(app_name, ident):
    linux = FirmwareGenerator({"name": "board"}, "linux").generate(app_name)
    source = linux[f"{ident}_module.c"]
    assert f"static int {ident}_probe(struct platform_device *pdev) {{" in source
    assert f"module_platform_driver({ident}_driver);" in source
    assert f"{ident}_module.c" in linux["CMakeLists.txt"]
    assert linux["Kconfig"].startswith(f"config {ident.upper()}\n")

    zephyr = FirmwareGenerator({"name": "board"}, "zephyr").generate(app_name)
    assert re.search(r"^project\((.*)\)$", zephyr["CMakeLists.txt"], re.M)[1] == ident


def test_other_targets_keep_the_name():
    files = FirmwareGenerator({"name": "board"}, "eos").generate("LED Blinker")
    assert '"LED Blinker"' in files["eos_config.h"]
