"""The generated main.c calls only functions the project defines, and starts the RTOS."""

from __future__ import annotations

import re

import pytest

from eostudio.codegen.hardware import FirmwareGenerator


def _generate(target):
    files = FirmwareGenerator({"name": "board"}, target).generate()
    main = files["main.c"]
    others = "".join(v for k, v in files.items() if k.endswith(".c") and k != "main.c")
    return main, re.findall(r"^    (\w+)\(\);", main, re.M), others


@pytest.mark.parametrize("target", FirmwareGenerator.SUPPORTED_TARGETS)
def test_calls_are_declared_and_defined(target):
    main, calls, others = _generate(target)
    for name in calls:
        assert f"void {name}(void);" in main.split("int main(void)")[0]
        assert f"void {name}(void) {{" in others


@pytest.mark.parametrize(
    "target,calls",
    [
        ("eos", ["eos_app_init"]),
        ("freertos", ["freertos_app_init"]),
        ("baremetal", ["SystemInit", "BSP_Init"]),
    ],
)
def test_main_runs_the_target_startup(target, calls):
    assert _generate(target)[1] == calls
