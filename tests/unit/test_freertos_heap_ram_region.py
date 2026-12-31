"""The FreeRTOS heap is half of the RAM, whatever the region is called."""

from __future__ import annotations

import re

import pytest

from eostudio.codegen.hardware import FirmwareGenerator


def _heap(*regions):
    memory = [{"name": "FLASH", "base": 0x08000000, "size": 0x10000}]
    memory += [{"name": name, "base": 0x20000000, "size": size} for name, size in regions]
    config = FirmwareGenerator({"name": "board", "memory": memory}, "freertos").generate()["FreeRTOSConfig.h"]
    return int(re.search(r"configTOTAL_HEAP_SIZE\s+\((\d+)\)", config)[1])


@pytest.mark.parametrize("name", ["SRAM", "RAM", "ram", "DTCMRAM"])
def test_heap_is_half_of_ram(name):
    assert _heap((name, 0x5000)) == 0x2800


def test_sram_is_preferred_over_other_ram():
    assert _heap(("SDRAM", 0x800000), ("SRAM", 0x5000)) == 0x2800


def test_only_the_first_ram_region_counts():
    assert _heap(("RAM", 0x5000), ("SDRAM", 0x800000)) == 0x2800
