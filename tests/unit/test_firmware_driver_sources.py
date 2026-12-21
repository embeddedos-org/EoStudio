"""Firmware build files list exactly the driver sources that are generated."""

from __future__ import annotations

import re

import pytest

from eostudio.codegen.hardware import FirmwareGenerator

TYPES = ["uart", "spi", "i2c", "gpio", "adc", "pwm", "timer", "can", "ethernet", "usb", "dma", "watchdog", "rtc"]
BOARD = {"name": "board", "peripherals": [{"type": t, "name": f"{t}0"} for t in TYPES]}


@pytest.mark.parametrize("build_file", ["Makefile", "CMakeLists.txt"])
@pytest.mark.parametrize("selected", [None, [], ["uart"], ["spi0", "usb0"]])
def test_listed_drivers_are_the_generated_ones(build_file, selected):
    files = FirmwareGenerator(BOARD, "eos").generate("app", peripherals=selected)
    generated = {f for f in files if f.startswith("drivers/") and f.endswith(".c")}
    assert set(re.findall(r"drivers/\w+\.c", files[build_file])) == generated


def test_every_supported_type_is_still_built():
    files = FirmwareGenerator(BOARD, "eos").generate()
    listed = set(re.findall(r"drivers/(\w+)0\.c", files["CMakeLists.txt"]))
    assert listed == set(TYPES) - {"usb", "dma", "watchdog", "rtc"}
