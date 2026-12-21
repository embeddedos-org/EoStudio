"""Every &label reference in a generated device tree resolves to a labelled node."""

from __future__ import annotations

import re

import pytest

from eostudio.codegen.device_tree import DeviceTreeGenerator


def _dts(**config):
    return DeviceTreeGenerator.to_dts(DeviceTreeGenerator.from_board_config({"name": "board", **config}))


UART = {"type": "uart", "name": "uart0", "base": 0x40011000}
CONSOLE = {"type": "uart", "name": "debug-uart", "base": 0x40004400}
SPI = {"type": "spi", "name": "spi1", "base": 0x40013000}


@pytest.mark.parametrize(
    "config",
    [
        {},
        {"peripherals": [SPI]},
        {"peripherals": [SPI, UART]},
        {"peripherals": [CONSOLE, UART]},
        {"peripherals": [UART, SPI], "aliases": {"spi0": "&spi1"}},
    ],
)
def test_references_resolve(config):
    dts = _dts(**config)
    labels = re.findall(r"^\s*(\w+): ", dts, re.M)
    assert len(labels) == len(set(labels))
    assert set(re.findall(r"&([\w-]+)", dts)) <= set(labels)


def test_stdout_path_is_the_first_uart():
    assert "stdout-path = &uart0;" in _dts(peripherals=[SPI, UART])
    assert "stdout-path = &debug_uart;" in _dts(peripherals=[CONSOLE, UART])
    assert "stdout-path" not in _dts(peripherals=[SPI])


def test_chosen_stdout_path_is_kept():
    assert "stdout-path = &spi1;" in _dts(peripherals=[UART, SPI], chosen={"stdout-path": "&spi1"})


def test_node_name_is_unchanged():
    root = DeviceTreeGenerator.from_board_config({"peripherals": [UART]})
    assert root.find("uart0@40011000") is not None
