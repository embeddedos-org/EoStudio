"""The CAN driver's BTR value gives the bitrate that was asked for."""

from __future__ import annotations

import re

import pytest

from eostudio.codegen.hardware import FirmwareGenerator


@pytest.mark.parametrize(("clock_mhz", "bitrate"), [(48, 1_000_000), (48, 500_000), (168, 500_000), (36, 125_000)])
def test_bitrate(clock_mhz, bitrate):
    source = FirmwareGenerator({"name": "board", "clock_mhz": clock_mhz}).generate_can_driver({"name": "can1"})
    expression = re.search(r"CAN1_BTR = (.*?);", source, re.S)[1].replace("/", "//").replace("\n", " ")
    btr = eval(expression, {"SYSTEM_CLOCK_HZ": clock_mhz * 1_000_000, "bitrate": bitrate})

    # bxCAN: BRP is bits 0-9, TS1 bits 16-19, TS2 bits 20-22, each stored minus one.
    prescaler = (btr & 0x3FF) + 1
    quanta = 1 + ((btr >> 16 & 0xF) + 1) + ((btr >> 20 & 0x7) + 1)
    assert clock_mhz * 1_000_000 / (prescaler * quanta) == bitrate
