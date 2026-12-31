"""Clocks given in fractions of a MHz are written as whole numbers of Hz."""

from __future__ import annotations

import re

import pytest

from eostudio.codegen.hardware import FirmwareGenerator


def _define(files, header, name):
    return re.search(rf"#define {name}\s+\((.*)\)", files[header])[1]


@pytest.mark.parametrize(
    ("clock_mhz", "hz"), [(168, 168000000), (168.0, 168000000), (62.5, 62500000), (32.768, 32768000)]
)
def test_clock_values(clock_mhz, hz):
    board = {"name": "board", "clock_mhz": clock_mhz, "hse_mhz": clock_mhz}
    files = {}
    for target in ("eos", "freertos", "linux"):
        files.update(FirmwareGenerator(board, target).generate())
    expected = f"{hz}UL"
    assert _define(files, "board.h", "SYSTEM_CLOCK_HZ") == expected
    assert _define(files, "board.h", "HSE_VALUE") == expected
    assert _define(files, "eos_config.h", "EOS_PRODUCT_CLOCK_HZ") == expected
    assert _define(files, "FreeRTOSConfig.h", "configCPU_CLOCK_HZ") == expected
    assert f"clock-frequency = <0x{hz:x}>;" in files["board.dts"]
