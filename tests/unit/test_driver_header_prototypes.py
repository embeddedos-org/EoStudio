"""A generated driver header declares exactly what the driver source defines."""

from __future__ import annotations

import re

import pytest

from eostudio.codegen.hardware import FirmwareGenerator

FUNCTIONS = {
    "uart": ["init", "send", "receive", "isr"],
    "spi": ["init", "transfer", "cs_select", "cs_deselect"],
    "i2c": ["init", "write", "read", "scan"],
    "gpio": ["init", "set", "clear", "toggle", "read", "isr"],
    "adc": ["init", "read_channel", "start_dma"],
    "pwm": ["init", "set_duty", "set_frequency"],
    "timer": ["init", "start", "stop", "isr"],
    "can": ["init", "send", "receive", "filter_setup"],
    "ethernet": ["init", "set_mac", "send", "receive"],
}


@pytest.mark.parametrize("kind", sorted(FUNCTIONS))
def test_header_matches_source(kind):
    board = {"name": "board", "peripherals": [{"type": kind, "name": "dev1", "base": 0x40000000}]}
    files = FirmwareGenerator(board).generate()
    source, header = files["drivers/dev1.c"], files["drivers/dev1.h"]

    declared = re.findall(r"^(\w+ (dev1_\w+)\(.*\));$", header, re.M)
    assert [name for _, name in declared] == [f"dev1_{f}" for f in FUNCTIONS[kind]]
    for prototype, _ in declared:
        assert re.search(rf"^{re.escape(prototype)} +\{{", source, re.M)


def test_can_header_defines_the_message_type_first():
    board = {"name": "board", "peripherals": [{"type": "can", "name": "can1", "base": 0x40006400}]}
    header = FirmwareGenerator(board).generate()["drivers/can1.h"]
    assert 0 < header.index("} can1_msg_t;") < header.index("can1_send(can1_msg_t *msg);")
