"""Board keys that have a place of their own in a node are not repeated as properties."""

from __future__ import annotations

import re

from eostudio.codegen.device_tree import DeviceTreeGenerator

UART = {"type": "uart", "name": "uart1", "base": 0x40011000}


def _uart_properties(**extra):
    root = DeviceTreeGenerator.from_board_config({"name": "board", "peripherals": [{**UART, **extra}]})
    node = DeviceTreeGenerator.to_dts(root).split("uart1: ")[1].split("};")[0]
    return re.findall(r"^\s*([\w-]+) = (.*);$", node, re.M)


def test_compatible_and_status_are_written_once():
    properties = _uart_properties(compatible="st,stm32-uart", status="disabled")
    assert [p for p in properties if p[0] in ("compatible", "status")] == [
        ("compatible", '"st,stm32-uart"'),
        ("status", '"disabled"'),
    ]


def test_compatible_list():
    properties = _uart_properties(compatible=["st,stm32h7-uart", "st,stm32-uart"])
    assert [v for k, v in properties if k == "compatible"] == ['"st,stm32h7-uart", "st,stm32-uart"']


def test_board_header_pin_table_is_left_out():
    assert "pins" not in dict(_uart_properties(pins=[{"name": "TX", "port": "A", "pin": 9}]))


def test_other_keys_are_still_properties():
    properties = dict(_uart_properties(pins=["PA9", "PA10"], **{"current-speed": 115200}))
    assert properties["pins"] == '"PA9", "PA10"'
    assert properties["current-speed"] == "<0x1c200>"
